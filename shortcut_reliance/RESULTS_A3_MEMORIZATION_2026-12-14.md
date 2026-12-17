# Results — Experiment A3: does the network memorize the conflict examples at p = 0.99? (AR-020)

Run 2026-12-14 by Claude Code (Opus 5.5) on Mike's Mac (CPU). Status: **EXPLORATORY**.

- Pre-registration: [`PREREG_A3_MEMORIZATION_2026-12-14.md`](PREREG_A3_MEMORIZATION_2026-12-14.md),
  commit `50bb250`, 2026-12-14 12:16:39 -0500. The commit was made before the scored run. It was
  not pushed before the scored run, so the only timestamp is the local commit.
- Code: [`a3_memorization.py`](a3_memorization.py) at `50bb250`. Environment pin:
  [`requirements_A.lock`](requirements_A.lock), Python 3.12.4, macOS 15.6.1 arm64, torch 2.15.0,
  numpy 2.5.5, scikit-learn 1.9.1.
- Raw output: [`results/A3_memorization_scored.json`](results/A3_memorization_scored.json)
  (240 main runs, 20 negative-control runs, 20 positive-control runs, 120 logistic-regression
  runs, 596.9 s wall time).

## The experiment as a story

**The setup.** We built a task with two clues to the answer. The first clue, x1, is easy: one
straight cut through one number. The second clue, x2, is harder: the answer depends on which
of five bands the number falls in. x2 is always right. x1 is right most of the time, at a rate
p that we choose. Each example also carries 18 columns of pure random numbers that carry no
information. A small network learns from 20,000 examples and then meets test data where x1 is
right only half the time. If the network learned x2, it still scores near 100% on that test. If
it leaned on x1, it scores near 50%.

**What A2 found.** When x1 was right 95% of the time, the network learned x2. When x1 was right
99% of the time, the network leaned on x1 and scored about 51%. Weight decay did not change this.
But the 99% network still got every training example right, including the 200 examples where
x1 points the wrong way. It had to get those 200 right somehow, and it did not use x2 to do it.
Our reading was that it memorized them: it learned each of the 200 as a special case. That
reading came from indirect signs, so A3 was built to test it head-on.

**The test.** If the network memorizes an exception, it needs something that makes that example
look different from its neighbours. The 18 random columns give it that: in 18 random
dimensions, every training example sits at its own unique position. So we asked three
questions.

1. *Does it memorize?* Take the 200 exceptions from the training set. Keep x1 and x2 as they
   are, but swap the 18 random columns between training rows. A network that learned x2 does
   not care, and still gets the exceptions right. A network that memorized each exception by
   its random columns loses them.
2. *Does it need the random columns to memorize?* Train with 18, 4 or 0 random columns.
3. *Is it the number of exceptions or their share that matters?* At 95%, the training set had
   1,000 exceptions and the network learned x2. At 99% it had 200. We gave the 99% network
   1,000 exceptions by making the training set five times larger, which keeps the share at 1%.

Before the run, we checked that the test can tell the two stories apart. In the 95% setting,
where the network learns x2, swapping the random columns must leave the exceptions in place.
If it had not, the run would have been declared not scorable.

**What happened.**

- At 99%, the network got every one of its training exceptions right, and then lost 96% of them
  as soon as the random columns were swapped (3–4% kept, on every seed under 7%). It got 96–97%
  of *new* exceptions wrong. That is memorization, and the memory lives in the random columns.
- At 95%, the same swap left 91–95% of the exceptions in place, and the network got 90–95% of
  new exceptions right. That network learned the real rule. On every seed, the two settings
  fall on opposite sides of a wide gap: the highest 99% seed kept 6.2%, the lowest 95% seed
  kept 86.5%.
- Take the random columns away, and the 99% network learns x2. With 0 random columns it scored
  99.5–100% on the half-wrong test on every seed, up from 51%. With 4 random columns it scored 94–96%.
- Give the 99% network 1,000 exceptions instead of 200, and it learns x2 too: 96–98% on the
  half-wrong test. That matches the 95% setting, which also had 1,000 exceptions. The share of
  exceptions stayed at 1%. The count changed, and the count decided.

**What it means.** The shortcut failure in A2 is not a general preference for easy clues. It
needs two things at once: few counter-examples, and spare input dimensions in which the
network can file each counter-example away as a special case. When either is missing, the
cheapest way to fit the data is to learn the real rule, and the network learns it. In this
task, 1,000 counter-examples were enough, and so was removing the spare dimensions.

This agrees with Bayat et al. 2025 (ICLR, arXiv 2412.07684), who report that a network uses the
spurious feature for the majority and memorizes the minority through example-specific noise. It
goes against the prediction from Sagawa et al. 2020 that the share of minority examples drives
the effect. In our setting, the count drives it (see the limits below for one confound).

## Decision: MEMORIZATION THROUGH NOISE, COUNT

The pre-registered decision rule gives **MEMORIZATION THROUGH NOISE** with the label **COUNT**.
The A2 audit reading is confirmed by a direct test.

| # | Statistic | Pass mark | Decay 0 | Decay 0.1 | Result |
|---|---|---|---|---|---|
| M1c | Contrast cell (p = 0.95, K = 18, N = 20,000): conflict acc / exceptions kept after noise shuffle | ≥ 0.80 / ≥ 0.80 | 0.905 / 0.912 | 0.945 / 0.949 | Pass (scorable) |
| M1 | Reference cell (p = 0.99, K = 18, N = 20,000): `conf_train_acc` | ≥ 0.90 | 1.000 | 0.996 | PASS |
| M1 | Reference cell: `conflict_acc` | ≤ 0.10 | 0.037 | 0.030 | PASS |
| M1 | Reference cell: `conf_train_acc_noise_perm` | ≤ 0.20 | 0.042 | 0.033 | PASS |
| M2 | Shifted acc, K = 0 minus reference | ≥ 10 points, CI low ≥ 5 | **+48.6**, CI [48.0, 49.1] | **+48.6**, CI [47.9, 49.2] | Pass |
| M3 | Shifted acc, N = 100,000 minus reference | COUNT: ≥ 10, CI low ≥ 5 | **+46.3**, CI [45.7, 46.9] | **+44.7**, CI [43.9, 45.5] | COUNT |
| M4 | Shifted acc, K = 4 (reported only) | none | 0.944 | 0.960 | Graded with K |

The M1 status is PASS at both decay values. The EXCEPTIONS NOT FITTED outcome, added after the
pilot, did not apply: the lowest single seed in the reference cell at decay 0.1 fitted 97% of
its exceptions.

## Per-cell means (ten seeds each)

| Cell | Decay | `conf_train_acc` | kept after noise shuffle | kept after x2 shuffle | Shifted acc | Conflict acc | ‖W₁ x2‖ | ‖W₁ noise‖ (mean) |
|---|---|---|---|---|---|---|---|---|
| p = 0.95, K = 18, N = 20k | 0 | 1.000 | 0.912 | 0.472 | 0.952 | 0.905 | 9.57 | 2.19 |
| | 0.1 | 1.000 | 0.949 | 0.479 | 0.973 | 0.945 | 6.72 | 1.04 |
| p = 0.95, K = 18, N = 100k | 0 | 1.000 | 0.999 | 0.502 | 1.000 | 0.999 | 12.41 | 1.71 |
| | 0.1 | 0.995 | 0.993 | 0.499 | 0.997 | 0.992 | 4.04 | 0.43 |
| p = 0.95, K = 4, N = 20k | 0 | 1.000 | 1.000 | 0.498 | 1.000 | 1.000 | 10.94 | 3.40 |
| | 0.1 | 1.000 | 1.000 | 0.498 | 1.000 | 1.000 | 6.45 | 1.20 |
| p = 0.95, K = 4, N = 100k | 0 | 1.000 | 1.000 | 0.502 | 1.000 | 1.000 | 11.94 | 2.74 |
| | 0.1 | 1.000 | 1.000 | 0.502 | 1.000 | 1.000 | 2.55 | 0.14 |
| p = 0.95, K = 0, N = 20k | 0 | 1.000 | n/a | 0.501 | 1.000 | 1.000 | 10.54 | n/a |
| | 0.1 | 1.000 | n/a | 0.501 | 1.000 | 1.000 | 5.04 | n/a |
| p = 0.95, K = 0, N = 100k | 0 | 1.000 | n/a | 0.502 | 1.000 | 1.000 | 11.23 | n/a |
| | 0.1 | 1.000 | n/a | 0.502 | 1.000 | 1.000 | 2.15 | n/a |
| **p = 0.99, K = 18, N = 20k (reference)** | 0 | 1.000 | **0.042** | 0.524 | **0.514** | **0.037** | 3.80 | 2.46 |
| | 0.1 | 0.996 | **0.033** | 0.487 | **0.513** | **0.030** | 2.38 | 1.31 |
| p = 0.99, K = 18, N = 100k | 0 | 1.000 | 0.958 | 0.480 | 0.977 | 0.956 | 10.79 | 2.02 |
| | 0.1 | 0.977 | 0.923 | 0.458 | 0.960 | 0.923 | 4.11 | 0.59 |
| p = 0.99, K = 4, N = 20k | 0 | 1.000 | 0.892 | 0.450 | 0.944 | 0.890 | 7.96 | 3.48 |
| | 0.1 | 1.000 | 0.935 | 0.455 | 0.960 | 0.921 | 4.07 | 1.23 |
| p = 0.99, K = 4, N = 100k | 0 | 1.000 | 0.999 | 0.496 | 0.999 | 0.999 | 8.73 | 2.11 |
| | 0.1 | 0.990 | 0.989 | 0.491 | 0.994 | 0.988 | 2.31 | 0.23 |
| p = 0.99, K = 0, N = 20k | 0 | 1.000 | n/a | 0.482 | 1.000 | 1.000 | 9.25 | n/a |
| | 0.1 | 1.000 | n/a | 0.482 | 0.999 | 0.997 | 3.99 | n/a |
| p = 0.99, K = 0, N = 100k | 0 | 1.000 | n/a | 0.509 | 1.000 | 1.000 | 9.40 | n/a |
| | 0.1 | 0.998 | n/a | 0.507 | 0.999 | 0.998 | 1.46 | n/a |

Training accuracy over all examples is ≥ 0.999 in every cell. "n/a": there is no noise block
to shuffle at K = 0.

**Per-seed ranges in the cells that decide.**

| Cell | Decay | Exceptions in training | kept after noise shuffle | Conflict acc | Shifted acc |
|---|---|---|---|---|---|
| Reference (p = 0.99, K = 18, N = 20k) | 0 | 183–219 | 0.015–0.062 | 0.022–0.058 | 0.499–0.530 |
| | 0.1 | 183–219 | 0.011–0.057 | 0.015–0.073 | 0.500–0.537 |
| Contrast (p = 0.95, K = 18, N = 20k) | 0 | 953–1,035 | 0.865–0.931 | 0.843–0.926 | 0.924–0.964 |
| | 0.1 | 953–1,035 | 0.912–0.965 | 0.925–0.968 | 0.960–0.984 |
| p = 0.99, K = 0, N = 20k | 0 | 183–219 | n/a | 0.997–1.000 | 0.999–1.000 |
| | 0.1 | 183–219 | n/a | 0.991–1.000 | 0.995–1.000 |
| p = 0.99, K = 18, N = 100k | 0 | 930–1,071 | 0.948–0.967 | 0.946–0.966 | 0.971–0.983 |
| | 0.1 | 930–1,071 | 0.901–0.949 | 0.895–0.943 | 0.947–0.970 |

No seed falls between the two mechanisms. The highest reference seed kept 6.2% of its
exceptions after the noise shuffle; the lowest contrast seed kept 86.5%.

## What the numbers show

1. **At p = 0.99 with 18 noise columns, the network memorizes the exceptions through the noise.**
   It fits 97–100% of its training exceptions on every seed, keeps only 1–6% of them after the
   noise shuffle, and gets 93–99% of new exceptions wrong.
2. **Where the network learns x2, the noise shuffle does not matter.** In the contrast cell and
   in every cell with K ≤ 4 or N = 100,000, the network keeps 86–100% of its exceptions after
   the shuffle (every seed), and the cell-mean conflict accuracy matches the cell-mean kept
   fraction within 2 points.
3. **The noise columns are necessary for memorization here.** At K = 0, the network could still
   separate the 200 exceptions by their exact x1 and x2 values. It does not: it learns x2 on
   every seed. At K = 4 it also learns x2 on every seed (noise shuffle 0.86–0.98), with shifted
   accuracy 0.93–0.98, a little below K = 0.
4. **The count of exceptions decides, not their share.** At 1% exceptions, 1,000 exceptions
   (N = 100,000) give shifted accuracy 0.960–0.977, against 0.513–0.514 for 200 exceptions. The
   p = 0.95 cell, also with about 1,000 exceptions, gives 0.952–0.973.
5. **Weight decay does not change the mechanism.** Every cell has the same mechanism at decay 0
   and 0.1. Decay 0.1 lowers the weight norms, as expected.

## Claim card

```
Claim (one sentence, plain words): When a shortcut is right 99% of the time, the network fits
  the rare examples where the shortcut is wrong by memorizing each one through its irrelevant
  input columns; with no such columns, or with 1,000 instead of 200 such examples, the
  network learns the true feature instead.
Pre-registration: shortcut_reliance/PREREG_A3_MEMORIZATION_2026-12-14.md, commit 50bb250,
  2026-12-14 12:16:39 -0500 (local commit; not pushed before the scored run)
Decision rule (copied from the pre-registration; apply rows in order):
  M1c fails                                    -> NOT SCORABLE
  M1 FAIL at one or both decay values          -> NOT MEMORIZATION
  M1 NOT FITTED at one or both, FAIL at neither -> EXCEPTIONS NOT FITTED
  M1 PASS at both, M2 passes                   -> MEMORIZATION THROUGH NOISE
  M1 PASS at both, M2 fails                    -> MEMORIZATION, NOT ONLY THROUGH NOISE
  M1 status per decay: PASS if conf_train_acc >= 0.90, conflict_acc <= 0.10 and
  conf_train_acc_noise_perm <= 0.20; NOT FITTED if conf_train_acc < 0.90; FAIL otherwise.
  M1c passes if conflict_acc >= 0.80 and conf_train_acc_noise_perm >= 0.80 at both decays.
  M2 passes if the K = 0 minus reference shifted accuracy is >= 10 points with CI low >= 5,
  at both decays.
  M3 label: COUNT if >= 10 points with CI low >= 5; FRACTION if the whole CI is within
  +/-3 points; else UNRESOLVED. The final label needs the same label at both decays.
Result: MEMORIZATION THROUGH NOISE, COUNT (M2 = +48.6 points at both decays; M3 = +46.3 and
  +44.7 points).

1 Pre-registered ............ [x] PREREG_A3_MEMORIZATION_2026-12-14.md @ 50bb250
2 Score dependence written .. [x] this file, "What the numbers show" (1)-(3)
    inputs it actually depends on: x1 plus the noise columns at p = 0.99, K = 18,
    N = 20,000; x2 in every other cell
3 Scramble / controls ....... [x] PASS
    negative control: PASS (exceptions kept after noise shuffle 0.9997 and 0.9998;
    rule >= 0.95)
    positive control: PASS (conf_train_acc 1.000 and 0.950, conflict_acc 0.005 and 0.002;
    rule >= 0.90 and <= 0.10)
4 Dumbest baseline .......... [x] logistic regression on raw inputs, C = 1
    baseline conf_train_acc = 0.0 in every cell; shifted acc 0.495-0.502
5 Clean-copy reproduction ... [x] fresh worktree of 50bb250, same venv, tolerance 0
    observed: max absolute difference 0 over all 280 runs (4,600 values) and 120
    baseline runs (600 values); summary, design and env identical (bit-identical;
    wall time excluded: 596.9 s and 534.9 s)
6 Anomalies and audits ...... [x] no pre-registered trigger; one observation (x2 shuffle,
    below)
7 Plain-language read ....... [ ] not done (Mike)
8 Independent check ......... [ ] Kolmogorov (GPT-6 Astra), not done
What would falsify it: conflict accuracy at p = 0.99 above 10%, or the noise shuffle leaving
  more than 20% of the exceptions in place (NOT MEMORIZATION); or K = 0 failing to raise
  shifted accuracy by 10 points (MEMORIZATION, NOT ONLY THROUGH NOISE).
Where it is published (every location): nowhere (repository only).
```

## Gate 3: controls

- **Negative control (p = 0.5 in training, no shortcut):** the network fits all of about 10,000
  exceptions and keeps 99.9–100% of them after the noise shuffle on every seed. With no shortcut,
  the network learns x2, and the noise does not carry the fit.
- **Positive control (x2 replaced by noise, p = 0.99):** the only way to fit the exceptions is
  memorization. The network fits 100% (decay 0) and 95.0% (decay 0.1) of them, keeps 0.0–0.5%
  after the noise shuffle, and gets 99.4–99.9% of new exceptions wrong (every seed). The measurement shows
  memorization when memorization is the only option. At decay 0.1 one seed fitted only 82.7% of
  its exceptions; the cell mean still passes.

## Gate 4: baseline

Logistic regression on the raw inputs cannot memorize. It fits 0.0% of the training exceptions
in every cell and gives shifted accuracy 0.495–0.502: its output is the sign of x1. The network
minus the baseline in shifted accuracy is about +1.5 points in the reference cell and +44 to +51
points in every other cell.

## Gate 6: anomalies and audits

The pre-registration lists three triggers.

1. **M1 status differs between decay values:** not triggered (PASS at both).
2. **Reference cell against A2:** not triggered. Shifted accuracy 0.5140 against A2's 0.5135 at
   decay 0 (+0.05 points), 0.5128 against 0.5111 at decay 0.1 (+0.17 points). Tolerance 2 points.
3. **Control failure:** not triggered.

**Observation, not a trigger: the x2 shuffle on training rows.** Training accuracy on the
exceptions falls to cell means of 0.45–0.52 after x2 is shuffled, in every main cell, for
both mechanisms. This
measurement cannot separate the two mechanisms. A network that learned x2 loses the exceptions
because the rule is gone. A memorizing network loses them because moving x2 moves the training
point away from the stored special case (the reference network still puts weight on x2:
‖W₁ x2‖ = 2.4–3.8). The pre-registration used this measurement for no decision. It should not be
used as a memorization test in later work.

## What A3 cannot show

- **Count or total size.** A3 raised the number of exceptions by making the whole training set
  five times larger. The count of exceptions and the total set size rose together, so A3 cannot
  say which of the two does the work. A test that adds exceptions at a fixed total size would
  change the share, so the two cannot be fully separated in one design; a design that adds only
  agreeing examples at a fixed exception count can test the total-size reading.
- **One task, one architecture, one optimizer.** The second dataset (A4, Colored MNIST) is
  required before any public claim.
- **Where the step lies.** A3 does not locate the step between 200 and 1,000 exceptions.
- **K = 4.** M4 shows that 4 noise columns are already too few for memorization here. The
  threshold between 4 and 18 is not located.

## Possible follow-up (each needs a new pre-registration)

- **Total-size test:** keep 200 exceptions and add only agreeing examples (N = 100,000, p ≈
  0.998). If shifted accuracy stays near 0.51, the count of exceptions decides; if it rises,
  the total size does.
- **Locate the thresholds:** exception counts between 200 and 1,000, and K between 4 and 18.
- **A4 (Colored MNIST):** the pre-registration draft should add the memorization measurements
  from A3 (training exceptions kept after a shuffle of the shape pixels, which carry the
  per-example detail in images).
