#!/usr/bin/env python3
"""One line per run, to find which repeats were unstable and what happened around them.

Usage: scripts/list_runs.py [results/e1]   (MEASURE_S as 2nd argument, default 60)
Columns: config, repeat, start time, RPS, read/sale p95, 5xx, 409, dropped,
         max replica lag and max 5xx per interval from the run's metrics.csv.
"""
import csv
import json
import sys
from pathlib import Path

root = Path(sys.argv[1] if len(sys.argv) > 1 else "results/e1")
measure_s = float(sys.argv[2]) if len(sys.argv) > 2 else 60.0


def v(metric, key):
    return metric.get("values", metric).get(key)


def cnt(m, name):
    return v(m[name], "count") if name in m else 0


rows = []
for summary in sorted(root.glob("*inst/*/summary.json")):
    run = summary.parent
    m = json.loads(summary.read_text())["metrics"]
    meta = {}
    if (run / "meta.txt").exists():
        for line in (run / "meta.txt").read_text().splitlines():
            if "=" in line:
                k, _, val = line.partition("=")
                meta.setdefault(k.strip(), val.strip())
    lag = err = ""
    mfile = run / "metrics.csv"
    if mfile.exists():
        data = list(csv.DictReader(mfile.open()))
        lags = [int(r["replay_lag_bytes"]) for r in data if r.get("replay_lag_bytes", "") != ""]
        errs = [int(r["http_5xx"]) for r in data if r.get("http_5xx", "") != ""]
        lag = max(lags) if lags else ""
        err = max(errs) if errs else ""
    p = lambda name: v(m[name], "p(95)") if name in m else None
    rows.append([
        run.parent.name, run.name, meta.get("date_utc", "")[5:16].replace("T", " "),
        f"{cnt(m, 'http_reqs{phase:measure}') / measure_s:.0f}",
        f"{p('http_req_duration{phase:measure,op:read}') or 0:.1f}",
        f"{p('http_req_duration{phase:measure,op:sale}') or 0:.1f}",
        cnt(m, "bf_5xx{phase:measure}"), cnt(m, "bf_expected_409{phase:measure}"),
        cnt(m, "dropped_iterations{phase:measure}"), lag, err,
    ])

head = ["config", "rep", "start (UTC)", "rps", "read_p95", "sale_p95", "5xx", "409", "dropped", "max_lag_B", "max_5xx/int"]
widths = [max(len(str(x)) for x in col) for col in zip(head, *rows)] if rows else []
for r in [head] + rows:
    print("  ".join(str(x).rjust(w) for x, w in zip(r, widths)))
