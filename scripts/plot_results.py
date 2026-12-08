#!/usr/bin/env python3
"""Charts for the report from the k6 summaries.

  scripts/plot_results.py e1 results/e1_300 results/e1_600 [-o results/plots] [--measure-s 60]
      one figure per directory: actual RPS, p95 and p99 per configuration (one dot per repeat)
  scripts/plot_results.py e4 results/e4_1/3inst results/e4_2/3inst results/e4/3inst [-o results/plots] [--step-s 60]
      one figure: actual vs target RPS and p95 vs target RPS, one line per repeat

  scripts/plot_results.py e2 results/e2 [--summary results/e2-summary.md] [-o results/plots] [--ttl 5]
      from results/e2/cache<on|off>_pool<N>/<repeat>/summary.json: p95 and p99 (one dot per repeat, no-cache band);
      with --summary also the hit-rate (measured vs model) and freshness panels taken from the summary tables
  scripts/plot_results.py e2 results/e2-summary.md [-o results/plots] [--ttl 5]
      one figure from the E2 summary tables: cache hit rate (measured vs model), p95 vs ID-set size
      (median and min-max, with the no-cache baseline band), and freshness after a sale
  scripts/plot_results.py e3 results/e3 [-o results/plots] [--measure-s 60]
      one figure from results/e3/C_<hot|spread>_<rate>/<repeat>/summary.json: p95, p99 and achieved RPS
      of hot vs spread sales, one dot per repeat
  scripts/plot_results.py e3 results/e3-summary.md [-o results/plots]
      the same kind of figure from the summary table (median and min-max), if summary.json files are not at hand

E1 and E4 draw every repeat from the k6 summaries; nothing is averaged away.
E2 and E3 are drawn from the tables of their *-summary.md files (median and min-max, as in the report),
so the numbers on the charts are the same as in the text. A red cross marks an unstable E4 step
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


RANGE = re.compile(r"([\d.]+)\s*\(([\d.]+)\s*[–-]\s*([\d.]+)\)")  # "5.5 (4.9–7.2)" -> median, min, max


def rng(cell):
    m = RANGE.search(cell)
    if not m:
        raise ValueError(f"cannot parse '{cell}'")
    return tuple(float(x) for x in m.groups())


def errbar(ax, xs, triples, **kw):
    med = [t[0] for t in triples]
    lo = [t[0] - t[1] for t in triples]
    hi = [t[2] - t[0] for t in triples]
    ax.errorbar(xs, med, yerr=[lo, hi], capsize=3, marker="o", markersize=5, linewidth=1.3, **kw)


def find_key(m, name, prefs):
    """Pick the k6 metric 'name{tags}' whose tag set equals the first matching entry of prefs (tag order does not matter)."""
    parsed = {}
    for k in m:
        if k == name:
            parsed[k] = frozenset()
        elif k.startswith(name + "{") and k.endswith("}"):
            parsed[k] = frozenset(k[len(name) + 1:-1].split(","))
    for want in prefs:
        for k, tags in parsed.items():
            if tags == frozenset(want):
                return k
    return None


def plot_e3(root, out_dir, measure_s):
    """E3 part C straight from results/e3/C_<hot|spread>_<rate>/<repeat>/summary.json: one dot per repeat."""
    root = Path(root)
    runs = {}  # (variant, rate) -> list of (rps, p95, p99)
    used = None
    for cfg in sorted(root.glob("C_*_*")):
        mt = re.fullmatch(r"C_(hot|spread)_(\d+)", cfg.name)
        if not mt or not cfg.is_dir():
            continue
        for sj in sorted(cfg.glob("*/summary.json")):
            m = load(sj)
            kd = find_key(m, "http_req_duration", [("phase:measure", "op:sale"), ("phase:measure",), ("op:sale",), ()])
            kr = find_key(m, "http_reqs", [("phase:measure", "op:sale"), ("phase:measure",), ("op:sale",), ()])
            if kd is None or kr is None:
                print("skip (metric not found):", sj)
                continue
            used = used or (kd, kr)
            runs.setdefault((mt.group(1), int(mt.group(2))), []).append(
                (cnt(m, kr) / measure_s, trend(m, kd, "p(95)"), trend(m, kd, "p(99)")))
    if not runs:
        raise SystemExit("E3: no C_*_*/*/summary.json with http_req_duration found under " + str(root))
    print("metrics used:", used)
    rates = sorted({r for _, r in runs})
    style = {"spread": ("tab:blue", "розподілені по парах (spread)", -4), "hot": ("tab:red", "одна гаряча пара (hot)", 4)}
    fig, axes = plt.subplots(1, 3, figsize=(14, 4.4))
    for ax, idx, title in ((axes[0], 1, "p95 продажу, мс (лог. шкала)"), (axes[1], 2, "p99 продажу, мс (лог. шкала)"),
                           (axes[2], 0, "Фактичний RPS, % від заданого")):
        for name, (color, label, shift) in style.items():
            for rate in rates:
                pts = runs.get((name, rate), [])
                ys = [(p[idx] / rate * 100 if idx == 0 else p[idx]) for p in pts if p[idx] is not None]
                xs = [rate + shift + 2.5 * (i - (len(ys) - 1) / 2) for i in range(len(ys))]
                ax.scatter(xs, ys, color=color, label=label if rate == rates[0] else None)
                if ys:
                    ax.hlines(statistics.median(ys), rate + shift - 8, rate + shift + 8, color=color, linewidth=1)
        ax.set_xticks(rates)
        ax.set_xlabel("Задано, rps")
        ax.set_title(title)
        ax.grid(alpha=0.3)
    for ax in axes[:2]:
        ax.set_yscale("log")
    axes[2].axhline(100, color="k", linestyle="--", linewidth=1)
    axes[2].axhline(95, color="k", linestyle=":", linewidth=1)
    axes[0].set_ylabel("мс")
    axes[2].set_ylabel("%")
    axes[0].legend(fontsize=8, loc="upper left")
    fig.suptitle("E3: продажі однієї книги проти розподілених — кожна точка один повтор, лінія медіана")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    out = Path(out_dir) / "e3_hot_sku.png"
    fig.savefig(out, dpi=150)
    print("saved", out)



def plot_e2(root, out_dir, summary_md, ttl):
    """E2 straight from results/e2/cache<on|off>_pool<N>/<repeat>/summary.json: one dot per repeat.
    With --summary (e2-summary.md) the hit-rate and freshness panels are added from its tables."""
    root = Path(root)
    on, off = {}, []  # on: pool -> [(p95, p99)], off: all no-cache runs (the pool size does not matter without a cache)
    used = None
    for cfg in sorted(root.glob("cache*_pool*")):
        mt = re.fullmatch(r"cache(on|off)_pool(\d+)", cfg.name)
        if not mt or not cfg.is_dir():
            continue
        for sj in sorted(cfg.glob("*/summary.json")):
            m = load(sj)
            kd = find_key(m, "http_req_duration", [("phase:measure", "op:read"), ("phase:measure",), ("op:read",), ()])
            if kd is None:
                print("skip (metric not found):", sj)
                continue
            used = used or kd
            pt = (trend(m, kd, "p(95)"), trend(m, kd, "p(99)"))
            if mt.group(1) == "on":
                on.setdefault(int(mt.group(2)), []).append(pt)
            else:
                off.append(pt)
    if not on:
        raise SystemExit("E2: no cacheon_pool*/*/summary.json with http_req_duration found under " + str(root))
    print("metric used:", used)
    pools = sorted(on)

    text = Path(summary_md).read_text() if summary_md else None
    panels = ["p95", "p99"] + (["hit", "fresh"] if text else [])
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.4)) if not text else plt.subplots(2, 2, figsize=(13, 8.4))
    axes = list(axes.flat)
    for ax, (idx, key) in zip(axes, ((0, "p95"), (1, "p99"))):
        offv = [p[idx] for p in off if p[idx] is not None]
        if offv:
            ax.axhspan(min(offv), max(offv), color="tab:red", alpha=0.12, label="кеш off: мін–макс (усі прогони)")
            ax.axhline(statistics.median(offv), color="tab:red", linestyle="--", linewidth=1,
                       label=f"кеш off: медіана {statistics.median(offv):.1f} мс")
        for pool in pools:
            ys = [p[idx] for p in on[pool] if p[idx] is not None]
            xs = [pool * (1 + 0.04 * (i - (len(ys) - 1) / 2)) for i in range(len(ys))]
            ax.scatter(xs, ys, color="tab:blue", label="кеш on: повтор" if pool == pools[0] else None)
            if ys:
                ax.hlines(statistics.median(ys), pool * 0.9, pool * 1.1, color="tab:blue", linewidth=1)
        ax.set_xscale("log")
        ax.set_xlabel("Розмір набору ID книг (ID_POOL)")
        ax.set_ylabel(f"{key} читання, мс")
        ax.set_title(f"Затримка {key}: кеш on проти кеш off")
        ax.legend(fontsize=8, loc="upper left")
    if text:
        sweep = text[text.index("Частина 1б"):]
        rows = []
        for line in sweep.splitlines():
            c = [x.strip() for x in line.strip().strip("|").split("|")]
            if len(c) >= 6 and re.fullmatch(r"\d+", c[0]) and re.fullmatch(r"[\d.]+", c[1]) and RANGE.search(c[5]):
                rows.append((int(c[0]), float(c[2]), float(c[3])))
        a = axes[2]
        a.plot([r[0] for r in rows], [r[1] for r in rows], "-", color="gray", label="модель 1 − 1/(1+x)")
        a.plot([r[0] for r in rows], [r[2] for r in rows], "o", color="tab:blue", label="виміряно")
        a.set_xscale("log")
        a.set_xlabel("Розмір набору ID книг (ID_POOL)")
        a.set_ylabel("Влучань у кеш, %")
        a.set_title("Частка влучань: модель і вимір (з e2-summary.md)")
        a.legend(fontsize=8, loc="lower left")
        fresh = []
        for line in text.splitlines():
            c = [x.strip() for x in line.strip().strip("|").split("|")]
            if len(c) == 4 and re.fullmatch(r"\d", c[0]) and "→" in c[1] and re.fullmatch(r"[\d.]+", c[2]):
                fresh.append((int(c[0]), float(c[2]), float(c[3])))
        a = axes[3]
        if fresh:
            xs = [f[0] for f in fresh]
            a.plot(xs, [f[1] for f in fresh], "o", color="tab:orange", label="останнє старе значення")
            a.plot(xs, [f[2] for f in fresh], "s", color="tab:green", label="перше нове значення")
            a.axhline(ttl, color="red", linestyle="--", linewidth=1, label=f"TTL = {ttl:g} с")
            a.set_ylim(min(f[1] for f in fresh) - 0.15, ttl + 0.15)
            a.set_xticks(xs)
        a.set_xlabel("Прогін")
        a.set_ylabel("Час після відповіді на продаж, с")
        a.set_title("Свіжість: старий залишок після продажу (з e2-summary.md)")
        a.legend(fontsize=8, loc="lower right")
    for ax in axes:
        ax.grid(alpha=0.3)
    fig.suptitle("E2: кеш доступності (800 rps, 3 інстанси) — кожна точка один повтор, риска медіана")
    fig.tight_layout(rect=[0, 0, 1, 0.95])
    out = Path(out_dir) / "e2_cache.png"
    fig.savefig(out, dpi=150)
    print("saved", out)


ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("kind", choices=["e1", "e2", "e3", "e4"])
ap.add_argument("dirs", nargs="+")
ap.add_argument("-o", "--out", default="results/plots")
ap.add_argument("--measure-s", type=float, default=60.0)
ap.add_argument("--step-s", type=float, default=60.0)
ap.add_argument("--summary", default=None, help="E2 from a directory: e2-summary.md for the hit-rate and freshness panels")
ap.add_argument("--ttl", type=float, default=5.0, help="E2: cache TTL in seconds (line on the freshness panel)")
a = ap.parse_args()
Path(a.out).mkdir(parents=True, exist_ok=True)
if a.kind == "e1":
    for d in a.dirs:
        plot_e1(d, a.out, a.measure_s)
elif a.kind == "e2":
    for f in a.dirs:
        if Path(f).is_dir():
            plot_e2(f, a.out, a.summary, a.ttl)
        else:
            # plot_e2(f, a.out, a.ttl)
            pass
elif a.kind == "e3":
    for f in a.dirs:
        if Path(f).is_dir():
            plot_e3(f, a.out, a.measure_s)
        else:
            # plot_e3(f, a.out)
            pass
else:
    plot_e4(a.dirs, a.out, a.step_s)