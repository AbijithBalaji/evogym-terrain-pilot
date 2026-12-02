"""
Island-model runs for pilot v2 (see Pilot_v2_Design.md).

  FI  : 4 islands x 6 robots, every island evolves on Walker-v0 (flat)
  VIA : 4 islands x 6 robots, fitness = mean of Walker-v0 and UpStepper-v0 on every island
  VIN : 4 islands x 6 robots, islands 0 and 2 on Walker-v0, islands 1 and 3 on UpStepper-v0
        (each island is a terrain "niche")
  FIiso: control added after seeing the v2 results. Same as FI but with NO migration
        (fully isolated islands). Separates "terrain niches" from "islands cut off from each other".

Each island keeps its best robot, fills the rest with mutated tournament winners
(mutation only, same operators as run_ga.py). Every --migration-interval generations
the best robot of each island is copied to the next island in a ring and replaces
that island's worst robot. In VIN a migrant is re-evaluated on its new island's terrain,
and that simulation counts toward the budget.

Fair budget: the run stops after the first generation in which the number of
simulations reaches --budget (882 = the fixed runs of v1).

Examples (Windows, inside the activated venv):
  python run_islands.py --mode VIN --seed 0
  python run_islands.py --mode FI --pop 8 --budget 60      (quick debug run)
"""
import argparse
import csv
import json
import os
import time
from multiprocessing import Pool, cpu_count

import numpy as np

import evo


def island_envs(mode, i):
    if mode in ("FI", "FIiso"):
        return list(evo.TRAIN_FIXED)
    if mode == "VIA":
        return list(evo.TRAIN_VARIED)
    if mode == "VIN":
        return [evo.TRAIN_VARIED[i % len(evo.TRAIN_VARIED)]]
    raise ValueError(mode)


def evaluate_batch(items, pool):
    """items: list of (body, phase, envs). Returns mean reward over envs for each item."""
    tasks, owner = [], []
    for k, (b, p, envs) in enumerate(items):
        for e in envs:
            tasks.append((b, p, e))
            owner.append(k)
    rewards = pool.map(evo.evaluate_task, tasks) if pool else [evo.evaluate_task(t) for t in tasks]
    sums = np.zeros(len(items))
    counts = np.zeros(len(items))
    for k, r in zip(owner, rewards):
        sums[k] += r
        counts[k] += 1
    return (sums / counts).tolist(), len(tasks)


def tournament(fitness, rng, k):
    k = min(k, len(fitness))
    contenders = rng.choice(len(fitness), size=k, replace=False)
    return int(max(contenders, key=lambda i: fitness[i]))


def within_island_diversity(islands, fn):
    return float(np.mean([fn([b for b, _ in isl]) for isl in islands]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["FI", "VIA", "VIN", "FIiso"], required=True)
    ap.add_argument("--islands", type=int, default=4)
    ap.add_argument("--pop", type=int, default=24, help="total robots over all islands")
    ap.add_argument("--elite", type=int, default=1, help="elites kept per island")
    ap.add_argument("--tournament", type=int, default=3)
    ap.add_argument("--migration-interval", type=int, default=5)
    ap.add_argument("--budget", type=int, default=882)
    ap.add_argument("--p-cell", type=float, default=0.1)
    ap.add_argument("--sigma", type=float, default=0.3)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--workers", type=int, default=max(1, cpu_count() - 1))
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    n_isl = args.islands
    size = args.pop // n_isl
    assert size * n_isl == args.pop and size > args.elite
    envs = [island_envs(args.mode, i) for i in range(n_isl)]
    out = args.out or os.path.join("results_v2", f"{args.mode}_seed{args.seed}")
    os.makedirs(out, exist_ok=True)
    rng = np.random.default_rng(args.seed)

    config = dict(vars(args), island_size=size, island_envs=envs,
                  train_envs=sorted({e for es in envs for e in es}),
                  period=evo.PERIOD, amp=evo.AMP, center=evo.CENTER, max_steps=evo.MAX_STEPS)
    print(f"[{args.mode}] {n_isl} islands x {size} | envs {envs} | budget {args.budget} | "
          f"seed {args.seed} | {args.workers} workers | output -> {out}")

    pool = Pool(args.workers) if args.workers > 1 else None
    t0 = time.time()
    evals = 0
    migrant_evals = 0
    rows, best_history = [], []
    try:
        islands = [[evo.random_genome(rng) for _ in range(size)] for _ in range(n_isl)]
        flat = [(b, p, envs[i]) for i, isl in enumerate(islands) for (b, p) in isl]
        f_all, n = evaluate_batch(flat, pool)
        evals += n
        fits = [f_all[i * size:(i + 1) * size] for i in range(n_isl)]

        g = 0
        while True:
            all_bodies = [b for isl in islands for b, _ in isl]
            all_fit = [f for fl in fits for f in fl]
            best_i = int(np.argmax(all_fit))
            row = dict(generation=g, evaluations=evals,
                       best=round(float(np.max(all_fit)), 4),
                       mean=round(float(np.mean(all_fit)), 4),
                       median=round(float(np.median(all_fit)), 4),
                       diversity=round(evo.body_diversity(all_bodies), 3),
                       diversity_ta=round(evo.body_diversity_ta(all_bodies), 3),
                       within_island_diversity_ta=round(within_island_diversity(islands, evo.body_diversity_ta), 3),
                       unique_bodies=evo.unique_bodies(all_bodies),
                       minutes=round((time.time() - t0) / 60, 2))
            for i in range(n_isl):
                row[f"best_island{i}"] = round(float(np.max(fits[i])), 4)
            rows.append(row)
            best_history.append(all_bodies[best_i].tolist())
            print(f"gen {g:3d} | evals {evals:5d} | best {row['best']:7.3f} | mean {row['mean']:7.3f} | "
                  f"diversity {row['diversity']:5.2f} (T&A {row['diversity_ta']:5.2f}, within {row['within_island_diversity_ta']:5.2f}) | "
                  f"{row['minutes']:.1f} min", flush=True)
            if evals >= args.budget:
                break

            # reproduce inside every island (mutation only, elitism per island)
            new_islands, children_items, child_slots = [], [], []
            for i, (isl, fl) in enumerate(zip(islands, fits)):
                order = np.argsort(fl)[::-1]
                elites = [isl[j] for j in order[:args.elite]]
                elite_fit = [fl[j] for j in order[:args.elite]]
                kids = []
                while len(kids) < size - args.elite:
                    parent = isl[tournament(fl, rng, args.tournament)]
                    kids.append(evo.mutate(parent[0], parent[1], rng, args.p_cell, args.sigma))
                new_islands.append((elites + kids, elite_fit))
                for k in kids:
                    children_items.append((k[0], k[1], envs[i]))
                    child_slots.append(i)
            kid_fit, n = evaluate_batch(children_items, pool)
            evals += n
            islands, fits = [], []
            pos = 0
            for i, (members, elite_fit) in enumerate(new_islands):
                nk = size - args.elite
                islands.append(members)
                fits.append(elite_fit + kid_fit[pos:pos + nk])
                pos += nk

            # ring migration: best of island i replaces the worst of island i+1
            g += 1
            if n_isl > 1 and args.mode != "FIiso" and g % args.migration_interval == 0:
                migrants = [(islands[i][int(np.argmax(fits[i]))], float(np.max(fits[i]))) for i in range(n_isl)]
                re_items, re_dest = [], []
                for i, (genome, f) in enumerate(migrants):
                    dest = (i + 1) % n_isl
                    worst = int(np.argmin(fits[dest]))
                    islands[dest][worst] = (genome[0].copy(), genome[1].copy())
                    if envs[dest] == envs[i]:
                        fits[dest][worst] = f
                    else:
                        re_items.append((genome[0], genome[1], envs[dest]))
                        re_dest.append((dest, worst))
                if re_items:
                    re_fit, n = evaluate_batch(re_items, pool)
                    evals += n
                    migrant_evals += n
                    for (dest, worst), f in zip(re_dest, re_fit):
                        fits[dest][worst] = f
    finally:
        if pool:
            pool.close()
            pool.join()

    config.update(evaluations_used=evals, migrant_evaluations=migrant_evals, generations_run=len(rows))
    with open(os.path.join(out, "config.json"), "w") as f:
        json.dump(config, f, indent=2)
    with open(os.path.join(out, "log.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    bodies = [b for isl in islands for b, _ in isl]
    phases = [p for isl in islands for _, p in isl]
    np.savez(os.path.join(out, "final_population.npz"),
             bodies=np.array(bodies), phases=np.array(phases),
             fitness=np.array([f for fl in fits for f in fl]),
             island=np.repeat(np.arange(n_isl), size))
    with open(os.path.join(out, "best_body_per_generation.json"), "w") as f:
        json.dump(best_history, f)
    print(f"\nDone in {(time.time() - t0) / 60:.1f} min, {evals} evaluations "
          f"({migrant_evals} for migrants), {len(rows)} generations.")


if __name__ == "__main__":  # required on Windows for multiprocessing
    main()
