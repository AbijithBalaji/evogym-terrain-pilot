"""Extra checks on the pilot v2 runs that analyze.py does not do.

All of these were decided after seeing the v2 results, so treat them as
exploratory: no correction for multiple comparisons.

1. Does final diversity, or flat-ground skill, go with a better held-out score?
   Spearman correlation over all 60 runs, and within conditions (ranks taken
   inside each condition, so differences between conditions do not count).
2. Repertoire: for each run, the best of the top 5 robots picked separately
   for each held-out terrain, compared with the best single robot of the 5.
3. Which held-out terrains drive the differences (median per condition).
4. Held-out score as a fraction of flat score.
5. Seeds per condition needed to detect a given effect size (A12) with 80%
   power at alpha 0.05, using Noether's (1987) approximation.

Usage:  python extra_analysis.py [results_v2]
"""
import csv
import os
import sys

import numpy as np
from scipy import stats

ROOT = sys.argv[1] if len(sys.argv) > 1 else "results_v2"
ORDER = ["F", "V", "FI", "VIA", "VIN", "FIiso"]
HELD = ["ObstacleTraverser-v1", "ObstacleTraverser-v0", "BridgeWalker-v0", "DownStepper-v0"]


def load():
    runs = []
    for cond in ORDER:
        seed = 0
        while os.path.exists(os.path.join(ROOT, f"{cond}_seed{seed}", "unseen.csv")):
            d = os.path.join(ROOT, f"{cond}_seed{seed}")
            log = list(csv.DictReader(open(os.path.join(d, "log.csv"))))
            rows = list(csv.reader(open(os.path.join(d, "unseen.csv"))))
            envs = rows[0][2:]
            sc = np.array([[float(v) for v in r[2:]] for r in rows[1:]])
            H = sc[:, [envs.index(e) for e in HELD]]          # top robots x held-out terrains
            best_single = H.mean(axis=1).max()
            per_terrain_best = H.max(axis=0).mean()
            runs.append(dict(
                cond=cond, seed=seed,
                heldout=H.mean(),
                flat=sc[:, envs.index("Walker-v0")].mean(),
                div=float(log[-1]["diversity_ta"]),
                gain=per_terrain_best - best_single,
                terrain=H.mean(axis=0)))
            seed += 1
    return runs


def within_ranks(runs, key):
    """Rank each run inside its own condition, centred on zero."""
    out = np.zeros(len(runs))
    for cond in ORDER:
        idx = [i for i, r in enumerate(runs) if r["cond"] == cond]
        ranks = stats.rankdata([runs[i][key] for i in idx])
        out[idx] = ranks - (len(idx) + 1) / 2
    return out


def main():
    runs = load()
    print(f"{len(runs)} runs loaded from {ROOT}\n")

    print("1. Correlation with held-out score (Spearman)")
    for key, name in [("div", "final diversity (T&A)"), ("flat", "flat score")]:
        r, p = stats.spearmanr([x[key] for x in runs], [x["heldout"] for x in runs])
        rw, pw = stats.spearmanr(within_ranks(runs, key), within_ranks(runs, "heldout"))
        print(f"   {name:24s} all runs rho={r:+.2f} p={p:.3f} | within conditions rho={rw:+.2f} p={pw:.3f}")

    print("\n2. Repertoire gain (best robot per terrain minus best single robot), median per condition")
    for cond in ORDER:
        g = [x["gain"] for x in runs if x["cond"] == cond]
        print(f"   {cond:6s} {np.median(g):.2f}")
    kw = stats.kruskal(*[[x["gain"] for x in runs if x["cond"] == c] for c in ORDER])
    rw, pw = stats.spearmanr(within_ranks(runs, "div"), within_ranks(runs, "gain"))
    print(f"   Kruskal-Wallis across conditions p={kw.pvalue:.2f}; diversity vs gain within conditions rho={rw:+.2f} p={pw:.3f}")

    print("\n3. Median score per held-out terrain")
    print("   " + " " * 22 + "".join(f"{c:>7s}" for c in ORDER))
    for j, t in enumerate(HELD):
        print(f"   {t:22s}" + "".join(f"{np.median([x['terrain'][j] for x in runs if x['cond'] == c]):7.2f}" for c in ORDER))

    print("\n4. Held-out score as a fraction of flat score, median per condition")
    ratio = {c: [x["heldout"] / x["flat"] for x in runs if x["cond"] == c] for c in ORDER}
    print("   " + "  ".join(f"{c} {np.median(v):.2f}" for c, v in ratio.items()))
    allr = [x["heldout"] / x["flat"] for x in runs]
    print(f"   all runs median {np.median(allr):.2f}, best run {max(allr):.2f}")

    print("\n5. Seeds per condition for 80% power (two-sided alpha 0.05)")
    z = stats.norm.ppf(0.975) + stats.norm.ppf(0.8)
    for a in [0.64, 0.67, 0.71, 0.75]:
        print(f"   A12 = {a}: about {int(np.ceil(z ** 2 / (3 * (a - 0.5) ** 2) / 2))} seeds")
    n = 10
    print(f"   with {n} seeds per condition, the smallest reliably detectable A12 is about {0.5 + np.sqrt(z ** 2 / (6 * n)):.2f}")


if __name__ == "__main__":
    main()
