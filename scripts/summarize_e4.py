#!/usr/bin/env python3
"""E4 tables from results/e4/<config>/<repeat>/summary.json.

Usage: scripts/summarize_e4.py DIR [DIR ...] [STEP_S]
  One DIR  -> per-repeat tables + summary.md in DIR.
  Several  -> the same tables, plus one combined verdict over all repeats of all DIRs
              (printed only, nothing is written).

A step is UNSTABLE when actual RPS < 95% of the target or technical errors
(5xx + transport) exceed 1% of requests (criterion proposed in docs/experiments.md).

The verdict is built from how often each step was stable, because near the limit the
behaviour is not monotonic (a step can fail while a higher one passes).
"""
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

args = sys.argv[1:]
step_s = 60.0
if args and re.fullmatch(r"\d+(\.\d+)?", args[-1]):
    step_s = float(args.pop())
roots = [Path(a) for a in args]
if not roots:
    sys.exit(__doc__)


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
            "target": t, "actual": actual, "ratio": actual / t, "err_pct": err_pct,
            "dropped": max(0, round(t * step_s - reqs)),   # shortfall: dropped_iterations is not step-tagged
            "r95": r95, "r99": p(f"http_req_duration{{op:read,step:{t}}}", "p(99)"),
            "s95": p(f"http_req_duration{{op:sale,step:{t}}}", "p(95)"),
            "s99": p(f"http_req_duration{{op:sale,step:{t}}}", "p(99)"),
            "growth": (r95 / base_p95) if r95 and base_p95 else None,
            "stable": actual / t >= 0.95 and err_pct <= 1.0,
        })
    return rows


def f(x, nd=1):
    return "-" if x is None else f"{x:.{nd}f}"


out, stable_by_step = [], defaultdict(list)
for root in roots:
    for summary in sorted(root.glob("*/summary.json")):
        rep = f"{root.name}/{summary.parent.name}" if len(roots) > 1 else summary.parent.name
        rows = analyse(summary)
        out += [f"### Repeat {rep}", "",
                "| Target | Actual RPS | % of target | Errors % | Dropped | read p95 | read p99 | sale p95 | sale p99 | read p95 vs first step | Stable |",
                "|---|---|---|---|---|---|---|---|---|---|---|"]
        for r in rows:
            stable_by_step[r["target"]].append(r["stable"])
            g = "-" if r["growth"] is None else "x%.0f" % r["growth"]
            out.append(f"| {r['target']} | {r['actual']:.0f} | {100*r['ratio']:.0f}% | {r['err_pct']:.2f} | {r['dropped']} | "
                       f"{f(r['r95'])} | {f(r['r99'])} | {f(r['s95'])} | {f(r['s99'])} | {g} | {'yes' if r['stable'] else '**NO**'} |")
        out.append("")

if stable_by_step:
    out += ["### Verdict over all repeats", "", "| Target | Runs | Stable in | Share |", "|---|---|---|---|"]
    steps = sorted(stable_by_step)
    for t in steps:
        s = stable_by_step[t]
        out.append(f"| {t} | {len(s)} | {sum(s)} | {100*sum(s)/len(s):.0f}% |")
    all_ok = [t for t in steps if all(stable_by_step[t])]
    contiguous = []
    for t in steps:
        if all(stable_by_step[t]):
            contiguous.append(t)
        else:
            break
    first_some_bad = next((t for t in steps if not all(stable_by_step[t])), None)
    first_all_bad = next((t for t in steps if not any(stable_by_step[t])), None)
    out += ["",
            f"- Stable in ALL runs up to: **{contiguous[-1] if contiguous else 'none'}** rps (continuous from the lowest step).",
            f"- First step that was unstable in at least one run: **{first_some_bad or 'none'}**.",
            f"- First step unstable in ALL runs: **{first_all_bad or 'none'}**.",
            "- Steps between the first two lines are a transition zone: report them as an interval, not as one number.",
            "- Only compare steps run the same number of times; each step with fewer than 2 runs is unconfirmed."]

text = "\n".join(out)
if len(roots) == 1:
    (roots[0] / "summary.md").write_text(text + "\n")
print(text)
