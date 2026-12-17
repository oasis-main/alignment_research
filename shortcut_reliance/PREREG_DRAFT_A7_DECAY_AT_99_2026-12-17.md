# PRE-REGISTRATION DRAFT — Experiment A7: does weight decay move shortcut use at 99% agreement?

> **Status: DRAFT 2026-12-17. Not locked.** Nothing in this file is a commitment until Mike
> confirms the design choices and the pass marks, and the file is renamed to `PREREG_A7_…` and
> committed with its code, before any scored run (gate 1 of
> [`RESEARCH_STANDARD.md`](../RESEARCH_STANDARD.md)).
> Queue item: AR-025 in the local `.swarm/queue.md` (not published).
> Follows: [`RESULTS_A4_COLORED_MNIST_2026-12-16.md`](RESULTS_A4_COLORED_MNIST_2026-12-16.md),
> audit item 1. A7 does not change or re-score A4: A4's S2 outcome at p = 0.99 stays "no".
> Design written by Claude Code on 2026-12-17.

## Lock checklist

- [ ] Mike sets the pass marks (proposals below).
- [ ] Mike confirms the design choices in "Design choices".
- [x] Seeds fixed and listed: scored 700-739 (40 seeds). No pilot is needed: A7 runs A4's
      unchanged `run_one` on settings that A4 already ran.
- [x] Scorer written (`shortcut_reliance/a7_decay_at_99.py`, draft SHA-256
      `af4a0745…a647`, 2026-12-17) and tested: 18 unit tests on synthetic rows
      (`test_a7_decay_at_99.py`). The final SHA-256 is recorded here at the lock.
- [ ] Modal wrapper written (`shortcut_reliance/a7_modal.py`), with unit tests.
- [ ] Decision rule copied into the claim card section of the result file. (Done at result time.)
- [ ] This file renamed to `PREREG_A7_DECAY_AT_99_<date>.md` and committed, with the code,
      before any scored run.

## The experiment in plain words

In A4, weight decay moved shortcut use by less than 3 points at every agreement level, so the
pre-registered rule said "decay does not matter". At 99% agreement the range was 2.97 points,
just under the mark. The range was above its noise floor, 9 of 10 seeds moved in the same
direction (more decay, more shortcut use), and the paired interval [1.7, 4.4] points included 3.
Ten seeds cannot tell a real effect of about 3 points from a smaller one.

A7 repeats A4's setting at 99% and 95% agreement with 40 new seeds and four decay values, and
tests the decay effect with a paired test that is defined before the run.

**Why we are running it.** The claim from A2 and A4 is that the training data, not the fit
regime, controls shortcut use. A real decay effect of 3 points or more at 99% would qualify that
claim at the point where it matters most: where the counter-examples are few. Experiment A
predicted that more decay gives more shortcut use, and A falsified that on the synthetic task.
A7 checks whether a small version of A's effect exists on images.

## Design

**Data, model and training.** A4's `run_one`, unchanged, including A4's random colour draw
(not A5's exact counts). A7 tests A4's setting, so it uses A4's code path.

**Sweep.** p ∈ {0.95, 0.99} × decay ∈ {0, 0.1, 0.3, 1} × seeds 700-739 = 320 main runs. Decay
values 0.1, 0.3 and 1 hold most of the A4 change at 99%.

**Admission rule.** As A4.

### Statistics, pass marks and decision rule

For seed s, d_s = `shifted_acc`(p 0.99, decay 0) − `shifted_acc`(p 0.99, decay 1). The two runs
of one seed use the same training and test images, so each d_s is a paired difference.

| # | Statistic | Definition |
|---|---|---|
| T1 | Decay effect Δ99 | Mean of d_s over the 40 seeds. Interval: paired bootstrap, 10,000 seed resamples, percentile method, seed 12345 |
| T2 | Sign-flip test | Two-sided p-value from 10,000 random sign flips of the d_s, seed 54321. Reported only |
| T3 | Dose | The same paired mean for decay 0.1 and decay 0.3 against decay 0. Reported only |
| T4 | Comparison level | Δ95, the same as T1 at p = 0.95, and the paired difference Δ99 − Δ95. Reported only |

**Proposed decision (from T1 alone):**

| Condition | Outcome |
|---|---|
| Either decay value of T1 not admitted at p = 0.99 | **NOT SCORABLE** |
| abs(Δ99) ≥ 3 points and the interval excludes 0 | **DECAY MATTERS AT 0.99** |
| abs(Δ99) < 3 points and the interval excludes 0 | **SMALL DECAY EFFECT** |
| The interval includes 0 and lies inside ±3 points | **NO DETECTED DECAY EFFECT** |
| The interval includes 0 and reaches past ±3 points | **UNRESOLVED** |

The sign of Δ99 is reported with the outcome. A positive Δ99 means more decay gives more
shortcut use (A's direction).

**What each outcome does to the A2 and A4 claim.** DECAY MATTERS AT 0.99 adds a qualification to
the claim card: "at 99% agreement, weight decay moves shortcut use by Δ99 points". SMALL DECAY
EFFECT adds a note with the size. The other outcomes add nothing. No outcome re-scores A4.

**Power.** In A4, the ten per-seed values of d_s at 99% ran from −1.3 to +6.1 points, with a
standard deviation of 2.5 points. With 40 seeds and the same spread, the interval for Δ99 is
about ±0.8 points wide, so A7 can tell an effect of 3 points from an effect of 1.5 points.

**Prediction (reported only).** Claude Code: SMALL DECAY EFFECT or DECAY MATTERS AT 0.99, with
Δ99 between 1.5 and 4.5 points and positive (A4's paired interval was [1.7, 4.4]).

**T1 on the A4 rows (known before the lock).** The scorer's paired statistic, applied to A4's
published rows (seeds 300-309, p = 0.99), gives Δ99 = 2.97 points, interval [1.5, 4.4], and the
outcome SMALL DECAY EFFECT. Nine of ten seeds are positive (sign-flip p = 0.009). The same
paired difference in `conflict_acc` is 5.7 points, interval [2.8, 8.3]. The conflict effect is
about twice the shifted effect because half of each shifted test set has the wrong colour. A7 is
therefore not blind to the direction or the size. The 40 new seeds are its only new information,
and A7 does not pool them with A4's seeds.

**Why T1 uses shifted accuracy, not conflict accuracy.** A2 and A4 set their 3-point marks on
shifted accuracy. A7 keeps that metric, so that its outcome speaks to the same claim. On the
conflict scale, the 3-point mark is about 6 points.

### Gates

| Gate | Check | Pass rule |
|---|---|---|
| 2, score dependence | A4's per-run measurements; `conflict_acc` and the shape swap at each decay value | Reported. A decay effect that shows in the shifted accuracy but not in `conflict_acc` is an audit item |
| 3, negative control | Colour agreement 0.5, decay 0 and 1, seeds 700-709 | Range of cell-mean shifted accuracy < 1 point |
| 3, positive control | Labels drawn independently of the digit, p = 0.99, decay 0 and 1, seeds 700-709 | Mean shifted accuracy in [0.45, 0.55] in every cell |
| 4, dumbest baseline | Colour only; logistic regression on the 392 inputs, C = 1 | Reported per level |
| 5, clean copy | Re-run all runs from a fresh checkout of the run commit, same GPU type and image | Every cell mean within 0.5 points; the same outcome label |
| 6, anomaly | A cell mean more than 3 points from A4's value at the same (p, decay); a control failure | Audit before interpretation |

**What A7 cannot show.** A7 tests one agreement level in depth. It does not test decay at the
new A5 levels between 0.99 and 1.0, where the counter-examples are fewer still.

### Run rules (from the A4 run)

- **No partial results.** No test metric from partial rows is computed or sent to any person
  until the scored run ends. An aborted run is re-run in full from the same run commit.
- The full run fits inside the 2-hour limit of the Modal approval at 5 GPUs.

## Design choices (proposed; Mike to confirm)

1. 40 new seeds (700-739). A4's seeds 300-309 are not reused, because their result is the reason
   for this test.
2. Decay values 0, 0.1, 0.3 and 1; agreement levels 0.95 and 0.99.
3. The paired mean of decay 0 against decay 1 as the single decision statistic, with the
   3-point mark from A2 and A4.
4. A4's code path unchanged, including the random colour draw.
5. Runner and compute as A4.

## Compute

- Runs: 320 main, 20 negative-control, 20 positive-control = 360 GPU runs, plus 80 baseline
  runs on CPU.
- Projection from A4's measured times: about 53 minutes at 5 GPUs, about 2 USD. The clean copy
  costs the same again.
- Approval: ledger entry INFRA-0015 covers `modal run shortcut_reliance/a7_modal.py` under the
  same limits as A4. Mike gives the go-ahead for the scored run and the clean copy in his own
  chat with Yes Man.

## Run record (proposed)

- Author (design and scorer): Claude Code
- Runner: Kolmogorov (Modal wrapper); operator of the Modal account: Yes Man
- Independent checker for gates 3-5: Kolmogorov (GPT-6 Astra)
- Code path: `shortcut_reliance/a4_colored_mnist.py` `run_one` (unchanged, SHA-256
  `74a927d9…6471`) and `shortcut_reliance/a7_decay_at_99.py` (spec builder and scorer)
- Output: `shortcut_reliance/results/A7_decay_at_99_scored.json`
- Interface for the Modal wrapper: `build_specs(cache, device)` (the 360 run specs),
  `baseline_pairs()` (the 80 `(agree, seed)` pairs for `a4.baselines`), and
  `summarise(rows, base)` (the decision). `summarise` stops if any expected row is missing,
  extra or duplicated. `check_science_hash()` stops if `a4_colored_mnist.py` is not the locked
  A4 file.
- Seeds: scored 700-739; bootstrap seed 12345 (one shared resampling of the seed list for
  every paired statistic); sign-flip seed 54321
- Environment pin: `requirements_A.lock`
