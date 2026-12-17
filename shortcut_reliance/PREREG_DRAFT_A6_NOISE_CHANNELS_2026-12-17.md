# PRE-REGISTRATION DRAFT — Experiment A6: do noise channels make the network memorize on images?

> **Status: DRAFT 2026-12-17. Not locked.** Nothing in this file is a commitment until Mike
> confirms the design choices and the pass marks, and the file is renamed to `PREREG_A6_…` and
> committed with its science code, before any scored run (gate 1 of
> [`RESEARCH_STANDARD.md`](../RESEARCH_STANDARD.md)).
> Queue item: AR-024 in the local `.swarm/queue.md` (not published).
> Follows: [`RESULTS_A3_MEMORIZATION_2026-12-14.md`](RESULTS_A3_MEMORIZATION_2026-12-14.md) and
> [`RESULTS_A4_COLORED_MNIST_2026-12-16.md`](RESULTS_A4_COLORED_MNIST_2026-12-16.md).
> A6 does not change or re-score A3 or A4.
> Design written by Claude Code on 2026-12-17.

## Lock checklist

- [ ] Prior-art search (start from Bayat et al. 2025, arXiv 2412.07684, and the A4 list).
- [ ] Mike sets the pass marks (proposals below).
- [ ] Mike confirms the design choices in "Design choices".
- [x] Seeds fixed and listed: scored 600-609, pilot 6000-6001.
- [ ] Science code written (`shortcut_reliance/a6_noise_channels.py`), tested on synthetic
      images, and its SHA-256 recorded here.
- [ ] Modal wrapper written (`shortcut_reliance/a6_modal.py`), with unit tests.
- [ ] Pilot run on seeds 6000-6001 (training accuracy and wall time only).
- [ ] Decision rule copied into the claim card section of the result file. (Done at result time.)
- [ ] This file renamed to `PREREG_A6_NOISE_CHANNELS_<date>.md` and committed, with the code,
      before any scored run.

## The experiment in plain words

A3 and A4 disagree about what a network does with a few counter-examples.

- On A2's made-up task (A3), the network memorized the 200 counter-examples. It used 18 columns
  of random numbers as a unique address for each one, and learned no true clue from them.
- On images (A4), the network fit the 200 counter-examples, but 62% of them stayed right after
  the handwriting was swapped. The network learned part of the shape from them.

The difference could come from the spare random dimensions. A3's task had them; A4's images do
not. A6 adds them to the images. Each training image gets M extra channels of random numbers
(M = 0, 1, 2 or 4), fixed for that image. Then A6 asks whether the network starts to memorize
the counter-examples through the noise, as on A3's task.

**Why we are running it.** If noise channels switch the network from "learn part of the shape"
to "memorize through the noise", then A3's mechanism is general, and A4's partial shape learning
comes from the lack of spare dimensions in clean images. That matters in practice: real inputs
often carry example-specific detail that is unrelated to the label. If the noise channels do not
change the result, then images resist memorization for another reason, for example the CNN's
built-in preference for local shapes.

## Design

**Data.** As A4 (MNIST, binary label, 14 × 14, red or green channel, N = 20,000, test sets of
5,000), with two changes:

- **Exact counter-example counts,** as in A5: K = round((1 − p) × 20,000) training rows get the
  wrong colour, chosen from one random ordering per seed.
- **Noise channels.** Each training row gets M extra channels of 14 × 14 values drawn from
  Uniform[0, 1], fixed for that row. The noise comes from a separate generator (run seed +
  40,000), so the images, labels and colours of a seed are the same at every M. Each test row
  gets fresh noise from the generator run seed + 50,000.

**Model and training.** A4's CNN, with 2 + M input channels in the first convolution. No other
change. Optimizer, learning rate, batch size and 10,000 steps as A4.

**Sweep.** p ∈ {0.90, 0.99} × M ∈ {0, 1, 2, 4} × decay ∈ {0, 1e-2} × seeds 600-609 =
160 main runs.

**Admission rule.** As A4.

**Measurements per run (new ones in bold).**

| Name | Definition | Memorization through noise predicts |
|---|---|---|
| `conf_train_acc` | Training accuracy on the counter-examples | High |
| **`conf_train_acc_noise_shuffle`** | Counter-examples with the noise channels permuted across all training rows; image and colour kept (A3's test) | Low |
| `conf_train_acc_shape_swap` | Counter-examples with the image of a different agreeing training row of the same digit; own colour and own noise kept (A4's test) | High (the memorized address is kept) |
| **`agree_train_acc_noise_shuffle`** | Agreeing training rows after the same noise permutation | High (validity check) |
| `conflict_acc` | Fresh test set, colour always wrong, fresh noise | Low |
| `shifted_acc` | Fresh test set, colour a coin flip, fresh noise | Near 0.5 |

The two swaps separate three accounts of the fit. Shape learning keeps both high. Memorization of
the image detail (A4) gives a low shape swap and a high noise shuffle. Memorization through the
noise (A3) gives a high shape swap and a low noise shuffle.

### Statistics, pass marks and decision rule

Intervals: paired-seed bootstrap, 10,000 draws, percentile method, seed 12345 (as A5). Values
at a (p, M) point are means over the admitted decay values.

| # | Statistic | Proposed pass mark |
|---|---|---|
| N1 | Noise effect D = `conflict_acc`(p 0.99, M 0) − `conflict_acc`(p 0.99, M 4) | D ≥ 10 points and lower end of the interval ≥ 5 points |
| N2 | Route R = `conf_train_acc_shape_swap` − `conf_train_acc_noise_shuffle`, at p 0.99, M 4 | "Through noise" if R ≥ 20 points and lower end > 0 |
| N3 | Dose: `conflict_acc` at p 0.99 against M = 0, 1, 2, 4 | Reported only |
| N4 | Count: N1 and N2 at p 0.90 (2,000 counter-examples) | Reported only |

| Condition | Outcome |
|---|---|
| A (p, M) point with no admitted decay value; or `agree_train_acc_noise_shuffle` < 0.95 at any main point; or a negative-control failure | **NOT SCORABLE** |
| N1 passes and N2 passes | **MEMORIZATION THROUGH NOISE ON IMAGES** (A3's mechanism transfers) |
| N1 passes and N2 fails | **NOISE HURTS, OTHER ROUTE** |
| N1 fails | **NO NOISE EFFECT** (images resist memorization for another reason) |

**Why the validity check.** The noise shuffle must not break the network by itself. The noise
in a shuffled row comes from the same distribution, so a network that ignores the noise loses
nothing on the agreeing rows. If the agreeing rows fall below 0.95 after the shuffle, the
network uses the noise on ordinary rows too, and the shuffle cannot isolate the counter-examples.

**Predictions (reported only, no effect on the outcome).**

- From A3 (Claude Code): MEMORIZATION THROUGH NOISE ON IMAGES. At p 0.99, M 4: `conflict_acc`
  ≤ 0.30 and `conf_train_acc_noise_shuffle` ≤ 0.30.
- From A3's count result: at p 0.90, M 4, `conflict_acc` ≥ 0.80. A3 found that 1,000
  counter-examples were enough to learn the true clue even with noise columns present.

### Gates

| Gate | Check | Pass rule |
|---|---|---|
| 2, score dependence | The measurements above at every (p, M) point, plus A4's colour-removed and shapes-shuffled measurements | Reported |
| 3, negative control | Colour agreement 0.5, M = 4, both decay values, ten seeds | Mean shifted accuracy ≥ 0.90 (noise channels do not stop shape learning when there is no shortcut). A failure makes the experiment NOT SCORABLE |
| 3, positive control | Labels drawn independently of the digit, p = 0.99, M = 4, both decay values | Mean shifted accuracy in [0.45, 0.55] in every cell |
| 4, dumbest baseline | (a) Colour only. (b) Logistic regression on the 392 image inputs plus the 196 × M noise inputs, C = 1 | Report CNN minus each baseline per point |
| 5, clean copy | Re-run all runs from a fresh checkout of the run commit, same GPU type and image | Every cell mean within 0.5 points; every outcome label the same |
| 6, anomaly | `conflict_acc` that rises by more than 3 points as M rises at p 0.99; a control failure; the M = 0 points more than 3 points from A4's values | Audit before interpretation |

**What A6 cannot show.** Uniform noise channels are a clean test of spare dimensions, not a
model of real image detail. A6 does not show which real-world features act as an address for
memorization. One dataset, one architecture, as A4.

### Run rules (from the A4 run)

- **No partial results.** No test metric from partial rows is computed or sent to any person
  until the scored run ends. An aborted run is re-run in full from the same run commit.
- The full run fits inside the 2-hour limit of the Modal approval at 5 GPUs.

## Design choices (proposed; Mike to confirm)

1. Noise channels of Uniform[0, 1] values, M ∈ {0, 1, 2, 4} (0 to 784 noise inputs, against 392
   image inputs). The noise is brighter on average than the digits; the negative control checks
   that shape learning survives it.
2. p ∈ {0.90, 0.99}: one level where the network learns shape in A4 and one where it partly
   memorizes.
3. Exact counter-example counts, as A5.
4. Two decay values: 0 and 1e-2.
5. A3's noise shuffle and A4's shape swap, both measured.
6. The pass marks above (10 points for N1, 20 points for N2, 0.95 validity mark).
7. New seeds 600-609. Runner and compute as A4.

## Compute

- Runs: 160 main, 20 negative-control, 20 positive-control = 200 GPU runs, plus 80 baseline runs
  on CPU.
- Projection from A4's measured times: about 30 minutes at 5 GPUs, about 1.2 USD. The extra
  input channels add a little time to the first convolution only. The clean copy costs the same
  again.
- Approval: ledger entry INFRA-0015 covers `modal run shortcut_reliance/a6_modal.py` under the
  same limits as A4. Mike gives the go-ahead for the scored run and the clean copy in his own
  chat with Yes Man.

## Run record (proposed)

- Author (design and science code): Claude Code
- Runner: Kolmogorov (Modal wrapper); operator of the Modal account: Yes Man
- Independent checker for gates 3-5: Kolmogorov (GPT-6 Astra)
- Code path: `shortcut_reliance/a6_noise_channels.py` (reuses the A4 data loader)
- Output: `shortcut_reliance/results/A6_noise_channels_scored.json`
- Seeds: scored 600-609; pilot 6000, 6001; bootstrap seed 12345; counter-example ordering seed =
  run seed + 30,000; training noise seed = run seed + 40,000; test noise seed = run seed +
  50,000; noise-shuffle seed = run seed + 60,000; shape-swap seed = run seed + 20,000 (as A4)
- Environment pin: `requirements_A.lock`
