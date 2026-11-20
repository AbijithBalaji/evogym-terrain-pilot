"""
Plots for the README.

  python plot.py results/fixed_seed0 results/varied_seed0
  python plot.py results/*            (any number of runs / seeds)

Saves to figures/:
  fitness.png    best fitness vs simulator evaluations
  diversity.png  body diversity vs simulator evaluations
  unseen.png     reward on each terrain for the top robots (needs test_unseen.py first)

The x-axis is evaluations, not generations, so fixed and varied runs are compared at
the same computational cost.
"""
import argparse
import csv
import glob
import json
import os
from collections import defaultdict

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

COLORS = {"fixed": "#2a78d6", "varied": "#eb6834"}   # validated colour-blind-safe pair
LABELS = {"fixed": "Fixed terrain (flat only)", "varied": "Varied terrain (flat + stairs)"}
INK, MUTED, GRID, AXIS = "#0b0b0b", "#898781", "#e1e0d9", "#c3c2b7"

plt.rcParams.update({
    "font.size": 11, "axes.edgecolor": AXIS, "axes.labelcolor": INK, "xtick.color": MUTED,
    "ytick.color": MUTED, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8, "figure.facecolor": "#fcfcfb",
    "axes.facecolor": "#fcfcfb", "legend.frameon": False, "axes.titlelocation": "left",
    "axes.titlesize": 13, "axes.titleweight": "bold",
})


def load_runs(paths):
    runs = defaultdict(list)
    for p in paths:
        if not os.path.exists(os.path.join(p, "log.csv")):
            continue
        with open(os.path.join(p, "config.json")) as f:
            cfg = json.load(f)
        with open(os.path.join(p, "log.csv")) as f:
            rows = list(csv.DictReader(f))
        runs[cfg["mode"]].append(dict(path=p, seed=cfg["seed"], rows=rows))
    return runs


def line_plot(runs, key, title, ylabel, fname, out, xkey="evaluations", note=None):
    fig, ax = plt.subplots(figsize=(7, 4.2))
    for mode, rs in runs.items():
        xs = [np.array([float(r[xkey]) for r in run["rows"]]) for run in rs]
        ys = [np.array([float(r[key]) for r in run["rows"]]) for run in rs]
        for x, y in zip(xs, ys):
            ax.plot(x, y, color=COLORS[mode], lw=1, alpha=0.35 if len(rs) > 1 else 1)
        if len(rs) > 1:  # mean across seeds
            n = min(len(y) for y in ys)
            ax.plot(xs[0][:n], np.mean([y[:n] for y in ys], axis=0), color=COLORS[mode], lw=2.2)
        x_end, y_end = xs[0][-1], np.mean([y[-1] for y in ys])
        ax.plot(x_end, y_end, "o", ms=6, color=COLORS[mode], mec="#fcfcfb", mew=2)
        ax.annotate(f"{y_end:.2f}", (x_end, y_end), xytext=(6, 0), textcoords="offset points",
                    va="center", color=INK, fontsize=10)
    handles = [plt.Line2D([], [], color=COLORS[m], lw=2,
                          label=f"{LABELS[m]} ({len(runs[m])} seed{'s' if len(runs[m]) > 1 else ''})")
               for m in runs]
    ax.legend(handles=handles, loc="best")
    ax.set_title(title, pad=24 if note else 6)
    if note:
        ax.text(0, 1.02, note, transform=ax.transAxes, fontsize=9.5, color=MUTED, va="bottom")
    ax.set_xlabel("Simulator evaluations used (equal budget)" if xkey == "evaluations" else "Generation")
    ax.set_ylabel(ylabel)
    fig.tight_layout()
    fig.savefig(os.path.join(out, fname), dpi=150)
    plt.close(fig)
    print("saved", os.path.join(out, fname))


def unseen_plot(runs, out):
    per_mode, envs = {}, None
    for mode, rs in runs.items():
        seed_means = []
        for run in rs:
            f = os.path.join(run["path"], "unseen.csv")
            if not os.path.exists(f):
                continue
            with open(f) as fh:
                rows = list(csv.reader(fh))
            envs = rows[0][2:]
            seed_means.append(np.array([[float(v) for v in r[2:]] for r in rows[1:]]).mean(axis=0))
        if seed_means:
            per_mode[mode] = np.array(seed_means)
    if not per_mode:
        print("no unseen.csv found - run test_unseen.py first to get unseen.png")
        return
    import evo
    fig, ax = plt.subplots(figsize=(8.5, 4.4))
    x = np.arange(len(envs))
    w = 0.38
    for k, (mode, m) in enumerate(per_mode.items()):
        pos = x + (k - (len(per_mode) - 1) / 2) * (w + 0.02)
        ax.bar(pos, m.mean(axis=0), width=w, color=COLORS[mode], label=LABELS[mode], zorder=2)
        if len(m) > 1:
            for row in m:
                ax.plot(pos, row, "o", ms=4, color=INK, alpha=0.5, zorder=3)
    names = []
    for e in envs:
        tag = "train" if e == "Walker-v0" else ("train: varied only" if e in evo.TRAIN_VARIED else "UNSEEN")
        label = e.replace("ObstacleTraverser", "Obstacle-\nTraverser")
        names.append(label + "\n(" + tag + ")")
    ax.set_xticks(x, names, fontsize=9)
    ax.axhline(0, color=AXIS, lw=1)
    ax.set_ylabel("Reward (~ distance in 500 steps)")
    ax.set_title("How the top 5 robots do on each terrain")
    ax.legend(loc="upper right")
    ax.grid(axis="x", visible=False)
    fig.tight_layout()
    fig.savefig(os.path.join(out, "unseen.png"), dpi=150)
    plt.close(fig)
    print("saved", os.path.join(out, "unseen.png"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("runs", nargs="*")
    ap.add_argument("--out", default="figures")
    args = ap.parse_args()
    paths = [p for pattern in (args.runs or ["results/*"]) for p in glob.glob(pattern)]
    os.makedirs(args.out, exist_ok=True)
    runs = load_runs(paths)
    line_plot(runs, "best", "Best fitness during evolution", "Best fitness (training reward)",
              "fitness.png", args.out,
              note="Varied score = mean of flat + stairs, so it is not on the same scale as fixed")
    line_plot(runs, "diversity", "Body diversity during evolution",
              "Mean cells that differ between two bodies (0-25)", "diversity.png", args.out)
    line_plot(runs, "diversity", "Body diversity per generation",
              "Mean cells that differ between two bodies (0-25)", "diversity_by_generation.png", args.out,
              xkey="generation", note="Varied runs have half as many generations, so here they stop at 20")
    unseen_plot(runs, args.out)


if __name__ == "__main__":
    main()
