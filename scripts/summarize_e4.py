#!/usr/bin/env python3
"""E4 table per repeat from results/e4/<config>/<repeat>/summary.json.

Usage: scripts/summarize_e4.py results/e4/3inst [STEP_S]

A step is UNSTABLE when actual RPS < 95% of the target or technical errors
(5xx + transport) exceed 1% of requests (criterion proposed in docs/experiments.md).
The limit is reported as an interval: last stable step .. first unstable step.
"""
import json
import re
import sys
from pathlib import Path

root = Path(sys.argv[1])
step_s = float(sys.argv[2]) if len(sys.argv) > 2 else 60.0


def v(metric, key):
    return metric.get("values", metric).get(key)


def analyse(path: Path):
    m = json.loads(path.read_text())["metrics"]
    targets = sorted(int(x) for k in m for x in re.findall(r"^http_reqs\{step:(\d+)\}$", k))

    def cnt(name):
        return v(m[name], "count") if name in m else 0

    def p(name, stat):
        return v(m[name], stat) if name in m else None

    rows, base_p95 = [], None
    for t in targets:
        reqs = cnt(f"http_reqs{{step:{t}}}")
        errs = cnt(f"bf_5xx{{step:{t}}}") + cnt(f"bf_transport_err{{step:{t}}}")
        actual = reqs / step_s
        err_pct = 100.0 * errs / reqs if reqs else 0.0
        r95 = p(f"http_req_duration{{op:read,step:{t}}}", "p(95)")
        base_p95 = base_p95 or r95
        rows.append({
            "target": t, "actual": actual, "ratio": actual / t, "err_pct": err_pct, "reqs": reqs,
            "dropped": cnt(f"dropped_iterations{{step:{t}}}"),
            "r95": r95, "r99": p(f"http_req_duration{{op:read,step:{t}}}", "p(99)"),
            "s95": p(f"http_req_duration{{op:sale,step:{t}}}", "p(95)"),
            "s99": p(f"http_req_duration{{op:sale,step:{t}}}", "p(99)"),
            "growth": (r95 / base_p95) if r95 and base_p95 else None,
            "stable": actual / t >= 0.95 and err_pct <= 1.0,
        })
    return rows


def f(x, nd=1):
    return "-" if x is None else f"{x:.{nd}f}"


out, first_unstable = [], {}
for summary in sorted(root.glob("*/summary.json")):
    rep = summary.parent.name
    rows = analyse(summary)
    out += [f"### Repeat {rep}", "",
            "| Target | Actual RPS | % of target | Errors % | Dropped | read p95 | read p99 | sale p95 | sale p99 | read p95 vs first step | Stable |",
            "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        out.append(f"| {r['target']} | {r['actual']:.0f} | {100*r['ratio']:.0f}% | {r['err_pct']:.2f} | {r['dropped']} | "
                   f"{f(r['r95'])} | {f(r['r99'])} | {f(r['s95'])} | {f(r['s99'])} | "
                   f"{'-' if r['growth'] is None else f'x{r['growth']:.0f}'} | {'yes' if r['stable'] else '**NO**'} |")
    bad = [r["target"] for r in rows if not r["stable"]]
    good_before = [r["target"] for r in rows if r["stable"] and (not bad or r["target"] < bad[0])]
    first_unstable[rep] = bad[0] if bad else None
    out += ["", f"Last stable step: {good_before[-1] if good_before else 'none'}; "
                f"first unstable step: {bad[0] if bad else 'none (all steps stable; limit is above the highest tested)'}", ""]

vals = set(first_unstable.values())
out.append("**Confirmed:** both repeats agree on the first unstable step." if len(first_unstable) > 1 and len(vals) == 1
           else "**Not confirmed:** repeats disagree or only one repeat exists - rerun the steps around the boundary.")
text = "\n".join(out)
(root / "summary.md").write_text(text + "\n")
print(text)
