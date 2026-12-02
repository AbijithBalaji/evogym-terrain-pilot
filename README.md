# Does terrain variation keep evolved soft robots diverse, and does it help on unseen terrain?
## A pilot study in EvoGym

This is a small pilot for my proposed master's research. It evolves the body and controller of 5×5 voxel soft robots together and asks two questions: does varying the terrain during evolution keep the population diverse, and do the evolved robots still work on terrain they never saw?

What I found so far:

- Training on varied terrain (flat ground and stairs) helped on unseen terrain in the expected direction, but the effect was small and not significant with 10 seeds.
- Splitting the population into islands that swap their best robot every 5 generations tended to lower diversity instead of raising it.
- Giving each island its own terrain kept much more diversity, but islands with no migration at all kept even more, so most of that diversity came from isolation.
- More diversity did not mean better robots on unseen terrain. Runs that ended more diverse did slightly worse.

## Motivation

My proposed research asks whether varying the terrain during evolution keeps a population of co-evolving soft robots diverse, and whether it produces robots that still work on terrain they never saw. The longer-term motivation is disaster response: inside a collapsed building the ground can't be known in advance, so a design that only works on the surface it evolved on can't be trusted.

Two problems motivate the proposal. The first is diversity collapse: when body and controller evolve together, the population quickly settles on a few body plans. The second is specialisation: robots evolved on one terrain, usually flat ground, do worse elsewhere. Tanaka & Aranha (2022) saw something like this in EvoGym: on ObstacleTraverser-v1, evolved agents jumped over most of the uneven ground, and the authors note they could exploit the terrain because it was the same in every run.

## Setup

| Part | Choice | Why |
|---|---|---|
| Simulator | EvoGym 2.0, 5×5 voxel robots | Same robot size as Tanaka & Aranha (2022) |
| Genome | 25 voxel types + one phase per cell, so body and control are in one direct-encoded genome, mutated together | Simplest possible joint encoding, close in spirit to the direct-encoding single-genome baseline in Tanaka & Aranha (2022). It is not their HyperNEAT-based SGR method |
| Controller | Open-loop sine wave per actuator, period 25 steps, target length 0.6–1.6 | Each robot costs one deterministic simulation (~1 s), and fitness depends mostly on the body. Auerbach & Bongard (2014) used oscillators for the same reason |
| Algorithm | Mutation only (each cell redrawn with 10% probability, phases + N(0, 0.3)), tournament selection (k = 3), population 24 | The 10% per-cell redraw follows Mertan & Cheney (2023) |
| Fitness | EvoGym reward over 500 steps (≈ forward distance of the centre of mass) | Same episode length on every terrain, so scores are comparable |
| Fair test | Equal budget of about 880 simulations per run, so conditions that evaluate on two terrains run half as many generations | |
| Diversity | Mean body distance over all pairs, using the distance from Tanaka & Aranha's speciation (Eq. 2: different filled type = 0.5, filled vs empty = 1). Also logged as the number of cells that differ (0–25) | |
| Unseen-terrain test | Top 5 robots of the final population on ObstacleTraverser-v1, ObstacleTraverser-v0, BridgeWalker-v0 and DownStepper-v0. No condition sees these during evolution | ObstacleTraverser-v1 is one of the tasks in Tanaka & Aranha (2022) |

## Experiments

I have run two rounds so far. The first was a quick comparison of flat and varied terrain with 3 seeds. Because 3 seeds can't show a real difference, the second round used 10 seeds, added island models, and fixed the comparisons before running anything.

### First round: flat vs varied terrain

Two conditions, 3 seeds each: robots evolved on flat ground only (Walker-v0), or on flat ground and stairs with their fitness averaged (Walker-v0 and UpStepper-v0).

![Diversity per generation](figures/diversity_by_generation.png)

The average difference between two bodies went from about 20 cells in the random starting population to about 8 within 10 to 15 generations (13.5 to about 5 with the Tanaka & Aranha distance). The flat and varied curves lay almost on top of each other.

My first diversity plot (figures/diversity.png) had the number of simulations on the x axis, and there the varied runs seemed to keep their diversity longer. That only happened because they get half as many generations for the same number of simulations. So the equal budget rule also gives the varied condition fewer rounds of selection. I'm not sure yet what the fairest way to set the budget is.

![Reward on each terrain](figures/unseen.png)

| Terrain | flat | varied |
|---|---|---|
| Walker-v0 (flat, used in both) | 6.01 | 3.86 |
| UpStepper-v0 (stairs, used in varied only) | -0.67 | 1.38 |
| ObstacleTraverser-v1 (unseen) | 0.85 | 0.94 |
| ObstacleTraverser-v0 (unseen) | -0.56 | 1.30 |
| BridgeWalker-v0 (unseen) | 1.12 | 1.52 |
| DownStepper-v0 (unseen) | 1.75 | 0.91 |
| Average of the 4 unseen terrains | 0.79 | 1.17 |

Robots evolved on flat ground kept only about 13% of their flat score on the unseen terrains. The varied robots looked more consistent, but with 3 seeds per condition no statistical test could show a difference (the smallest two-sided p value a Mann-Whitney test can give for 3 vs 3 is 0.10).

Best flat-terrain robot on flat ground:

![Flat-terrain robot on Walker-v0](figures/fixed_seed0_Walker-v0.gif)

The same robot on ObstacleTraverser-v1. A sine wave gait can't feel the ground, so once it drops into a gap it can't get out:

![Flat-terrain robot on ObstacleTraverser-v1](figures/fixed_seed0_ObstacleTraverser-v1.gif)

Best varied-terrain robot on ObstacleTraverser-v1:

![Varied-terrain robot on ObstacleTraverser-v1](figures/varied_seed0_ObstacleTraverser-v1.gif)

### Second round: islands and terrain niches

Six conditions, 10 seeds each, all with the same budget:

| Code | Population | Training terrain | Migration |
|---|---|---|---|
| F | one population of 24 | flat (Walker-v0) | none |
| V | one population of 24 | flat and stairs (Walker-v0, UpStepper-v0), fitness averaged | none |
| FI | 4 islands of 6 | flat | best robot to the next island every 5 generations |
| VIA | 4 islands of 6 | flat and stairs, averaged, on every island | every 5 generations |
| VIN | 4 islands of 6 | one terrain per island (two flat, two stairs) | every 5 generations; migrants are re-scored on the new island's terrain |
| FIiso | 4 islands of 6 | flat | none |

Each island keeps its own best robot (one elite per island) and runs its own tournament. Migration uses a ring: each island's best robot replaces the worst robot of the next island. For VIN, the top 5 robots for the unseen test are picked after re-scoring the final population on both training terrains, so they are not just the best walkers of the flat islands. FIiso was added afterwards as a control, to separate the effect of the terrains from the effect of isolation.

Before running, I wrote down five comparisons (C1 to C5) and how I would read each outcome. They are tested with Mann-Whitney U tests, Holm-corrected, with the Vargha-Delaney A12 effect size (0.5 = no difference, 0.71 or more = large). The first three seeds of F and V reproduce the first round exactly (6 of 6 runs identical).

Medians over 10 seeds:

| Measure | F | V | FI | VIA | VIN | FIiso |
|---|---|---|---|---|---|---|
| Held-out score (4 unseen terrains) | 0.65 | 1.12 | 1.49 | 1.46 | 1.17 | 1.29 |
| Flat score | 5.91 | 4.11 | 7.09 | 5.17 | 4.52 | 6.09 |
| Final diversity (T&A distance) | 4.94 | 5.27 | 4.03 | 5.86 | 9.17 | 11.38 |
| Within-island diversity | | | 3.22 | 4.57 | 3.67 | 3.10 |
| Generations | 40 | 20 | 44 | 22 | 43 | 44 |

![Diversity per generation](figures_v2/diversity_v2.png)

![Final diversity](figures_v2/final_diversity_v2.png)

![Score on held-out terrain](figures_v2/heldout_v2.png)

![Score on flat ground](figures_v2/flat_v2.png)

The pre-registered comparisons:

| | Claim | Median A vs B | A12 | p (Holm) | Result |
|---|---|---|---|---|---|
| C1 | Varied terrain generalises better (V vs F, held-out) | 1.12 vs 0.65 | 0.57 | 1.00 | Same direction, small, not significant |
| C2 | Averaging terrains does not raise diversity (V vs F) | 5.27 vs 4.94 | 0.62 | 1.00 | Consistent: no clear difference |
| C3 | Islands raise diversity (FI vs F) | 4.03 vs 4.94 | 0.19 | 0.085 | Opposite direction: a large effect, but not significant after correction |
| C4 | Terrain niches raise diversity beyond islands (VIN vs FI) | 9.17 vs 4.03 | 0.97 | 0.002 | Supported |
| C5 | Terrain niches generalise at least as well (VIN vs V, held-out) | 1.17 vs 1.12 | 0.58 | 1.00 | Consistent |

The no-migration control explains most of VIN's diversity. FIiso, islands on flat ground that never exchange robots, ended even more diverse than VIN (11.38 vs 9.17, A12 = 0.11 for VIN vs FIiso, p = 0.004). My reading (not measured directly yet) is that in VIN a migrant from a flat island does badly on a stairs island and is soon replaced, so the islands behave as if they were almost isolated. Cutting migration also had a cost: FIiso walked less well on flat ground than FI (6.09 vs 7.09, p = 0.045). On held-out terrain VIN and FIiso were the same (A12 = 0.53).

In this setup, migration is a trade-off: frequent migration spreads the best design and makes better walkers but fewer kinds of body; no migration keeps many kinds of body that are each a bit worse.

#### Extra checks

These were decided after seeing the results, so they are exploratory. They come from `extra_analysis.py`.

- Final diversity and held-out score were unrelated across all 60 runs (Spearman rho = -0.15, p = 0.27). Inside each condition the relation was negative (rho = -0.36, p = 0.005): runs that ended more diverse had slightly worse top robots. With only 880 simulations, a more diverse population is mostly a less optimised one.
- Walking well on flat ground helped a little (rho = 0.23 within conditions, p = 0.07). FI, the best flat walker, also had the best held-out median.
- One or two terrains drive the differences. F's low held-out score comes mostly from ObstacleTraverser-v0 (median -0.54, against 0.92 to 1.44 for every other condition). On DownStepper-v0, FI (2.15) and VIA (2.71) are far ahead of the rest (0.52 to 0.88).
- Picking a different robot for each terrain from the top 5 gained only 0.09 to 0.26 over the best single robot, with no difference between conditions (Kruskal-Wallis p = 0.42). This is a weak test, because the top 5 are usually near-copies of each other.
- Held-out score was a median 23% of flat score (best run 56%).
- With 10 seeds per condition, only very large effects (A12 of about 0.86 or more) can be detected reliably. A12 = 0.71, the usual threshold for a large effect, would need about 30 seeds per condition, and a medium effect (0.64) about 67.

## Next steps

- Reproduce the SGR method from Tanaka & Aranha (2022), whose controller can take terrain observations as input, and give every robot the same sensor inputs on every terrain.
- Treat the migration rate as a variable, and add terrain that switches over time.
- Test whether a deliberately diverse set of designs (for example one per island) covers new terrain better than the single best robot.
- A terrain generator with many more test terrains, and at least 30 seeds per condition.

## Limitations

- Small runs: 24 robots, about 880 simulations, 4 islands of 6. Real runs in the literature use tens of thousands of evaluations.
- The controller is open loop. A controller with sensors could behave very differently on rough terrain.
- Each cell keeps its phase when the body mutates, so body and controller are less tightly linked than with a neural network. The collapse seen here comes from selection, not from the body-controller coupling problem described in my research plan.
- Only two training terrains and four test terrains, all built into EvoGym. DownStepper is related to UpStepper, so it is not completely unseen for the conditions that trained on stairs.
- Diversity is measured on bodies only, not on behaviour.
- Some test runs print "SIMULATION UNSTABLE". Scores of the best robots should be checked by eye before being trusted.

## Running it

EvoGym 2.0 only has builds for Python 3.7 to 3.10, so use a 3.10 venv:

```
py -3.10 -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

First round:

```
run_all.bat
```

Second round (a few hours on a 16-thread laptop; finished runs are skipped if you restart):

```
run_all_v2.bat
run_control.bat
python extra_analysis.py results_v2
```

`run_all_v2.bat` runs F, V, FI, VIA and VIN for 10 seeds, the unseen-terrain test and the analysis. `run_control.bat` adds FIiso. The summary is written to `results_v2/summary.md` and the plots to `figures_v2/`.

Single steps:

```
python run_ga.py --mode fixed --seed 0
python run_islands.py --mode VIN --seed 0
python test_unseen.py --root results_v2 --skip-existing
python analyze.py results_v2
python make_gif.py results\fixed_seed0 --env ObstacleTraverser-v1
```

| File | What it does |
|---|---|
| `evo.py` | genome, controller, evaluation, mutation, diversity |
| `run_ga.py` | single-population GA (F and V; "fixed" and "varied" in the first round) |
| `run_islands.py` | island model (FI, VIA, VIN, FIiso) |
| `test_unseen.py` | tests the top robots of each run on all terrains |
| `analyze.py` | second-round statistics, `summary.md` and plots |
| `extra_analysis.py` | the extra checks above |
| `plot.py`, `make_gif.py` | first-round plots and robot GIFs |

Results for every run (logs, final populations, unseen-terrain scores) are in `results/` (first round) and `results_v2/` (second round).

## References

- Tanaka, F., & Aranha, C. (2022). Co-evolving morphology and control of soft robots using a single genome. In 2022 IEEE Symposium Series on Computational Intelligence (SSCI) (pp. 1235–1242). IEEE.
- Mertan, A., & Cheney, N. (2023). Modular controllers facilitate the co-optimization of morphology and control in soft robots. In Proceedings of GECCO 2023 (pp. 174–183).
- Mertan, A., & Cheney, N. (2024). Investigating premature convergence in co-optimization of morphology and control in evolved virtual soft robots. In EuroGP 2024 (pp. 38–55). Springer.
- Stensby, E. H., Ellefsen, K. O., & Glette, K. (2021). Co-optimising robot morphology and controller in a simulated open-ended environment. In EvoApplications 2021 (pp. 34–49). Springer.
- Auerbach, J. E., & Bongard, J. C. (2014). Environmental influence on the evolution of morphological complexity in machines. PLoS Computational Biology, 10(1), e1003399.
- Bhatia, J., Jackson, H., Tian, Y., Xu, J., & Matusik, W. (2021). Evolution Gym: A large-scale benchmark for evolving soft robots. Advances in Neural Information Processing Systems, 34, 2201–2214.

### Acknowledgement

I used an AI assistant to support parts of the coding and debugging process.
