# Does terrain variation keep evolved soft robots diverse?
## A small pilot test run 


## Motivation

My proposed master's research asks whether varying the terrain during evolution keeps a population of co-evolving soft robots diverse, and whether it produces robots that still work on terrain they never saw. 

As a small pilot testing, I tried reproducing the two problems that motivate the proposal in a small setup I built myself. 

The first is diversity collapse: the population converges on a few body plans. The second is specialisation: robots evolved on flat ground do worse on unseen terrain. Tanaka & Aranha (2022) observed something similar in EvoGym. Because the ObstacleTraverser terrain was the same in every run and generation, evolved agents learned to exploit it by jumping to the same landing spots each time.

## What I built

| Part | Choice | Why |
|---|---|---|
| Simulator | EvoGym 2.0, 5×5 voxel robots | Same robot size as Tanaka & Aranha (2022) |
| Genome | 25 voxel types + one phase per cell, so body and control are in one direct-encoded genome, mutated together | Simplest possible joint encoding, closest in spirit to the direct-encoding single-genome baseline in Tanaka & Aranha (2022). It is **not** their HyperNEAT-based SGR method |
| Controller | Open-loop sine wave per actuator, period 25 steps, target length 0.6–1.6 | Each robot costs one deterministic simulation (~1 s), and fitness depends mostly on the body. Auerbach & Bongard (2014) used oscillators with amplitude, period and phase for the same reason |
| Algorithm | Mutation only (each cell redrawn with 10% probability, phases + N(0, 0.3)), tournament selection (k = 3), 2 elites, population 24 | Mutation-only with 10% per-cell redraws follows Mertan & Cheney (2023). They mutate body or controller with 50% probability and select on age and fitness; I mutate both and use a plain tournament |
| Fitness | EvoGym reward over 500 steps (≈ forward distance of the centre of mass) | Same episode length on every terrain, so scores are comparable |
| Conditions | **Fixed:** Walker-v0 (flat). **Varied:** mean of Walker-v0 and UpStepper-v0 (stairs) | |
| Fair test | Equal evaluation budget: ~880 simulations per run, so varied runs half as many generations | As in my research plan |
| Diversity | Mean number of cells that differ between two bodies, over all pairs (0–25). Also logged with the body distance that Tanaka & Aranha's speciation uses (Eq. 2: different filled type = 0.5, filled vs empty = 1) | |
| Unseen-terrain test | Top 5 robots of the final population on ObstacleTraverser-v1, ObstacleTraverser-v0, BridgeWalker-v0, DownStepper-v0. Neither condition sees these during evolution | ObstacleTraverser-v1 is one of the tasks in Tanaka & Aranha (2022) |


## Observations


### Diversity collapse:

![Diversity per generation](figures/diversity_by_generation.png)

The average difference between two bodies went from about 20 cells in the random starting population to about 8 within 10 to 15 generations. With the Tanaka & Aranha distance it went from about 13.5 to about 5. By the end almost all 24 bodies are still slightly different from each other, but they are small variations of the same design.

The two curves lie almost on top of each other. At generation 19, the last generation of the varied runs, the average was 8.6 for fixed and 8.7 for varied. Averaging fitness over two terrains did not slow down the collapse.

My first diversity plot (figures/diversity.png) had the number of simulations on the x axis, and there the varied runs seemed to keep their diversity longer. That only happened because they get half as many generations for the same number of simulations. So the equal budget rule also gives the varied condition fewer rounds of selection. I'm not sure yet what the fairest way to set the budget is.

### Robots from flat ground don't transfer well
![Reward on each terrain](figures/unseen.png)

Average reward of the top 5 robots, averaged over the 3 seeds:

| Terrain | fixed | varied |
|---|---|---|
| Walker-v0 (flat, used in both) | 6.01 | 3.86 |
| UpStepper-v0 (stairs, used in varied only) | -0.67 | 1.38 |
| ObstacleTraverser-v1 (unseen) | 0.85 | 0.94 |
| ObstacleTraverser-v0 (unseen) | -0.56 | 1.30 |
| BridgeWalker-v0 (unseen) | 1.12 | 1.52 |
| DownStepper-v0 (unseen) | 1.75 | 0.91 |
| Average of the 4 unseen terrains | 0.79 | 1.17 |

The robots evolved on flat ground kept only about 13% of their flat ground score on the unseen terrains (4%, 25% and 9% in the three seeds). ObstacleTraverser-v1 was hard for everything, and both conditions scored under 1 there. In the GIFs below both robots end up stuck in one of the first gaps. A sine wave gait can't feel the ground, so once the robot drops into a gap it has no way of getting out.

### Fixed vs varied: 
The varied robots gave up about a third of their speed on flat ground. In return they were more consistent on the unseen terrains. A negative score (the robot ended up behind where it started) happened in 4 of the 12 terrain and seed combinations for fixed, and in 1 of 12 for varied. The unseen average was 1.17 for varied and 0.79 for fixed.

I don't think this counts as a result yet. Varied was better in 2 of the 3 seeds, but the best fixed seed (1.64) beat every varied seed (0.79 to 1.45). With 3 seeds per condition no statistical test can show a difference anyway. The smallest two-sided p value a Mann-Whitney test can give for 3 vs. 3 is 0.10.

The pattern is close to what Stensby et al. (2021) found with legged robots. Their round-robin curriculum (RRI) scored lower than a static flat environment on easy terrain, lost less fitness on hard unseen terrain, and did not clearly increase morphological diversity. The method that did increase diversity was POET, which keeps a growing set of separate environment and robot pairs. If the same holds for soft robots, varying the terrain alone may not be enough, and it would need to be combined with some population structure like the island model. That is the 2x2 comparison in my research plan.

### The robots

Best fixed robot on flat ground:

![Fixed robot on Walker-v0](figures/fixed_seed0_Walker-v0.gif)

The same robot on ObstacleTraverser-v1:

![Fixed robot on ObstacleTraverser-v1](figures/fixed_seed0_ObstacleTraverser-v1.gif)

Best varied robot on ObstacleTraverser-v1:

![Varied robot on ObstacleTraverser-v1](figures/varied_seed0_ObstacleTraverser-v1.gif)


## Limitations

- Only 3 seeds, 24 robots and about 880 simulations per run. The differences between the conditions could just be noise.
- The controller is open loop. A controller with sensors, like the neural network in SGR, could behave very differently on rough terrain.
- Each cell keeps its phase when the body mutates, so body and controller are less tightly linked than with a neural network controller. The collapse seen here comes from selection, not from the body-controller coupling problem described in my research plan. With a neural controller it could be worse.
- Only two training terrains, both built into EvoGym. DownStepper is closely related to UpStepper, so it is not completely unseen for the varied robots.
- I only measure body diversity, not behaviour. The top 5 robots of a converged population can be near copies of each other.

## Next steps

1. Reproduce the lab's single genome method (SGR, [github.com/fhtanaka/SGR](https://github.com/fhtanaka/SGR)) and run this comparison again with it.
2. More seeds and proper statistics.
3. A terrain generator (gaps, slopes, rubble), and sampling a few terrains per evaluation instead of averaging over one fixed pair.
4. Combine terrain variation with the island model.

## Running it

EvoGym 2.0 only has builds for Python 3.7 to 3.10, so use a 3.10 venv:

```
py -3.10 -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
run_all.bat
```

`run_all.bat` runs 3 seeds of both conditions, the unseen terrain test, the plots and the GIFs. To run single steps:

```
python run_ga.py --mode fixed --seed 0
python run_ga.py --mode varied --seed 0
python test_unseen.py results\fixed_seed0 results\varied_seed0
python plot.py
python make_gif.py results\fixed_seed0 --env ObstacleTraverser-v1
```

| File | What it does |
|---|---|
| `evo.py` | genome, controller, evaluation, mutation, diversity |
| `run_ga.py` | the genetic algorithm (fixed or varied) |
| `test_unseen.py` | tests the top robots of each run on all terrains |
| `plot.py` | makes the plots in `figures/` |
| `make_gif.py` | records or shows a robot |

Results for every run (logs, final populations, unseen terrain scores) are in `results/`.

## References

- Tanaka, F., & Aranha, C. (2022, December). Co-evolving morphology and control of soft robots using a single genome. In 2022 IEEE Symposium Series on Computational Intelligence (SSCI) (pp. 1235-1242). IEEE.
- Mertan, A., & Cheney, N. (2023, July). Modular controllers facilitate the co-optimization of morphology and control in soft robots. In Proceedings of the Genetic and evolutionary computation conference (pp. 174-183).
- Stensby, E. H., Ellefsen, K. O., & Glette, K. (2021, April). Co-optimising robot morphology and controller in a simulated open-ended environment. In International Conference on the Applications of Evolutionary Computation (Part of EvoStar) (pp. 34-49). Cham: Springer International Publishing.
- Auerbach, J. E., & Bongard, J. C. (2014). Environmental influence on the evolution of morphological complexity in machines. PLoS computational biology, 10(1), e1003399.
- Bhatia, J., Jackson, H., Tian, Y., Xu, J., & Matusik, W. (2021). Evolution gym: A large-scale benchmark for evolving soft robots. Advances in Neural Information Processing Systems, 34, 2201-2214.

### Acknowledgement
Utilized an AI assistant to support parts of the coding and debugging process
