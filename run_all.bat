@echo off

for %%s in (0 1 2) do (
    python run_ga.py --mode fixed --seed %%s
    python run_ga.py --mode varied --seed %%s
)

python test_unseen.py results\fixed_seed0 results\fixed_seed1 results\fixed_seed2 results\varied_seed0 results\varied_seed1 results\varied_seed2 > results\unseen_summary.txt
type results\unseen_summary.txt

python plot.py results\fixed_seed0 results\fixed_seed1 results\fixed_seed2 results\varied_seed0 results\varied_seed1 results\varied_seed2

python make_gif.py results\fixed_seed0 --env Walker-v0
python make_gif.py results\fixed_seed0 --env ObstacleTraverser-v1
python make_gif.py results\varied_seed0 --env ObstacleTraverser-v1

echo.
echo All done. Results are in results\, plots and GIFs in figures\
