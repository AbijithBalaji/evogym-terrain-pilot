"""
Pilot v2 analysis: the comparisons decided in advance in Pilot_v2_Design.md.

  python analyze.py results_v2

Reads every run folder (F_seed*, V_seed*, FI_seed*, VIA_seed*, VIN_seed*), needs log.csv,
config.json and unseen.csv (run test_unseen.py --root results_v2 first).
Writes results_v2/summary.md and plots in figures_v2/.

Statistics: two-sided Mann-Whitney U on per-seed values, Vargha-Delaney A12 effect size,
Holm correction over the five primary comparisons C1-C5.
"""
import argparse
import csv
import glob
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.stats import mannwhitneyu

import evo

ORDER = ["F", "V", "FI", "VIA", "VIN", "FIiso"]
MODE_TO_COND = {"fixed": "F", "varied": "V", "FI": "FI", "VIA": "VIA", "VIN": "VIN", "FIiso": "FIiso"}
LABEL = {"F": "F: flat", "V": "V: flat+stairs (avg)", "FI": "FI: islands, flat",
         "VIA": "VIA: islands, avg", "VIN": "VIN: islands, own terrain",
         "FIiso": "FIiso: islands, flat, no migration"}
COLOR = {"F": "#2a78d6", "V": "#eb6834", "FI": "#1baf7a", "VIA": "#eda100", "VIN": "#e87ba4",
         "FIiso": "#008300"}
INK, MUTED, GRID, AXIS, BG = "#0b0b0b", "#898781", "#e1e0d9", "#c3c2b7", "#fcfcfb"
CORE_HELD = evo.HELD_OUT                                  # 4 core held-out terrains
STRICT_HELD = [e for e in evo.HELD_OUT if "Stepper" not in e]  # unrelated to stairs

# primary comparisons, decided before running (see the design doc)
PRIMARY = [
    ("C1", "V", "F", "heldout", "higher", "Averaged variation generalises better (H1)"),
    ("C2", "V", "F", "div_final", "none", "Averaged variation does not raise diversity (H1)"),
    ("C3", "FI", "F", "div_final", "higher", "Islands raise diversity (H2)"),
    ("C4", "VIN", "FI", "div_final", "higher", "Terrain niches raise diversity beyond islands (H3)"),
    ("C5", "VIN", "V", "heldout", "not_lower", "Terrain niches generalise at least as well (H3)"),
]
SECONDARY = [
    ("S1", "VIA", "V", "div_final"), ("S2", "VIA", "FI", "div_final"),
    ("S3", "VIA", "V", "heldout"), ("S4", "FI", "F", "heldout"),
    ("S5", "V", "F", "strict"), ("S6", "VIN", "V", "strict"),
    ("S7", "V", "F", "flat"), ("S8", "FI", "F", "flat"), ("S9", "VIN", "V", "div_final"),
]
# added after seeing the v2 results (exploratory, not part of the pre-registered family)
EXPLORATORY = [
    ("E1", "VIN", "FIiso", "div_final", "Terrain niches vs fully isolated flat islands"),
    ("E2", "FIiso", "FI", "div_final", "Does removing migration keep diversity?"),
    ("E3", "FIiso", "F", "div_final", "Isolated islands vs single population"),
    ("E4", "VIN", "FIiso", "heldout", "Generalisation: niches vs isolation"),
    ("E5", "FIiso", "FI", "flat", "Cost of no migration on flat score"),
]
METRIC_NAME = {"heldout": "held-out score (4 terrains)", "strict": "strictly unseen score (3 terrains)",
               "flat": "flat score", "div_final": "final diversity (T&A distance)",
               "div_final_hamming": "final diversity (cells that differ)",
               "within": "final within-island diversity (T&A)", "failures": "failures on held-out terrain",
               "evals": "simulations used", "gens": "generations"}


def a12(x, y):
    """Vargha-Delaney A12: probability that a value from x is larger than one from y."""
    x, y = np.asarray(x), np.asarray(y)
    gt = (x[:, None] > y[None, :]).sum()
    eq = (x[:, None] == y[None, :]).sum()
    return (gt + 0.5 * eq) / (len(x) * len(y))


def a12_size(a):
    d = abs(a - 0.5)
    return "negligible" if d < 0.06 else "small" if d < 0.14 else "medium" if d < 0.21 else "large"


def holm(pvals):
    order = np.argsort(pvals)
    adj = np.empty(len(pvals))
    running = 0.0
    for rank, i in enumerate(order):
        running = max(running, (len(pvals) - rank) * pvals[i])
        adj[i] = min(1.0, running)
    return adj


def load_runs(root):
    runs = {c: [] for c in ORDER}
    for d in sorted(glob.glob(os.path.join(root, "*"))):
        if not os.path.exists(os.path.join(d, "unseen.csv")):
            continue
        cfg = json.load(open(os.path.join(d, "config.json")))
        cond = MODE_TO_COND.get(cfg["mode"])
        if cond is None:
            continue
        log = list(csv.DictReader(open(os.path.join(d, "log.csv"))))
        rows = list(csv.reader(open(os.path.join(d, "unseen.csv"))))
        envs = rows[0][2:]
        sc = np.array([[float(v) for v in r[2:]] for r in rows[1:]])
        core = sc[:, [envs.index(e) for e in CORE_HELD]]
        strict = sc[:, [envs.index(e) for e in STRICT_HELD]]
        last = log[-1]
        runs[cond].append(dict(
            seed=cfg["seed"], path=d, log=log,
            heldout=float(core.mean()), strict=float(strict.mean()),
            flat=float(sc[:, envs.index("Walker-v0")].mean()),
            failures=int((core < 0).sum()),
            div_final=float(last["diversity_ta"]), div_final_hamming=float(last["diversity"]),
            within=float(last.get("within_island_diversity_ta", last["diversity_ta"])),
            evals=int(last["evaluations"]), gens=len(log)))
    for c in ORDER:
        runs[c].sort(key=lambda r: r["seed"])
    return runs


def vals(runs, cond, metric):
    return np.array([r[metric] for r in runs[cond]], dtype=float)


def compare(runs, a, b, metric):
    x, y = vals(runs, a, metric), vals(runs, b, metric)
    if len(x) < 2 or len(y) < 2:
        return None
    p = mannwhitneyu(x, y, alternative="two-sided").pvalue
    return dict(n=(len(x), len(y)), p=float(p), a12=float(a12(x, y)),
                med_a=float(np.median(x)), med_b=float(np.median(y)))


def verdict(res, expect, p_adj):
    if res is None:
        return "not enough runs"
    a = res["a12"]
    sig = p_adj < 0.05
    if expect == "higher":
        if sig and a > 0.5:
            return "supported"
        if sig and a < 0.5:
            return "contradicted (significant, opposite direction)"
        return f"inconclusive ({'same' if a > 0.5 else 'opposite'} direction, {a12_size(a)} effect)"
    if expect == "none":
        if sig:
            return f"contradicted (significant difference, A12 {a:.2f})"
        if a12_size(a) in ("negligible", "small"):
            return "consistent (no significant difference, " + a12_size(a) + " effect)"
        return f"inconclusive (not significant, but a {a12_size(a)} effect: A12 {a:.2f})"
    if expect == "not_lower":
        if sig and a < 0.5:
            return "contradicted (significantly lower)"
        return "consistent (not significantly lower)" + (" and higher" if sig and a > 0.5 else "")
    return "?"


def fmt_med(v, integer=False):
    if len(v) == 0:
        return "-"
    q1, q3 = np.percentile(v, [25, 75])
    if integer:
        return f"{np.median(v):.0f} [{q1:.0f}, {q3:.0f}]"
    return f"{np.median(v):.2f} [{q1:.2f}, {q3:.2f}]"


def setup_axes(ax, title, ylabel, note=None):
    ax.set_facecolor(BG)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(AXIS)
    ax.tick_params(colors=MUTED)
    ax.grid(True, color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    ax.set_title(title, loc="left", fontsize=13, fontweight="bold", color=INK, pad=22 if note else 6)
    if note:
        ax.text(0, 1.02, note, transform=ax.transAxes, fontsize=9.5, color=MUTED, va="bottom")
    ax.set_ylabel(ylabel, color=INK)


def strip_plot(runs, metric, title, ylabel, path, note=None):
    conds = [c for c in ORDER if runs[c]]
    fig, ax = plt.subplots(figsize=(9, 4.8), facecolor=BG)
    rng = np.random.default_rng(0)
    for k, c in enumerate(conds):
        v = vals(runs, c, metric)
        x = k + rng.uniform(-0.12, 0.12, len(v))
        ax.scatter(x, v, s=36, color=COLOR[c], edgecolor=BG, linewidth=1.5, zorder=3)
        med = np.median(v)
        ax.plot([k - 0.28, k + 0.28], [med, med], color=INK, lw=2, zorder=4)
        ax.annotate(f"{med:.2f}", (k + 0.3, med), va="center", fontsize=9, color=INK)
    ax.set_xticks(range(len(conds)), [LABEL[c].replace(": ", "\n").replace(", ", ",\n", 1) if len(LABEL[c]) > 20 else LABEL[c].replace(": ", "\n") for c in conds], fontsize=9)
    ax.grid(axis="x", visible=False)
    setup_axes(ax, title, ylabel, note)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def diversity_over_time(runs, path):
    fig, ax = plt.subplots(figsize=(8, 4.6), facecolor=BG)
    grid = np.linspace(0, 900, 91)
    for c in ORDER:
        if not runs[c]:
            continue
        curves = []
        for r in runs[c]:
            ev = np.array([float(x["evaluations"]) for x in r["log"]])
            dv = np.array([float(x["diversity_ta"]) for x in r["log"]])
            curves.append(np.interp(grid, ev, dv, left=np.nan, right=np.nan))
        curves = np.array(curves)
        med = np.nanmedian(curves, axis=0)
        q1, q3 = np.nanpercentile(curves, [25, 75], axis=0)
        ok = ~np.isnan(med)
        ax.fill_between(grid[ok], q1[ok], q3[ok], color=COLOR[c], alpha=0.15, lw=0)
        ax.plot(grid[ok], med[ok], color=COLOR[c], lw=2, label=f"{LABEL[c]} ({len(runs[c])} seeds)")
    ax.legend(frameon=False, fontsize=9, loc="upper right")
    ax.set_xlabel("Simulations used (equal budget)", color=INK)
    setup_axes(ax, "Body diversity during evolution", "Mean pairwise body distance (T&A, 0-25)",
               note="Median over seeds; band = middle 50% of seeds. All robots pooled across islands.")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("root", nargs="?", default="results_v2")
    ap.add_argument("--figures", default="figures_v2")
    ap.add_argument("--v1", default="results", help="v1 results folder, for the reproduction check")
    args = ap.parse_args()
    runs = load_runs(args.root)
    os.makedirs(args.figures, exist_ok=True)
    out = []
    w = out.append

    w("# Pilot v2 results\n")
    w("Pre-registered comparisons from Pilot_v2_Design.md. Values are per seed; "
      "tables show median [25th, 75th percentile].\n")

    # reproduction check against v1
    checks = []
    for cond, v1name in (("F", "fixed"), ("V", "varied")):
        for r in runs[cond]:
            v1log = os.path.join(args.v1, f"{v1name}_seed{r['seed']}", "log.csv")
            if os.path.exists(v1log):
                a = [x["best"] for x in csv.DictReader(open(v1log))]
                b = [x["best"] for x in r["log"]]
                checks.append((cond, r["seed"], a == b))
    if checks:
        ok = all(c[2] for c in checks)
        w(f"**Reproduction check (v1 vs v2, same seeds):** {'PASSED' if ok else 'FAILED'} "
          f"({sum(c[2] for c in checks)}/{len(checks)} runs identical).\n")

    w("## Per condition\n")
    metrics = ["heldout", "strict", "flat", "failures", "div_final", "div_final_hamming", "within", "evals", "gens"]
    w("| Measure | " + " | ".join(f"{c} (n={len(runs[c])})" for c in ORDER) + " |")
    w("|---|" + "---|" * len(ORDER))
    for m in metrics:
        w(f"| {METRIC_NAME[m]} | " + " | ".join(fmt_med(vals(runs, c, m), m in ("evals", "gens", "failures")) for c in ORDER) + " |")
    w("")

    w("## Primary comparisons (Holm-corrected)\n")
    w("| # | Claim | Measure | Median A vs B | A12 | p | p (Holm) | Verdict |")
    w("|---|---|---|---|---|---|---|---|")
    res = [compare(runs, a, b, m) for _, a, b, m, _, _ in PRIMARY]
    ps = np.array([r["p"] if r else 1.0 for r in res])
    padj = holm(ps)
    for (cid, a, b, m, expect, claim), r, pa in zip(PRIMARY, res, padj):
        if r is None:
            w(f"| {cid} | {claim} | {METRIC_NAME[m]} | - | - | - | - | not enough runs |")
            continue
        w(f"| {cid} | {claim} ({a} vs {b}) | {METRIC_NAME[m]} | {r['med_a']:.2f} vs {r['med_b']:.2f} | "
          f"{r['a12']:.2f} ({a12_size(r['a12'])}) | {r['p']:.3f} | {pa:.3f} | {verdict(r, expect, pa)} |")
    w("")
    w("A12 = chance that a random seed of A beats a random seed of B (0.5 = no difference; "
      "0.64 medium, 0.71 large). With 10 vs 10 seeds only large effects are reliably detected.\n")

    w("## Secondary comparisons (not corrected, for description only)\n")
    w("| # | A vs B | Measure | Median A vs B | A12 | p |")
    w("|---|---|---|---|---|---|")
    for cid, a, b, m in SECONDARY:
        r = compare(runs, a, b, m)
        if r:
            w(f"| {cid} | {a} vs {b} | {METRIC_NAME[m]} | {r['med_a']:.2f} vs {r['med_b']:.2f} | "
              f"{r['a12']:.2f} ({a12_size(r['a12'])}) | {r['p']:.3f} |")
    w("")
    if runs["FIiso"]:
        w("## Exploratory control (added after seeing the results, not corrected)\n")
        w("FIiso = islands on flat ground with no migration. If VIN's extra diversity came only from "
          "islands being cut off from each other, FIiso should be about as diverse as VIN.\n")
        w("| # | Question | A vs B | Measure | Median A vs B | A12 | p |")
        w("|---|---|---|---|---|---|---|")
        for cid, a, b, m, q in EXPLORATORY:
            r = compare(runs, a, b, m)
            if r:
                w(f"| {cid} | {q} | {a} vs {b} | {METRIC_NAME[m]} | {r['med_a']:.2f} vs {r['med_b']:.2f} | "
                  f"{r['a12']:.2f} ({a12_size(r['a12'])}) | {r['p']:.3f} |")
        w("")
    w("Figures: " + ", ".join(f"`{args.figures}/{f}`" for f in
                              ("diversity_v2.png", "final_diversity_v2.png", "heldout_v2.png", "flat_v2.png")))

    text = "\n".join(out)
    with open(os.path.join(args.root, "summary.md"), "w", encoding="utf-8") as f:
        f.write(text)
    print(text)

    diversity_over_time(runs, os.path.join(args.figures, "diversity_v2.png"))
    strip_plot(runs, "div_final", "Final body diversity", "Mean pairwise body distance (T&A)",
               os.path.join(args.figures, "final_diversity_v2.png"), note="One dot per seed; line = median")
    strip_plot(runs, "heldout", "Score on held-out terrain", "Mean reward, top 5 robots, 4 terrains",
               os.path.join(args.figures, "heldout_v2.png"), note="One dot per seed; line = median")
    strip_plot(runs, "flat", "Score on flat ground", "Mean reward, top 5 robots",
               os.path.join(args.figures, "flat_v2.png"), note="One dot per seed; line = median")
    print(f"\nWrote {args.root}/summary.md and figures in {args.figures}/")


if __name__ == "__main__":
    main()
