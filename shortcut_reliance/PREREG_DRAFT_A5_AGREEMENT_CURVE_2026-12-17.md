# PRE-REGISTRATION DRAFT — Experiment A5: the shape of the agreement curve on Colored MNIST

> **Status: DRAFT 2026-12-17. Not locked.** Nothing in this file is a commitment until Mike
> confirms the design choices and the pass marks, and the file is renamed to `PREREG_A5_…` and
> committed with its science code, before any scored run (gate 1 of
> [`RESEARCH_STANDARD.md`](../RESEARCH_STANDARD.md)).
> Queue item: AR-023 in the local `.swarm/queue.md` (not published).
> Follows: [`RESULTS_A4_COLORED_MNIST_2026-12-16.md`](RESULTS_A4_COLORED_MNIST_2026-12-16.md).
> A5 does not change or re-score A4.
> Design written by Claude Code on 2026-12-17. The levels between 0.95 and 0.99 come from Mike's
> read of A4 (2026-12-17): "we should add more granularity between 95% and 99% not just 99% and
> 100%. There seems to be plenty of slope in that part of the domain".

## Lock checklist

- [ ] Prior-art search for agreement sweeps on Colored MNIST finer than 95 / 99 / 100%.
- [ ] Mike sets the pass marks (proposals below).
- [ ] Mike confirms the design choices in "Design choices".
- [x] Seeds fixed and listed: scored 400-409, pilot 4000-4001.
- [ ] Science code written (`shortcut_reliance/a5_agreement_curve.py`), tested on synthetic
      images, and its SHA-256 recorded here.
- [ ] Modal wrapper written (`shortcut_reliance/a5_modal.py`), with unit tests.
- [ ] Pilot run on seeds 4000-4001 (training accuracy and wall time only).
- [ ] Decision rule copied into the claim card section of the result file. (Done at result time.)
- [ ] This file renamed to `PREREG_A5_AGREEMENT_CURVE_<date>.md` and committed, with the code,
      before any scored run.

## The experiment in plain words

A4 measured four points on a curve. The x-axis is how often the colour agrees with the label in
training. The y-axis is the accuracy on test images where the colour is a coin flip. A4 found
0.959 at 90% agreement, 0.935 at 95%, 0.809 at 99% and 0.502 at 100%. Four points cannot show
the shape of the curve between them. A5 measures ten points: 90%, 95%, 96%, 97%, 98%, 99%, 99.5%,
99.8%, 99.9% and 100%.

**Why we are running it.** The curve answers a practical question: how many counter-examples
does a network need to learn the true clue instead of the shortcut? A3 showed that on A2's task
the count of counter-examples decides, not their share. On 20,000 training images, the ten
levels give 2,000, 1,000, 800, 600, 400, 200, 100, 40, 20 and 0 counter-examples. Two parts of
the curve are open:

1. **Between 95% and 99%** (1,000 to 200 counter-examples). A4 lost 12.6 points here. Mike's
   reading of A4 is that this part of the curve has a real slope. A5 tests whether the fall is a
   smooth slope or a single step.
2. **Between 99% and 100%** (200 to 0 counter-examples). A4 lost 30.6 points here. A5 tests how
   few counter-examples still teach shape, and whether the fall to colour-only is gradual or
   comes only at the last step.

## Design

**Data.** As A4 (MNIST, binary label 0-4 vs 5-9, 14 × 14, red or green channel, N = 20,000
training images per seed, test sets of 5,000), with one change:

- **Exact counter-example counts.** A4 drew the colour of each image at random with probability
  p, so the count varied by seed (183-239 at p = 0.99). At 20 counter-examples that variation
  would be about ±5. A5 fixes the count: K = round((1 − p) × 20,000). Per seed, one random
  ordering of the 20,000 training rows is drawn, and the first K rows get the wrong colour. So the
  counter-examples at a smaller K are a subset of those at every larger K, and a seed uses the
  same training images at every level.
- Test sets as A4: IID (agreement p, random draw), shifted (agreement 0.5, **primary metric**),
  conflict (agreement 0.0).

**Model and training.** A4's CNN, optimizer, learning rate, batch size and 10,000 steps,
unchanged.

**Sweep.** p ∈ {0.90, 0.95, 0.96, 0.97, 0.98, 0.99, 0.995, 0.998, 0.999, 1.0} ×
decay ∈ {0, 1e-2, 1} × seeds 400-409 = 300 main runs. A4 found that decay moves shortcut use by
less than 3 points, so A5 uses three decay values (none, a typical value, the largest A4 value)
and spends the compute on agreement levels. Experiment A7 tests decay at p = 0.99 separately.

**Admission rule.** As A4: a cell is admitted if all ten seeds reach a training accuracy of at
least (the colour-agreement fraction) − 0.005.

**Measurements per run.** A4's set: `train_acc`, `conf_train_acc`, `conf_train_acc_shape_swap`,
`iid_acc`, `shifted_acc`, `conflict_acc`, `iid_acc_shapes_shuffled`,
`shifted_acc_colour_removed`, plus `n_conf_train`.

### Statistics, pass marks and decision rule

All intervals use the **paired-seed bootstrap**: each of 10,000 draws resamples the ten seed
numbers once and uses the same resampled seeds in every cell (percentile method, seed 12345).
A4 showed why: one seed draws the same images in every cell, so the cells are paired (A4 audit
item 3). The level mean m(p) is the mean of the admitted cell means at that level.

| # | Statistic | Definition |
|---|---|---|
| C1 | Region drop D_R | LOW region: m(0.95) − m(0.99). HIGH region: m(0.99) − m(1.0) |
| C2 | Step drops δ_j | The four adjacent drops in each region. LOW: 0.95→0.96, 0.96→0.97, 0.97→0.98, 0.98→0.99. HIGH: 0.99→0.995, 0.995→0.998, 0.998→0.999, 0.999→1.0. A step is **real** if its interval has a lower end > 0 |
| C3 | Largest share L_R | The largest δ_j in the region divided by D_R |
| C4 | Shape share s(p) | (m(p) − m(1.0)) / (m_neg − m(1.0)), with m_neg the negative-control mean. 0 = colour only, 1 = as much shape as with no shortcut |
| C5 | Half-shape count K50 | The count K where s = 0.5, by linear interpolation in log K between the two bracketing levels. If s(0.999) > 0.5, K50 is reported as "below 20" |

**Proposed pass marks and decision, per region (LOW and HIGH separately):**

| Condition | Outcome for the region |
|---|---|
| D_R < 3 points, or the lower end of its interval ≤ 0 | **FLAT** |
| L_R ≥ 0.60 | **STEP** at the step that holds the largest drop |
| L_R < 0.60 and at least 3 of the 4 steps are real | **SLOPE** |
| Otherwise | **MIXED** |
| Any level with fewer than two admitted decay values | **NOT SCORABLE** (whole experiment) |

The result reports one outcome for LOW and one for HIGH, for example "LOW: SLOPE; HIGH: STEP at
0.999→1.0". K50 with its interval is the headline number but does not decide an outcome.

**Why 0.60.** If the curve were a straight line in log K, the four LOW steps
(1,000→800→600→400→200) would hold 14%, 18%, 25% and 43% of the LOW drop. A share of 60% or more
is well above the steepest step of a smooth log-K curve, so it counts as a step. The HIGH region
ends at K = 0, where log K has no value, so the last HIGH step (20→0) has no smooth-curve
reference. The same 0.60 rule applies there, and the result file states this limit.

**Predictions (reported only, no effect on any outcome).**

- Mike (2026-12-17): LOW is SLOPE.
- Claude Code: LOW is SLOPE. K50 lies between 20 and 200 counter-examples (A4 gives s(0.99) ≈
  0.65, so the half-shape point is below 200).

### Gates

| Gate | Check | Pass rule |
|---|---|---|
| 2, score dependence | A4's per-cell measurements, at all ten levels | Reported. Memorization flag as A4 |
| 3, negative control | Colour agreement 0.5, the three decay values, ten seeds. Admission rule not applied | Range of cell-mean shifted accuracy < 1 point |
| 3, positive control | Labels drawn independently of the digit, p = 0.99, the three decay values. Admission rule not applied | Mean shifted accuracy in [0.45, 0.55] in every cell |
| 4, dumbest baseline | (a) Colour only. (b) Logistic regression on the 392 raw inputs, C = 1, per level and seed | Report CNN minus each baseline per level |
| 5, clean copy | Re-run all runs from a fresh checkout of the run commit, on the same GPU type and image | Every cell mean within 0.5 points; every outcome label the same |
| 6, anomaly | A level mean that rises by more than 1 point as agreement rises; a decay range ≥ 3 points above its permutation noise floor at any level; a control failure; a level mean at 0.90, 0.95, 0.99 or 1.0 more than 3 points from A4's value | Audit before interpretation |

**The A4 anchor check.** The levels 0.90, 0.95, 0.99 and 1.0 repeat A4 with new seeds, exact
counts and three decay values instead of eight. A difference of more than 3 points from A4's
level mean at any of these levels is an audit item, not a change of outcome.

**What A5 cannot show.** A5 holds N at 20,000, so the count and the share of counter-examples
move together. A3 found that the count decides on A2's task; A5 does not test that on images. One
dataset, one architecture, one optimizer, as A4.

### Run rules (from the A4 run)

- **No partial results.** The wrapper and the operator compute no test metric from partial rows
  and send none to any person until the scored run ends. An aborted run is re-run in full from
  the same run commit. A4 audit item 4 is the reason.
- The full run fits inside the 2-hour limit of the Modal approval at 5 GPUs (see "Compute").

## Design choices (proposed; Mike to confirm)

1. The ten levels above. The new levels are 0.96, 0.97 and 0.98 (Mike's request) and 0.995,
   0.998 and 0.999.
2. Exact counter-example counts with nested counter-example sets, instead of A4's random draw.
3. Three decay values: 0, 1e-2 and 1.
4. The paired-seed bootstrap as the primary interval.
5. The region rule above, with the 0.60 step share and the 3-point FLAT mark.
6. New seeds 400-409.
7. Runner and compute as A4: Modal T4, Kolmogorov's wrapper, Yes Man as the operator.

## Compute

- Runs: 300 main, 30 negative-control, 30 positive-control = 360 GPU runs, plus 100 baseline
  runs on CPU.
- Measured time in A4: 23-37 s per run on a T4, and 4,915 s of wall time for 560 runs at
  5 GPUs. Projection for A5: about 53 minutes at 5 GPUs, about 2 USD. The clean copy costs the
  same again.
- Approval: ledger entry INFRA-0015 covers `modal run shortcut_reliance/a5_modal.py` from a
  clean export at a run commit, at most 15 USD and 2 hours per invocation. Mike gives the
  go-ahead for the scored run and the clean copy in his own chat with Yes Man.

## Run record (proposed)

- Author (design and science code): Claude Code
- Runner: Kolmogorov (Modal wrapper); operator of the Modal account: Yes Man
- Independent checker for gates 3-5: Kolmogorov (GPT-6 Astra, a different model family from
  the author)
- Code path: `shortcut_reliance/a5_agreement_curve.py` (reuses the A4 data loader and CNN)
- Output: `shortcut_reliance/results/A5_agreement_curve_scored.json`
- Seeds: scored 400-409; pilot 4000, 4001; bootstrap seed 12345; permutation seed 54321;
  counter-example ordering seed = run seed + 30,000
- Environment pin: `requirements_A.lock`
