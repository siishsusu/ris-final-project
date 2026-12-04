#!/usr/bin/env python3
"""Charts for the report from the k6 summaries.

  scripts/plot_results.py e1 results/e1_300 results/e1_600 [-o results/plots] [--measure-s 60]
      one figure per directory: actual RPS, p95 and p99 per configuration (one dot per repeat)
  scripts/plot_results.py e4 results/e4_1/3inst results/e4_2/3inst results/e4/3inst [-o results/plots] [--step-s 60]
      one figure: actual vs target RPS and p95 vs target RPS, one line per repeat

Every repeat is drawn; nothing is averaged away. A red cross marks an unstable E4 step
(actual RPS < 95% of target, or 5xx + transport errors > 1%).
"""
import argparse
import json
import re
import statistics
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def val(metric, key):
    return metric.get("values", metric).get(key)


def load(path):
    return json.loads(Path(path).read_text())["metrics"]


def cnt(m, name):
    return val(m[name], "count") if name in m else 0


def trend(m, name, stat):
    return val(m[name], stat) if name in m else None


def plot_e1(directory, out_dir, measure_s):
    d = Path(directory)
    configs = sorted(p for p in d.glob("*inst") if p.is_dir())
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.2))
    target = None
    for ci, cfg in enumerate(configs):
        runs = sorted(cfg.glob("*/summary.json"))
        pts = {"rps": [], "r95": [], "s95": [], "r99": [], "s99": []}
        for r in runs:
            m = load(r)
            pts["rps"].append(cnt(m, "http_reqs{phase:measure}") / measure_s)
            pts["r95"].append(trend(m, "http_req_duration{phase:measure,op:read}", "p(95)"))
            pts["s95"].append(trend(m, "http_req_duration{phase:measure,op:sale}", "p(95)"))
            pts["r99"].append(trend(m, "http_req_duration{phase:measure,op:read}", "p(99)"))
            pts["s99"].append(trend(m, "http_req_duration{phase:measure,op:sale}", "p(99)"))
            meta = r.parent / "meta.txt"
            if meta.exists() and target is None:
                mt = re.search(r"RATE=(\d+)", meta.read_text())
                target = int(mt.group(1)) if mt else None
        xs = [ci + 0.08 * (i - (len(runs) - 1) / 2) for i in range(len(runs))]
        axes[0].scatter(xs, pts["rps"], color="tab:blue")
        for ax, rk, sk in ((axes[1], "r95", "s95"), (axes[2], "r99", "s99")):
            ax.scatter(xs, pts[rk], marker="o", color="tab:blue", label="читання" if ci == 0 else None)
            ax.scatter(xs, pts[sk], marker="^", color="tab:orange", label="продаж" if ci == 0 else None)
            med = statistics.median([x for x in pts[rk] if x is not None]) if any(pts[rk]) else None
            if med:
                ax.hlines(med, ci - 0.25, ci + 0.25, color="gray", linewidth=1)
    labels = [c.name.replace("inst", " інст.") for c in configs]
    titles = ["Фактичний RPS (вимір)", "p95, мс (лог. шкала)", "p99, мс (лог. шкала)"]
    for ax, t in zip(axes, titles):
        ax.set_xticks(range(len(configs)), labels)
        ax.set_title(t)
        ax.grid(alpha=0.3)
    if target:
        axes[0].axhline(target, color="red", linestyle="--", linewidth=1, label=f"ціль {target}")
        axes[0].axhline(0.95 * target, color="red", linestyle=":", linewidth=1, label="95% цілі")
    for ax in axes[1:]:
        ax.set_yscale("log")
    # one legend below the panels so that it never hides data points
    handles, labels = [], []
    for ax in axes[:2]:
        h, l = ax.get_legend_handles_labels()
        handles += h
        labels += l
    fig.legend(handles, labels, loc="lower center", ncol=len(labels), frameon=False)
    fig.suptitle(f"E1: {d.name} — кожна точка один повтор, лінія медіана читання")
    fig.tight_layout(rect=[0, 0.07, 1, 0.95])
    out = Path(out_dir) / f"{d.name}_e1.png"
    fig.savefig(out, dpi=150)
    print("saved", out)


def plot_e4(directories, out_dir, step_s):
    colors = plt.rcParams["axes.prop_cycle"].by_key()["color"]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(13, 4.8))
    top = 0
    for di, directory in enumerate(directories):
        d = Path(directory)
        label = f"{d.parent.name}/{d.name}"
        for k, summary in enumerate(sorted(d.glob("*/summary.json"))):
            m = load(summary)
            targets = sorted(int(x) for key in m for x in re.findall(r"^http_reqs\{step:(\d+)\}$", key))
            actual, p95, bad = [], [], []
            for t in targets:
                reqs = cnt(m, f"http_reqs{{step:{t}}}")
                errs = cnt(m, f"bf_5xx{{step:{t}}}") + cnt(m, f"bf_transport_err{{step:{t}}}")
                actual.append(reqs / step_s)
                p95.append(trend(m, f"http_req_duration{{op:read,step:{t}}}", "p(95)"))
                bad.append(reqs / step_s < 0.95 * t or (reqs and errs / reqs > 0.01))
            c = colors[di % len(colors)]
            kw = dict(color=c, alpha=0.8, marker="o", markersize=4, linewidth=1.2,
                      label=label if k == 0 else None)
            a1.plot(targets, actual, **kw)
            a2.plot(targets, p95, **kw)
            for t, a, pp, b in zip(targets, actual, p95, bad):
                if b:
                    a1.plot(t, a, "x", color="red", markersize=8)
                    a2.plot(t, pp, "x", color="red", markersize=8)
            top = max(top, max(targets, default=0))
    a1.plot([0, top], [0, top], "k--", linewidth=1, label="ідеал (факт = ціль)")
    a1.plot([0, top], [0, 0.95 * top], "k:", linewidth=1, label="95% цілі")
    a1.set_xlabel("Задано, rps"); a1.set_ylabel("Фактично, rps"); a1.set_title("Пропускна здатність")
    a2.set_xlabel("Задано, rps"); a2.set_ylabel("p95 читання, мс"); a2.set_yscale("log"); a2.set_title("Затримка p95")
    for ax in (a1, a2):
        ax.grid(alpha=0.3)
    a1.legend(loc="upper left", fontsize=8)
    fig.suptitle("E4: сходинки навантаження (червоний хрест = нестійка сходинка), кожна лінія один повтор")
    fig.tight_layout()
    out = Path(out_dir) / "e4.png"
    fig.savefig(out, dpi=150)
    print("saved", out)


ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("kind", choices=["e1", "e4"])
ap.add_argument("dirs", nargs="+")
ap.add_argument("-o", "--out", default="results/plots")
ap.add_argument("--measure-s", type=float, default=60.0)
ap.add_argument("--step-s", type=float, default=60.0)
a = ap.parse_args()
Path(a.out).mkdir(parents=True, exist_ok=True)
if a.kind == "e1":
    for d in a.dirs:
        plot_e1(d, a.out, a.measure_s)
else:
    plot_e4(a.dirs, a.out, a.step_s)
