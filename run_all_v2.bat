@echo off
REM Pilot v2: 5 conditions x 10 seeds, then the unseen-terrain test and the analysis.
REM See Pilot_v2_Design.md in the project for what each condition tests.
REM Run from the project folder with the venv activated:  run_all_v2.bat
REM Safe to stop and restart: finished runs are skipped.

for %%s in (0 1 2 3 4 5 6 7 8 9) do (
    if not exist results_v2\F_seed%%s\final_population.npz   python run_ga.py --mode fixed  --seed %%s --out results_v2\F_seed%%s
    if not exist results_v2\V_seed%%s\final_population.npz   python run_ga.py --mode varied --seed %%s --out results_v2\V_seed%%s
    if not exist results_v2\FI_seed%%s\final_population.npz  python run_islands.py --mode FI  --seed %%s
    if not exist results_v2\VIA_seed%%s\final_population.npz python run_islands.py --mode VIA --seed %%s
    if not exist results_v2\VIN_seed%%s\final_population.npz python run_islands.py --mode VIN --seed %%s
)

python test_unseen.py --root results_v2 --skip-existing > results_v2\unseen_summary.txt
python analyze.py results_v2

echo.
echo All done. Read results_v2\summary.md and the plots in figures_v2\
