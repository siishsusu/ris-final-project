#!/usr/bin/env python3
"""Використання: timeline.py <nginx_access.log> [кошик, с] [events.txt]"""
import re, sys
from collections import defaultdict
from datetime import datetime, timezone

log = sys.argv[1]; B = int(sys.argv[2]) if len(sys.argv) > 2 else 60
def parse(g, off):
    ts = datetime.strptime(g, "%Y-%m-%dT%H:%M:%S").replace(tzinfo=timezone.utc).timestamp()
    if off and off != "Z":
        s = 1 if off[0] == "+" else -1
        ts -= s * (int(off[1:3]) * 3600 + int(off[-2:]) * 60)
    return ts
events = []
if len(sys.argv) > 3:
    for l in open(sys.argv[3]):
        k, t = l.split(); events.append((k, parse(t.rstrip("Z"), "Z")))
T = re.compile(r"(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})(?:\.\d+)?(Z|[+-]\d{2}:?\d{2})?")
ST = re.compile(r"status=(\d+)"); U = re.compile(r"method=(\w+) uri=(\S+)")
RT = re.compile(r"(?<![a-z_])(?:rt|request_time)=([\d.]+)")
rows = []
for line in open(log, errors="replace"):
    m, s, u = T.search(line), ST.search(line), U.search(line)
    if not (m and s and u): continue
    r = RT.search(line)
    rows.append((parse(m.group(1), m.group(2)), int(s.group(1)), u.group(1), u.group(2), float(r.group(1)) * 1000 if r else None))
if not rows: sys.exit("журнал не розібрано: перевірте формат (head -2 results/nginx/access.log)")
t0 = min(r[0] for r in rows)
D = defaultdict(lambda: dict(n=0, e5=0, e499=0, rd=[], sl=[]))
for ts, st, me, uri, rt in rows:
    d = D[int((ts - t0) // B)]; d["n"] += 1
    d["e5"] += st >= 500; d["e499"] += st == 499
    if rt is not None:
        if me == "GET" and "/availability" in uri: d["rd"].append(rt)
        elif me == "POST" and uri.startswith("/sales"): d["sl"].append(rt)
def p95(a): a = sorted(a); return f"{a[int(0.95 * (len(a) - 1))]:.1f}" if a else "-"
print(f"старт журналу (UTC): {datetime.fromtimestamp(t0, timezone.utc):%F %T}, кошик {B} с")
print(f"{'с':>6}{'запитів':>9}{'5xx':>6}{'499':>5}{'read p95':>10}{'sale p95':>10}  подія")
for k in sorted(D):
    d = D[k]; ev = " ".join(f"<- {n}" for n, t in events if int((t - t0) // B) == k)
    print(f"{k*B:>6}{d['n']:>9}{d['e5']:>6}{d['e499']:>5}{p95(d['rd']):>10}{p95(d['sl']):>10}  {ev}")
