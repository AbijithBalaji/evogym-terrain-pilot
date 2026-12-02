# Pilot v2 results

Pre-registered comparisons from Pilot_v2_Design.md. Values are per seed; tables show median [25th, 75th percentile].

**Reproduction check (v1 vs v2, same seeds):** PASSED (6/6 runs identical).

## Per condition

| Measure | F (n=10) | V (n=10) | FI (n=10) | VIA (n=10) | VIN (n=10) | FIiso (n=10) |
|---|---|---|---|---|---|---|
| held-out score (4 terrains) | 0.65 [0.35, 1.35] | 1.12 [0.80, 1.42] | 1.49 [0.80, 2.03] | 1.46 [1.14, 1.72] | 1.17 [0.90, 1.36] | 1.29 [0.80, 1.50] |
| strictly unseen score (3 terrains) | 0.68 [0.50, 1.23] | 1.19 [1.14, 1.27] | 1.20 [1.00, 1.63] | 1.19 [1.06, 1.25] | 1.31 [1.14, 1.39] | 1.34 [1.10, 1.61] |
| flat score | 5.91 [5.05, 6.41] | 4.11 [3.53, 5.02] | 7.09 [6.45, 7.60] | 5.17 [4.75, 5.80] | 4.52 [4.06, 5.15] | 6.09 [5.50, 6.30] |
| failures on held-out terrain | 6 [4, 8] | 4 [1, 7] | 3 [1, 5] | 2 [1, 4] | 3 [2, 5] | 4 [2, 5] |
| final diversity (T&A distance) | 4.94 [4.38, 5.04] | 5.27 [4.54, 6.36] | 4.03 [3.58, 4.49] | 5.86 [5.22, 6.95] | 9.17 [8.12, 10.36] | 11.38 [10.71, 11.72] |
| final diversity (cells that differ) | 7.62 [6.73, 8.08] | 7.90 [6.85, 9.94] | 5.92 [5.42, 6.21] | 9.26 [7.58, 10.69] | 13.30 [12.24, 15.70] | 16.53 [16.25, 16.81] |
| final within-island diversity (T&A) | 4.94 [4.38, 5.04] | 5.27 [4.54, 6.36] | 3.22 [2.98, 3.37] | 4.57 [3.70, 5.13] | 3.67 [3.38, 3.90] | 3.10 [2.89, 3.20] |
| simulations used | 882 [882, 882] | 884 [884, 884] | 884 [884, 884] | 888 [888, 888] | 896 [896, 896] | 884 [884, 884] |
| generations | 40 [40, 40] | 20 [20, 20] | 44 [44, 44] | 22 [22, 22] | 43 [43, 43] | 44 [44, 44] |

## Primary comparisons (Holm-corrected)

| # | Claim | Measure | Median A vs B | A12 | p | p (Holm) | Verdict |
|---|---|---|---|---|---|---|---|
| C1 | Averaged variation generalises better (H1) (V vs F) | held-out score (4 terrains) | 1.12 vs 0.65 | 0.57 (small) | 0.623 | 1.000 | inconclusive (same direction, small effect) |
| C2 | Averaged variation does not raise diversity (H1) (V vs F) | final diversity (T&A distance) | 5.27 vs 4.94 | 0.62 (small) | 0.364 | 1.000 | consistent (no significant difference, small effect) |
| C3 | Islands raise diversity (H2) (FI vs F) | final diversity (T&A distance) | 4.03 vs 4.94 | 0.19 (large) | 0.021 | 0.085 | inconclusive (opposite direction, large effect) |
| C4 | Terrain niches raise diversity beyond islands (H3) (VIN vs FI) | final diversity (T&A distance) | 9.17 vs 4.03 | 0.97 (large) | 0.000 | 0.002 | supported |
| C5 | Terrain niches generalise at least as well (H3) (VIN vs V) | held-out score (4 terrains) | 1.17 vs 1.12 | 0.58 (small) | 0.571 | 1.000 | consistent (not significantly lower) |

A12 = chance that a random seed of A beats a random seed of B (0.5 = no difference; 0.64 medium, 0.71 large). With 10 vs 10 seeds only large effects are reliably detected.

## Secondary comparisons (not corrected, for description only)

| # | A vs B | Measure | Median A vs B | A12 | p |
|---|---|---|---|---|---|
| S1 | VIA vs V | final diversity (T&A distance) | 5.86 vs 5.27 | 0.64 (medium) | 0.307 |
| S2 | VIA vs FI | final diversity (T&A distance) | 5.86 vs 4.03 | 0.90 (large) | 0.003 |
| S3 | VIA vs V | held-out score (4 terrains) | 1.46 vs 1.12 | 0.75 (large) | 0.064 |
| S4 | FI vs F | held-out score (4 terrains) | 1.49 vs 0.65 | 0.75 (large) | 0.064 |
| S5 | V vs F | strictly unseen score (3 terrains) | 1.19 vs 0.68 | 0.67 (medium) | 0.212 |
| S6 | VIN vs V | strictly unseen score (3 terrains) | 1.31 vs 1.19 | 0.69 (medium) | 0.162 |
| S7 | V vs F | flat score | 4.11 vs 5.91 | 0.22 (large) | 0.038 |
| S8 | FI vs F | flat score | 7.09 vs 5.91 | 0.83 (large) | 0.014 |
| S9 | VIN vs V | final diversity (T&A distance) | 9.17 vs 5.27 | 0.90 (large) | 0.003 |

## Exploratory control (added after seeing the results, not corrected)

FIiso = islands on flat ground with no migration. If VIN's extra diversity came only from islands being cut off from each other, FIiso should be about as diverse as VIN.

| # | Question | A vs B | Measure | Median A vs B | A12 | p |
|---|---|---|---|---|---|---|
| E1 | Terrain niches vs fully isolated flat islands | VIN vs FIiso | final diversity (T&A distance) | 9.17 vs 11.38 | 0.11 (large) | 0.004 |
| E2 | Does removing migration keep diversity? | FIiso vs FI | final diversity (T&A distance) | 11.38 vs 4.03 | 1.00 (large) | 0.000 |
| E3 | Isolated islands vs single population | FIiso vs F | final diversity (T&A distance) | 11.38 vs 4.94 | 1.00 (large) | 0.000 |
| E4 | Generalisation: niches vs isolation | VIN vs FIiso | held-out score (4 terrains) | 1.17 vs 1.29 | 0.53 (negligible) | 0.850 |
| E5 | Cost of no migration on flat score | FIiso vs FI | flat score | 6.09 vs 7.09 | 0.23 (large) | 0.045 |

Figures: `figures_v2/diversity_v2.png`, `figures_v2/final_diversity_v2.png`, `figures_v2/heldout_v2.png`, `figures_v2/flat_v2.png`