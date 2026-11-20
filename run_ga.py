"""
Evolve 5x5 soft robots with a mutation-only genetic algorithm.

  fixed  : fitness = reward on Walker-v0 (flat ground)
  varied : fitness = mean reward over Walker-v0 and UpStepper-v0 (stairs)

Fair test: both modes get (almost exactly) the same number of simulator evaluations.
In varied mode each robot costs two evaluations, so it runs half as many generations.
The held-out terrains (ObstacleTraverser-v1 etc.) are never used during evolution.
"""
import argparse
import csv
import json
import os
import time
from multiprocessing import Pool, cpu_count

import numpy as np

import evo


def tournament(fitness, rng, k=3):
    contenders = rng.choice(len(fitness), size=k, replace=False)
    return int(max(contenders, key=lambda i: fitness[i]))


def evaluate_all(genomes, envs, pool):
    """Fitness of each genome = mean reward over the given environments."""
    tasks = [(b, p, e) for (b, p) in genomes for e in envs]
    rewards = pool.map(evo.evaluate_task, tasks) if pool else [evo.evaluate_task(t) for t in tasks]
    rewards = np.array(rewards).reshape(len(genomes), len(envs))
    return rewards.mean(axis=1).tolist(), len(tasks)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["fixed", "varied"], default="fixed")
    ap.add_argument("--pop", type=int, default=24)
    ap.add_argument("--gens", type=int, default=40,
                    help="generations for FIXED mode; varied mode gets gens // 2 to match the budget")
    ap.add_argument("--elite", type=int, default=2)
    ap.add_argument("--tournament", type=int, default=3)
    ap.add_argument("--p-cell", type=float, default=0.1)
    ap.add_argument("--sigma", type=float, default=0.3)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--workers", type=int, default=max(1, cpu_count() - 1))
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    envs = evo.TRAIN_FIXED if args.mode == "fixed" else evo.TRAIN_VARIED
    gens = args.gens if args.mode == "fixed" else max(2, args.gens // len(envs))
    out = args.out or os.path.join("results", f"{args.mode}_seed{args.seed}")
    os.makedirs(out, exist_ok=True)
    rng = np.random.default_rng(args.seed)

    config = dict(vars(args), train_envs=envs, generations_run=gens,
                  period=evo.PERIOD, amp=evo.AMP, center=evo.CENTER, max_steps=evo.MAX_STEPS)
    with open(os.path.join(out, "config.json"), "w") as f:
        json.dump(config, f, indent=2)

    print(f"[{args.mode}] train on {envs} | pop {args.pop} | {gens} generations | "
          f"seed {args.seed} | {args.workers} workers | output -> {out}")

    pool = Pool(args.workers) if args.workers > 1 else None
    t0 = time.time()
    evals_used = 0
    rows = []
    best_history = []
    try:
        pop = [evo.random_genome(rng) for _ in range(args.pop)]
        fit, n = evaluate_all(pop, envs, pool)
        evals_used += n

        for g in range(gens):
            bodies = [b for b, _ in pop]
            order = np.argsort(fit)[::-1]
            best_i = int(order[0])
            row = dict(generation=g, evaluations=evals_used,
                       best=round(float(fit[best_i]), 4),
                       mean=round(float(np.mean(fit)), 4),
                       median=round(float(np.median(fit)), 4),
                       diversity=round(evo.body_diversity(bodies), 3),
                       diversity_ta=round(evo.body_diversity_ta(bodies), 3),
                       unique_bodies=evo.unique_bodies(bodies),
                       minutes=round((time.time() - t0) / 60, 2))
            rows.append(row)
            best_history.append(pop[best_i][0].tolist())
            print(f"gen {g:3d} | evals {evals_used:5d} | best {row['best']:7.3f} | "
                  f"mean {row['mean']:7.3f} | diversity {row['diversity']:5.2f} (T&A {row['diversity_ta']:5.2f}) | "
                  f"unique {row['unique_bodies']:3d} | {row['minutes']:.1f} min", flush=True)

            if g == gens - 1:
                break

            # next generation: keep the elites unchanged, fill the rest with mutated
            # tournament winners (mutation only, no crossover)
            elites = [pop[i] for i in order[: args.elite]]
            elite_fit = [fit[i] for i in order[: args.elite]]
            children = []
            while len(children) < args.pop - args.elite:
                parent = pop[tournament(fit, rng, args.tournament)]
                children.append(evo.mutate(parent[0], parent[1], rng, args.p_cell, args.sigma))
            child_fit, n = evaluate_all(children, envs, pool)
            evals_used += n
            pop = elites + children
            fit = elite_fit + child_fit
    finally:
        if pool:
            pool.close()
            pool.join()

    # save everything needed for the unseen-terrain test, plots and GIFs
    with open(os.path.join(out, "log.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    np.savez(os.path.join(out, "final_population.npz"),
             bodies=np.array([b for b, _ in pop]),
             phases=np.array([p for _, p in pop]),
             fitness=np.array(fit))
    with open(os.path.join(out, "best_body_per_generation.json"), "w") as f:
        json.dump(best_history, f)
    best_i = int(np.argmax(fit))
    print(f"\nDone in {(time.time() - t0) / 60:.1f} min, {evals_used} evaluations. "
          f"Best fitness {fit[best_i]:.3f}. Best body:\n{pop[best_i][0]}")


if __name__ == "__main__":  # required on Windows for multiprocessing
    main()
