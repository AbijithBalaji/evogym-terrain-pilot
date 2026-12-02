@echo off
REM No-migration control (FIiso): islands on flat ground that never exchange robots.
REM Run from the project folder with the venv activated:  run_control.bat

for %%s in (0 1 2 3 4 5 6 7 8 9) do (
    if not exist results_v2\FIiso_seed%%s\final_population.npz python run_islands.py --mode FIiso --seed %%s
)

python test_unseen.py --root results_v2 --skip-existing > results_v2\unseen_summary_control.txt
python analyze.py results_v2

echo.
echo Done. The new section is at the bottom of results_v2\summary.md
