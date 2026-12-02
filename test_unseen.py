"""
Unseen-terrain test: take the top robots from each run and evaluate them on terrains
they never saw during evolution.

  python test_unseen.py results/fixed_seed0
  python test_unseen.py results/fixed_seed0 results/varied_seed0 --top 5
  python test_unseen.py --root results_v2            (every run folder inside results_v2)

Generates a unseen.csv inside each run folder and prints a summary table.

How the top robots are chosen: by each run's own training fitness. For VIN runs, where
islands evolved on different terrains, every robot of the final population is first
re-scored on both training terrains (Walker-v0 and UpStepper-v0) and ranked by the mean.
Those extra simulations are written to selection.json and are not part of the evolution budget.
"""
import glob
import argparse
import csv
import json
import os
from multiprocessing import Pool, cpu_count

import numpy as np

import evo


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("runs", nargs="*")
    ap.add_argument("--root", default=None, help="test every run folder inside this folder")
    ap.add_argument("--skip-existing", action="store_true", help="skip runs that already have unseen.csv")
    ap.add_argument("--top", type=int, default=5, help="how many of the best robots to test")
    ap.add_argument("--workers", type=int, default=max(1, cpu_count() - 1))
    args = ap.parse_args()
    runs = list(args.runs)
    if args.root:
        runs += sorted(os.path.dirname(p) for p in glob.glob(os.path.join(args.root, "*", "final_population.npz")))
    if not runs:
        ap.error("give run folders or --root")

    test_envs = ["Walker-v0"] + [e for e in evo.TRAIN_VARIED if e != "Walker-v0"] + evo.HELD_OUT
    summary = []
    with Pool(args.workers) as pool:
        for run in runs:
            if args.skip_existing and os.path.exists(os.path.join(run, "unseen.csv")):
                continue
            data = np.load(os.path.join(run, "final_population.npz"))
            with open(os.path.join(run, "config.json")) as f:
                cfg = json.load(f)
            sel_fit = np.array(data["fitness"], dtype=float)
            if cfg["mode"] == "VIN":
                # islands were scored on different terrains, so re-score everyone on both
                re_tasks = [(b, p, e) for b, p in zip(data["bodies"], data["phases"]) for e in evo.TRAIN_VARIED]
                re = np.array(pool.map(evo.evaluate_task, re_tasks)).reshape(len(data["bodies"]), len(evo.TRAIN_VARIED))
                sel_fit = re.mean(axis=1)
                with open(os.path.join(run, "selection.json"), "w") as f:
                    json.dump(dict(rule="mean of Walker-v0 and UpStepper-v0 over the whole final population",
                                   selection_evaluations=len(re_tasks)), f, indent=2)
            order = np.argsort(sel_fit)[::-1][: args.top]
            tasks = [(data["bodies"][i], data["phases"][i], e) for i in order for e in test_envs]
            scores = np.array(pool.map(evo.evaluate_task, tasks)).reshape(len(order), len(test_envs))

            with open(os.path.join(run, "unseen.csv"), "w", newline="") as f:
                w = csv.writer(f)
                w.writerow(["rank", "train_fitness"] + test_envs)
                for rank, (i, s) in enumerate(zip(order, scores)):
                    w.writerow([rank, round(float(sel_fit[i]), 4)] + [round(float(x), 4) for x in s])

            held = [test_envs.index(e) for e in evo.HELD_OUT]
            flat = scores[:, 0]
            held_mean = scores[:, held].mean(axis=1)
            summary.append(dict(run=run, mode=cfg["mode"], seed=cfg["seed"],
                                per_env=scores.mean(axis=0), flat=flat.mean(), held=held_mean.mean(),
                                retained=100 * np.mean(held_mean / np.maximum(flat, 1e-6))))

    # print a readable table: mean over the top robots of each run
    short = {e: e.replace("-v", " v") for e in test_envs}
    print(f"\nMean reward of the top {args.top} robots per run (reward ~ distance moved in "
          f"{evo.MAX_STEPS} steps). Held out = never seen during evolution.\n")
    header = f"{'run':28s}" + "".join(f"{short[e]:>22s}" for e in test_envs) + f"{'held-out mean':>16s}{'% of flat':>11s}"
    print(header)
    print("-" * len(header))
    for s in summary:
        line = f"{os.path.basename(s['run']):28s}" + "".join(f"{v:22.3f}" for v in s["per_env"])
        line += f"{s['held']:16.3f}{s['retained']:10.0f}%"
        print(line)
    modes = sorted({s["mode"] for s in summary})
    if any(sum(s["mode"] == m for s in summary) > 1 for m in modes):
        print("\nAverage over seeds:")
        for m in modes:
            ss = [s for s in summary if s["mode"] == m]
            held = [s["held"] for s in ss]
            print(f"  {m:7s} ({len(ss)} seeds): flat {np.mean([s['flat'] for s in ss]):.3f} | "
                  f"held-out mean {np.mean(held):.3f} (per seed: {', '.join(f'{h:.2f}' for h in held)}) | "
                  f"{np.mean([s['retained'] for s in ss]):.0f}% of flat")
    print("\nColumns:", ", ".join(f"{e} ({'train, fixed+varied' if e == 'Walker-v0' else 'train, varied only' if e in evo.TRAIN_VARIED else 'HELD OUT'})" for e in test_envs))


if __name__ == "__main__":
    main()
