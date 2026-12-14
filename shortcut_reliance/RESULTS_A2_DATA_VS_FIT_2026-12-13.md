# Results — Experiment A2: does the data or the fit regime control shortcut use? (AR-016)

Run 2026-12-13 by Claude Code (Opus 5.5) on Mike's Mac (CPU). Status: **EXPLORATORY**.

- Pre-registration: [`PREREG_A2_DATA_VS_FIT_2026-12-13.md`](PREREG_A2_DATA_VS_FIT_2026-12-13.md),
  commit `52d4218`, 2026-12-13 12:11:11 -0500. The commit was made before the scored run. It was
  not pushed before the scored run, so the only timestamp is the local commit.
- Code: [`a2_data_vs_fit.py`](a2_data_vs_fit.py) at `52d4218`. Environment pin:
  [`requirements_A.lock`](requirements_A.lock) (the venv matched the lock exactly), Python 3.12.4,
  macOS 15.6.1 arm64, torch 2.15.0.
- Raw output: [`results/A2_data_vs_fit_scored.json`](results/A2_data_vs_fit_scored.json)
  (320 main runs, 80 negative-control runs, 160 positive-control runs, 40 logistic-regression
  runs, 388.6 s wall time).

## Decision: DATA, GRADED (audit open, see gate 6)

The pre-registered decision rule gives **DATA** with the label **GRADED**. The agreement rate
moved shifted accuracy by about 49 points. Weight decay moved it by less than the 3-point size
floor at every agreement level. Gate 6 has an open audit trigger (memorization at p = 0.99),
and the pre-registration requires the audit before interpretation. The audit is below.

| # | Statistic | Pass mark | Observed | Result |
|---|---|---|---|---|
| S1 | Agreement effect E (level mean 0.90 − 1.0) | E ≥ 10 points, CI low ≥ 5 | **49.4 points**, CI [49.3, 49.5] | Pass |
| S1b | Graded statistic G (level mean 0.90 − 0.99) | G ≥ 3 points, CI low > 0 | **47.7 points**, CI [47.5, 47.9] | GRADED |
| S2 | Decay range Δ_p, p ≤ 0.99 | Δ_p ≥ 3 points AND Δ_p > N_p | 0.90: 1.05 (N 0.63); 0.95: 2.69 (N 1.69); 0.99: 1.94 (N 1.39) | No level |
| S3 | Decay range Δ_1.0 | Δ ≥ 3 points AND Δ > N | 0.002 (N 0.60) | No |
| S4 | Spearman ρ at p = 1.0 (reported only) | none | −0.008, CI [−0.230, +0.215] | — |

All 32 cells were admitted. No cell was excluded. The run is scorable.

## Per-cell means (ten seeds each)

**Shifted accuracy (primary metric).** Test agreement 0.5.

| p \ decay | 0 | 1e-4 | 1e-3 | 1e-2 | 3e-2 | 1e-1 | 3e-1 | 1 | Level mean |
|---|---|---|---|---|---|---|---|---|---|
| 0.90 | 0.993 | 0.993 | 0.993 | 0.994 | 0.995 | 0.996 | 0.993 | 0.986 | **0.993** |
| 0.95 | 0.957 | 0.957 | 0.958 | 0.959 | 0.964 | 0.975 | 0.982 | 0.955 | **0.963** |
| 0.99 | 0.514 | 0.515 | 0.514 | 0.513 | 0.512 | 0.511 | 0.521 | 0.530 | **0.516** |
| 1.0 | 0.499 | 0.499 | 0.499 | 0.499 | 0.499 | 0.499 | 0.499 | 0.499 | **0.499** |

**Gate 2 diagnostics, level means over the eight decay values.**

| p | Train acc | IID acc | IID acc, x2 permuted | Shifted acc, x1 zeroed | Conflict acc | ‖W₁ x1‖ | ‖W₁ x2‖ | ‖W₁ noise‖ (mean) |
|---|---|---|---|---|---|---|---|---|
| 0.90 | ≥ 0.998 | 0.997–0.999 | 0.50–0.51 | 0.996–1.000 | 0.974–0.992 | 0.84–3.46 | 2.20–10.37 | 0.21–2.07 |
| 0.95 | ≥ 0.997 | 0.995–0.998 | 0.51–0.54 | 0.991–0.998 | 0.905–0.963 | 1.22–4.24 | 2.09–9.76 | 0.27–2.18 |
| 0.99 | ≥ 0.992 | 0.984–0.990 | 0.96–0.98 | 0.62–0.67 | 0.03–0.06 | 1.58–4.87 | 0.83–3.69 | 0.39–2.46 |
| 1.0 | 1.000 | 1.000 | 1.000 | 0.55–0.62 | 0.000 | 2.50–4.66 | 0.26–2.34 | 0.10–2.02 |

Every column is the range over the eight decay values. Most weight norms fall as decay rises.

## What the numbers show

1. **At p = 0.90 and 0.95 the network learns the true feature x2.** Permuting x2 drops IID
   accuracy to 0.50–0.54. Zeroing x1 raises shifted accuracy to 0.991–1.000. This repeats A's
   finding at p = 0.95.
2. **At p = 0.99 the network does not learn x2 well enough to use it.** Permuting x2 leaves IID
   accuracy at 0.96–0.98, close to the 0.99 that x1 alone gives. Shifted accuracy is 0.51–0.53.
   Training accuracy is still ≥ 0.992, so the network fits most of the 200 conflict examples. The
   first-layer weight on the 18 noise columns is the highest of all levels (2.46 at decay 0). The
   most direct reading is that the network fits the conflict examples by memorization through the
   noise columns, not through x2 (the Sagawa et al. 2020 mechanism). With x1 zeroed, shifted
   accuracy is 0.62–0.67, so some x2 signal is present, but x1 decides the output.
3. **At p = 1.0 the network uses only x1.** Shifted accuracy is 0.499 in every cell, and conflict
   accuracy is 0.000. Inside each seed, the eight decay values give shifted accuracies within
   0.001 of each other. The network's output equals sign(x1), the same as the logistic-regression
   baseline. This is the Shah et al. 2020 simplicity-bias result.
4. **The fall happens between p = 0.95 and p = 0.99, not across the full range.** The level mean
   is 0.993 at 0.90, 0.963 at 0.95 and 0.516 at 0.99. The design has no level between 0.95 and
   0.99, so the location of the step is known only to lie between 1,000 and 200 conflict
   examples in 20,000.
5. **Weight decay has a real but small effect when the data rules the shortcut out.** At every
   level p ≤ 0.99 the decay range is above its permutation noise floor and below the 3-point
   size floor. At p = 0.95 the range is 2.69 points: shifted accuracy rises from 0.957 (decay 0)
   to 0.982 (decay 0.3) and falls to 0.955 (decay 1). At decay 1, seed 108 (0.900) and seed 109
   (0.940) are the lowest values in the level.

## Claim card

```
Claim (one sentence, plain words): When a simple shortcut and a complex true feature are both
  available, the agreement rate of the shortcut in the training data sets how much the network
  uses the shortcut, and weight decay does not materially change that.
Pre-registration: shortcut_reliance/PREREG_A2_DATA_VS_FIT_2026-12-13.md, commit 52d4218,
  2026-12-13 12:11:11 -0500 (local commit; not pushed before the scored run)
Decision rule (copied from the pre-registration):
  S1 passes, S2 no, S3 no  -> DATA
  S1 passes, S2 no, S3 yes -> DATA + TIE-BREAKER
  S2 yes (any S1, S3)      -> FIT MATTERS
  S1 fails, S2 no          -> NO SIMPLICITY BIAS HERE
  S1 fails if E < 10 points or the lower end of its 95% interval < 5 points. When S1 passes,
  the outcome carries GRADED (G >= 3 points and CI low > 0) or CLIFF. NOT SCORABLE if any
  agreement level has fewer than two admitted decay values.
  "Decay matters at p": Delta_p >= 3 points AND Delta_p > N_p (95th percentile of 10,000
  decay-label permutations at that level).
Result: DATA, GRADED (E = 49.4 points, CI [49.3, 49.5]; G = 47.7 points, CI [47.5, 47.9];
  no decay range reaches 3 points; Delta_1.0 = 0.002 points).

1 Pre-registered ............ [x] PREREG_A2_DATA_VS_FIT_2026-12-13.md @ 52d4218
2 Score dependence written .. [x] this file, "What the numbers show" (1)-(3)
    inputs it actually depends on: x2 at p <= 0.95; x1 plus memorized conflict
    examples at p = 0.99; x1 only at p = 1.0
3 Scramble / controls ....... [x] PASS
    negative control: PASS (range of cell-mean shifted acc 0.29 points; rule < 1 point)
    positive control: PASS (shifted acc 0.502-0.503 in every cell; rule [0.45, 0.55])
    scrambles: per-cell x1-permuted, x2-permuted and x1-zeroed metrics in the JSON
4 Dumbest baseline .......... [x] logistic regression on raw inputs, C = 1
    baseline shifted acc = 0.499 at every p; MLP - baseline (shifted) = +45.6 to +49.8
    points at p <= 0.95, +1.2 to +3.2 at p = 0.99, 0.0 at p = 1.0
5 Clean-copy reproduction ... [x] fresh worktree of 52d4218, same venv, tolerance 0
    observed: max absolute difference 0 over all 560 runs and 40 baseline runs;
    summary identical (bit-identical; wall time excluded)
6 Anomalies and audits ...... [ ] memorization flag (audit below); Mike's read needed
7 Plain-language read ....... [ ] not done
8 Independent check ......... [ ] Kolmogorov, not done
What would falsify it: a decay range >= 3 points above its noise floor at any p <= 0.99
  (FIT MATTERS), or E < 10 points (NO SIMPLICITY BIAS HERE).
Where it is published (every location): nowhere (repository only).
```

## Gate 3: controls

- **Negative control (x1 agreement 0.5 in training):** shifted accuracy is 0.997–1.000 at every
  decay value. The range is 0.29 points, below the 1-point limit. Experiment A's negative control
  failed on a rank test. The size-floor rule in A2 removes that problem.
- **Positive control (x2 replaced by noise):** shifted accuracy is 0.502–0.503 in all 16 cells.
  At p = 0.95, training accuracy falls from 1.000 (decay 0) to 0.950 (decay 1): without x2, low
  decay memorizes the conflict examples and high decay does not.

## Gate 6: anomalies and audits

The pre-registration lists three triggers: a non-monotone agreement curve, a memorization flag,
and a control failure.

1. **Non-monotone agreement curve:** not triggered. The level means fall at each step.
2. **Control failure:** not triggered.
3. **Memorization flag: triggered.** The rule flags a cell (p < 1.0) when mean training accuracy
   is ≥ 0.99 and mean IID accuracy with x2 permuted is within 2 points of p. Three cells were
   flagged: p = 0.99 at decay 0.01 (x2-permuted IID 0.972), 0.03 (0.975) and 0.1 (0.977).

**Audit of the memorization flag.**

- The other five cells at p = 0.99 miss the 2-point tolerance by small amounts: 0.970 (decay 0),
  0.970 (1e-4), 0.969 (1e-3), 0.969 (0.3) and 0.960 (1). Their shifted accuracy (0.511–0.530),
  conflict accuracy (0.026–0.062) and weight norms follow the same pattern as the flagged
  cells. The flag rule separates them by a threshold, not by a difference in mechanism. **The
  audit finding is that the whole p = 0.99 level fits the conflict examples by memorization,
  not by x2.**
- The finding holds for every seed. At p = 0.99, all 80 runs (10 seeds × 8 decay values) have
  shifted accuracy between 0.504 and 0.558. No seed learned x2 as at p = 0.95.
- No flagged or unflagged cell at p = 0.90 or 0.95 meets either part of the memorization
  pattern: x2-permuted IID accuracy is 0.50–0.54 there.
- **Effect on the decision.** The memorization finding does not change any statistic or the
  decision. It changes what the DATA outcome means at p = 0.99. The fall in shifted accuracy from
  0.95 to 0.99 is a change in how the network fits the minority examples (learn x2, or memorize),
  not a gradual rise in shortcut use. The pre-registration defined GRADED as "shortcut use
  already rises between 90% and 99% agreement". That is true here, but the rise is a single step
  between 0.95 and 0.99.

## Replication of Experiment A at p = 0.95

The six shared cells (new seeds 100–109, A used 0–9):

| Decay | A | A2 | A2 − A (points) |
|---|---|---|---|
| 0 | 0.947 | 0.957 | +1.05 |
| 1e-4 | 0.946 | 0.957 | +1.06 |
| 1e-3 | 0.946 | 0.958 | +1.22 |
| 1e-2 | 0.950 | 0.959 | +0.97 |
| 1e-1 | 0.969 | 0.975 | +0.60 |
| 1 | 0.954 | 0.955 | +0.07 |

No difference reaches the 2-point audit trigger. The A2 values are higher in all six cells. The
two seed sets draw different datasets, and each seed's dataset is shared by its eight decay
values, so a shift of the whole curve between seed sets is expected. The shape repeats: a rise up
to decay 0.1 and a fall at decay 1. The new value 0.3 is the highest at this level (0.982).

## What A2 cannot show

A2 uses one synthetic dataset, one architecture and one optimizer. The pre-registration requires
Colored MNIST with the same agreement sweep before any public claim. The step between 0.95 and
0.99 is located only to that interval. The memorization reading rests on weight norms and
scramble metrics, not on a direct test (for example, accuracy on the conflict training examples
after the noise columns are permuted).

## Possible follow-up (each needs a new pre-registration)

- **Locate the step:** agreement levels between 0.95 and 0.99 (for example 0.96, 0.97, 0.98).
- **Test the memorization reading directly:** report training accuracy on the conflict examples
  with the noise columns permuted, and repeat p = 0.99 with fewer noise columns or a larger
  training set.
- **Second dataset:** Colored MNIST, required before any public claim.
