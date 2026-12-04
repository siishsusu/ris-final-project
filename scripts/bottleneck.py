#!/usr/bin/env python3
"""Who is busy at each E4 step?  CPU of every container per step window.

Usage: scripts/bottleneck.py results/e4/3inst/1 [STEP_S]

Needs in the run directory: meta.txt, nginx_access.log, docker_stats.csv.
Step windows start at the first request in the nginx log (k6 starts step 1 at once)
and last STEP_S seconds each. CPU is the docker figure: 100% = one full core,
so the machine capacity is cpu_count * 100%. Cells are avg/max over the window.
"""
import csv
import math
import re
import sys
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

run = Path(sys.argv[1])
step_s = float(sys.argv[2]) if len(sys.argv) > 2 else 60.0

meta = {}
for line in (run / "meta.txt").read_text().splitlines():
    k, _, v = line.partition("=")
    meta.setdefault(k.strip(), v.strip())
m = re.search(r"STEPS=([\d,]+)", meta.get("k6_args", ""))
if not m:
    sys.exit("STEPS not found in meta.txt (is this an E4 run?)")
steps = [int(x) for x in m.group(1).split(",")]
w = re.search(r"WARMUP_S=(\d+)", meta.get("k6_args", ""))
warmup = int(w.group(1)) if w else 0   # old runs have no warm-up phase
cpus = int(meta.get("cpu_count", "0") or 0)

first = (run / "nginx_access.log").open().readline().split()[0]
t0 = datetime.fromisoformat(first).astimezone(timezone.utc)

cells = defaultdict(lambda: defaultdict(list))     # step index -> name -> [cpu%]
load = defaultdict(list)
with (run / "docker_stats.csv").open() as fh:
    for row in csv.reader(fh):
        if len(row) < 3:
            continue
        try:
            ts = datetime.strptime(row[0], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
        except ValueError:
            continue
        idx = math.floor(((ts - t0).total_seconds() - warmup) / step_s)
        if not 0 <= idx < len(steps):
            continue
        if row[1] == "host-loadavg1":
            load[idx].append(float(row[2]))
            continue
        name = row[1][len("bookflow-"):] if row[1].startswith("bookflow-") else "k6/other"
        try:
            cells[idx][name].append(float(row[2].rstrip("%")))
        except ValueError:
            pass

names = sorted({n for d in cells.values() for n in d})
always = [n for n in names if n.startswith("api") or n in ("primary", "nginx", "k6/other", "replica")]
busy = [n for n in names if n not in always and max(max(c[n]) for c in cells.values() if n in c) >= 20]
cols = always + busy

print(f"Run {run}  cores={cpus or '?'}  (capacity {cpus*100 if cpus else '?'}% in docker units)\n")
print("| Step rps | " + " | ".join(cols) + " | sum | host load1 |")
print("|---|" + "---|" * (len(cols) + 2))
for i, rps in enumerate(steps):
    row, total = [], 0.0
    for n in cols:
        vals = cells[i].get(n, [])
        if vals:
            row.append(f"{sum(vals)/len(vals):.0f}/{max(vals):.0f}")
            total += sum(vals) / len(vals)
        else:
            row.append("-")
    ld = load.get(i, [])
    print(f"| {rps} | " + " | ".join(row) + f" | {total:.0f} | {(sum(ld)/len(ld)):.1f} |" if ld else
          f"| {rps} | " + " | ".join(row) + f" | {total:.0f} | - |")
print("\nsum = total average CPU of the listed containers (docker %). If it is close to cores*100, the machine itself is the limit;")
print("if one api* stays near 100% while the machine is not full, the Python process is the limit;")
print("if primary is far above 100%, PostgreSQL is.")
