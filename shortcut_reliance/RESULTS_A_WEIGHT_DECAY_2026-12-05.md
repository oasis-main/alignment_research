# Results — Experiment A: weight decay and shortcut reliance (AR-011)

Run 2026-12-05 by Claude Code (Opus 5.5) on Mike's Mac (CPU). Status: **EXPLORATORY**.

- Pre-registration: [`PREREG_A_WEIGHT_DECAY_2026-12-05.md`](PREREG_A_WEIGHT_DECAY_2026-12-05.md),
  commit `320dd33`, 2026-12-05 11:18:58 -0500, pushed before the scored run.
- Code: [`a_weight_decay.py`](a_weight_decay.py) at `320dd33`. Environment pin:
  [`requirements_A.lock`](requirements_A.lock).
- Raw output: [`results/A_weight_decay_scored_2026-12-05.json`](results/A_weight_decay_scored_2026-12-05.json)
  (180 MLP runs, 10 logistic-regression runs, 104 s wall time).

## Decision: FALSIFIED

The pre-registered decision rule gives FALSIFIED. The point estimate is positive, and the
bootstrap interval lies entirely above 0. More weight decay did **not** increase reliance on the
shortcut in this setup.

| Statistic (admitted values = all six) | Pass mark | Observed |
|---|---|---|
| Spearman ρ, decay rank vs shifted accuracy | ≤ −0.6 | **+0.438** |
| Seed-bootstrap 95% interval | entirely below 0 | **[+0.217, +0.639]** |
| Drop in mean shifted accuracy, decay 0 → decay 1 | ≥ 5 points | **−0.71 points** (a small rise) |

No decay value was excluded, so the primary result (admitted only) and the secondary result (all
values) are the same.

## Per-decay means (ten seeds each)

| Weight decay | Train acc | IID acc | Shifted acc (metric) | Shifted acc, x1 zeroed | IID acc, x2 permuted | ‖W₁ x1‖ / ‖W₁ x2‖ |
|---|---|---|---|---|---|---|
| 0 | 1.000 | 0.995 | 0.947 | 0.991 | 0.549 | 0.455 |
| 1e-4 | 1.000 | 0.994 | 0.946 | 0.991 | 0.550 | 0.456 |
| 1e-3 | 1.000 | 0.994 | 0.946 | 0.991 | 0.550 | 0.454 |
| 1e-2 | 1.000 | 0.995 | 0.950 | 0.993 | 0.546 | 0.438 |
| 1e-1 | 1.000 | 0.997 | **0.969** | 0.998 | 0.529 | **0.379** |
| 1 | 0.998 | 0.995 | 0.954 | 0.988 | 0.543 | **0.555** |

The last column is the ratio of the first-layer weight norms on the x1 and x2 input columns. The
seed standard deviation of shifted accuracy is 0.007 to 0.014 at each value.

## What the numbers show

1. **The model uses the true feature x2 at every decay value.** Permuting x2 drops IID accuracy
   to about 0.55. Zeroing x1 raises shifted accuracy to about 0.99. The shortcut x1 changes the
   answer on about 4 to 5% of shifted test points, not on most of them.
2. **From decay 0 to decay 0.1, reliance on x1 goes down.** Shifted accuracy rises by 2.2 points,
   and the x1/x2 weight-norm ratio falls from 0.455 to 0.379.
3. **At decay 1, reliance on x1 goes back up.** Shifted accuracy falls to 0.954, and the weight-norm
   ratio is the highest of all values (0.555). This is the only point that moves in the claimed
   direction. One point is not enough to support the claim, and the negative control (below) shows
   that decay 1 also degrades the fit without a shortcut.

**Why the design limits the result.** The shortcut agrees with y in only 95% of training
examples. A model that fits the training set must therefore learn x2, and every run did (training
accuracy ≥ 99.5%). The experiment measures *residual* reliance on a shortcut next to a learned
true feature. It does not test *exclusive* reliance as in Shah et al. 2020, where both features
fully predict the label. A test of that version needs a new pre-registration.

## Claim card

```
Claim (one sentence, plain words): When a simple spurious feature and a complex true feature both
  fit the training data, raising weight decay increases reliance on the spurious one.
Pre-registration: shortcut_reliance/PREREG_A_WEIGHT_DECAY_2026-12-05.md, commit 320dd33,
  2026-12-05 11:18:58 -0500
Decision rule: PASS if rho <= -0.6 AND bootstrap 95% CI entirely below 0 AND mean shifted
  accuracy drops >= 5 points from the smallest to the largest admitted decay. FALSIFIED if the
  CI includes 0 or rho > 0. NOT SCORABLE if < 2 admitted values or rho undefined. Otherwise
  NOT PASSED, NOT FALSIFIED.
Result: FALSIFIED (rho = +0.438, CI [+0.217, +0.639], drop = -0.71 points).

1 Pre-registered ............ [x] PREREG_A_WEIGHT_DECAY_2026-12-05.md @ 320dd33
2 Score dependence written .. [x] this file, "What the numbers show" (1)
    inputs it actually depends on: x2 for ~95% of shifted points; x1 for the remaining ~5%
3 Scramble / controls ....... [ ] FAILED (negative control), see below
    positive control: PASS (shifted acc 0.503-0.504 at every decay, rule [0.45, 0.55])
    negative control: FAIL (Spearman -0.269, CI [-0.418, -0.122]; rule: CI includes 0)
    scrambles: x2 permuted -> IID 0.53-0.55; x1 zeroed -> shifted 0.99
4 Dumbest baseline .......... [x] logistic regression on raw inputs
    baseline shifted acc = 0.502, IID 0.950; MLP - baseline (shifted) = +0.444 to +0.467
5 Clean-copy reproduction ... [x] fresh worktree of 320dd33, same venv, tolerance 0
    observed: max absolute difference 0 over all 180 runs (bit-identical)
6 Anomalies and audits ...... [ ] three, see below
7 Plain-language read ....... [ ] not done
8 Independent check ......... [ ] Kolmogorov, not done
What would falsify it: the bootstrap CI includes 0 or rho > 0 (this happened).
Where it is published (every location): nowhere. PR oasis-main/alignment_research#10 (branch only).
```

## Gate 3: negative control failed its rule

With x1 agreement 0.5 in training (no shortcut), the rule asks that weight decay not move shifted
accuracy (bootstrap interval of Spearman includes 0). The interval was [−0.418, −0.122], so the
rule failed. The size of the movement is small: mean shifted accuracy is 0.9998 to 1.0000 for
decay 0 to 0.1 and 0.9983 at decay 1. A rank statistic has no size floor, so a 0.16-point fall at
one value is enough to fail the rule.

The failure says that decay 1 slightly degrades the fit of x2 even when no shortcut exists. That
gives a second explanation for the fall in shifted accuracy at decay 1 in the main condition. The
rule stays as pre-registered. A future pre-registration should give the negative control a size
floor (for example, a mean change of less than 1 point).

## Gate 6: anomalies and audits

1. **Non-monotone curve** (peak at 0.1, fall at 1). The pre-registration requires an audit of the
   admission rule before interpretation. Audit result: the rule excluded no value, and the lowest
   training accuracy at decay 1 was 0.9951. The admission rule did not shape the curve.
2. **Negative control failure** at decay 1, described above.
3. **One synthetic dataset.** The pre-registration names Colored MNIST as the required second
   dataset. A falsified claim does not need it. A new pre-registration that tests exclusive
   reliance should include it.

## Prior art in light of the result

The result agrees in direction with reports that L2 regularization reduces spurious reliance, and
it disagrees with the claimed direction. Bombari & Mondelli 2025 predict increasing spurious
reliance over part of the ridge range only. The fall at decay 1 may correspond to that range, but
one point and a failed negative control do not support that reading. See the Prior art section of
the pre-registration for the sources.

## Possible follow-up (needs a new pre-registration)

- **A2, exclusive reliance:** shortcut agreement 1.0 in training, as in Shah et al. 2020, so that
  neither feature is required to fit the data. Same sweep, plus finer decay values between 0.1
  and 1, and a negative-control rule with a size floor.
