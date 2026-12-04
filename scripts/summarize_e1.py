#!/usr/bin/env python3
"""Builds the E1 table from results/e1/<config>/<repeat>/summary.json.

For each configuration: per-repeat values, median and range (min-max).
Actual RPS = successful-phase request count / MEASURE_S. (k6 divides tagged counters by
the WHOLE test duration, so its own "rate" for phase:measure is too low - do not use it.)
"""
import json
import re
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "results" / "e1"
MEASURE_S = float(sys.argv[1]) if len(sys.argv) > 1 else 60.0


def val(metric: dict, key: str):
    return metric.get("values", metric).get(key)


def load(path: Path) -> dict:
    m = json.loads(path.read_text())["metrics"]

    def trend(name, stat):
        return val(m[name], stat) if name in m else None

    def count(name):
        return val(m[name], "count") if name in m else 0

    reqs = count("http_reqs{phase:measure}")
    # k6 does not copy the scenario tags onto dropped_iterations, so the tagged counter is
    # always 0. Use the shortfall instead: planned iterations (RATE x MEASURE_S) minus requests.
    meta = (path.parent / "meta.txt").read_text() if (path.parent / "meta.txt").exists() else ""
    rate = re.search(r"-e RATE=(\d+(?:\.\d+)?)", meta)
    shortfall = max(0, round(float(rate.group(1)) * MEASURE_S - reqs)) if rate else None
    return {
        "rps": reqs / MEASURE_S,
        "read_p95": trend("http_req_duration{phase:measure,op:read}", "p(95)"),
        "read_p99": trend("http_req_duration{phase:measure,op:read}", "p(99)"),
        "sale_p95": trend("http_req_duration{phase:measure,op:sale}", "p(95)"),
        "sale_p99": trend("http_req_duration{phase:measure,op:sale}", "p(99)"),
        "5xx": count("bf_5xx{phase:measure}"),
        "transport": count("bf_transport_err{phase:measure}"),
        "409": count("bf_expected_409{phase:measure}"),
        "unexp4xx": count("bf_unexpected_4xx{phase:measure}"),
        "dropped": shortfall,
    }


def fmt(x, nd=1):
    return "-" if x is None else f"{x:.{nd}f}"


def cell(values, nd=1):
    vals = [v for v in values if v is not None]
    if not vals:
        return "-"
    if len(vals) == 1:
        return fmt(vals[0], nd)
    return f"{fmt(statistics.median(vals), nd)} ({fmt(min(vals), nd)}-{fmt(max(vals), nd)})"


def main():
    configs = sorted(p for p in ROOT.glob("*inst") if p.is_dir())
    if not configs:
        sys.exit(f"no results under {ROOT}")
    lines = [
        "| Config | Repeats | RPS | read p95 ms | read p99 ms | sale p95 ms | sale p99 ms | 5xx | transport err | 409 | other 4xx | dropped |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for cfg in configs:
        runs = [load(f) for f in sorted(cfg.glob("*/summary.json"))]
        if not runs:
            continue
        col = lambda k: [r[k] for r in runs]
        lines.append(
            f"| {cfg.name} | {len(runs)} | {cell(col('rps'))} | {cell(col('read_p95'), 2)} | "
            f"{cell(col('read_p99'), 2)} | {cell(col('sale_p95'), 2)} | {cell(col('sale_p99'), 2)} | "
            f"{sum(col('5xx'))} | {sum(col('transport'))} | {sum(col('409'))} | "
            f"{sum(col('unexp4xx'))} | {sum(x or 0 for x in col('dropped'))} |"
        )
    lines.append("")
    lines.append("Cells are median (min-max) over repeats; error columns are sums over repeats. "
                 "Non-zero 409 means stock ran out: the comparison is not clean.")
    text = "\n".join(lines)
    (ROOT / "summary.md").write_text(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
