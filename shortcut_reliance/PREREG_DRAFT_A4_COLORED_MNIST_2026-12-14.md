# PRE-REGISTRATION DRAFT — Experiment A4: does the A2 result hold on Colored MNIST?

> **Status: DRAFT, NOT A PRE-REGISTRATION.** Gate 1 of
> [`RESEARCH_STANDARD.md`](../RESEARCH_STANDARD.md) is not passed. Claim is EXPLORATORY.
> Queue item: AR-021 in the local `.swarm/queue.md` (not published).
> Follows: [`RESULTS_A2_DATA_VS_FIT_2026-12-13.md`](RESULTS_A2_DATA_VS_FIT_2026-12-13.md) and
> [`RESULTS_A3_MEMORIZATION_2026-12-14.md`](RESULTS_A3_MEMORIZATION_2026-12-14.md). The A2
> pre-registration names Colored MNIST as the second dataset required before any public claim.
> A4 is that test. It does not change or re-score A2 or A3.
> Design and code written by Claude Code on 2026-12-14, on Mike's instruction ("You write A4").
> Values marked "(to confirm)" need Mike. The code exists and passed a test on synthetic
> images. MNIST is not downloaded. Nothing has been run on MNIST.

## Lock checklist

- [x] Prior-art search done 2026-12-14. Results in "Prior art".
- [ ] Mike confirms the pass marks: A2's marks, unchanged (to confirm).
- [ ] Mike confirms the design choices in "Design choices to confirm".
- [x] Seeds fixed and listed: scored 300-309, pilot 3000-3001.
- [ ] MNIST downloaded (needs Mike's approval), checked against the published MD5 values, and
      the SHA-256 of each of the four files written into "Data source" below.
- [x] Code path recorded: `shortcut_reliance/a4_colored_mnist.py`.
- [ ] Compute target and environment pin recorded (to confirm; see "Compute").
- [x] Author named: Claude Code (design and code).
- [ ] Runner named (to confirm: Claude Code on Mike's Mac, or Kolmogorov).
- [ ] Independent checker for gates 3-5 named, not the author (proposal: Kolmogorov).
- [ ] Pilot run on seeds 3000-3001 (training accuracy only), before the lock.
- [ ] Decision rule copied into the claim card section of the result file. (Done at result time.)
- [ ] This file renamed and committed, with the script, before any scored run.

## The experiment in plain words

A2 used a made-up task with 20 numbers. A4 asks the A2 question on images. Each image is a
handwritten digit. The label is "digit 0-4" or "digit 5-9". The easy clue is the colour of the
digit: red or green. In training, the colour agrees with the label in 90%, 95%, 99% or 100% of
images. The hard clue is the shape of the digit, which always decides the label. We vary the
colour agreement and the weight decay, then test on images where the colour is a coin flip.

**Why we are running it.** A2's result could be a property of the made-up task. Its true feature
is a one-dimensional band pattern, and its irrelevant inputs are 18 random columns. Real images
have a true feature that a network must work to learn, and no separate random columns. If the
same pattern appears on images, the result is a property of how networks treat shortcuts, not of
one task. This is the second dataset that the A2 pre-registration requires before any public
claim.

**What A3 adds.** A3 showed that in A2's task, the failure at 99% agreement is memorization:
the network files each of the 200 counter-examples away as a special case, using the random
columns, and it needs both few counter-examples and spare input dimensions to do so. An image
has 392 input values here, and the details of each person's handwriting make every image
unique. So A3 predicts that the network can memorize counter-examples on images too. A4 measures
this directly, and reports the prediction without letting it change the decision.

**What it follows.** Arjovsky, Bottou, Gulrajani & Lopez-Paz 2019 (Invariant Risk Minimization,
arXiv 1907.02893) introduced Colored MNIST. In their version the shape label has 25% noise, so
colour predicts the label better than shape. A4 uses no label noise, so shape always decides the
label and colour is the simpler of two sufficient features, as in A2 and in Shah et al. 2020.

## Design

**Data source.** The four original MNIST files (`train-images-idx3-ubyte.gz`,
`train-labels-idx1-ubyte.gz`, `t10k-images-idx3-ubyte.gz`, `t10k-labels-idx1-ubyte.gz`), read by
the script without torchvision. `--prepare` checks each file against the MD5 value published
with torchvision's MNIST loader, and writes the SHA-256 values to `data/mnist/hashes.json`.
SHA-256 values: to be written here at download, before the lock. The data folder is not
committed.

**Data.**

- Per seed, draw N = 20,000 images from the 60,000 training images without replacement (to
  confirm), so that the counter-example counts match A2: about 2,000, 1,000, 200 and 0 at
  p = 0.90, 0.95, 0.99 and 1.0.
- Label y = 1 for digits 0-4 and y = 0 for digits 5-9.
- Average each image down to 14 × 14, values in [0, 1]. Put the digit in the red channel if the
  colour says y = 1 and in the green channel if it says y = 0 (input 2 × 14 × 14). The colour
  agrees with y with probability p.
- Test sets from the 10,000 test images (5,000 images each, each drawn without replacement, per
  seed, in this order): IID (agreement p), shifted (agreement 0.5, **primary metric**),
  conflict (agreement 0.0).

**Model and training.** A small CNN (to confirm): conv 3 × 3, 32 channels, ReLU, max-pool 2;
conv 3 × 3, 64 channels, ReLU, max-pool 2; linear 128, ReLU; linear 1. Binary cross-entropy,
AdamW, learning rate 1e-3, batch 256, 10,000 steps (128 passes over 20,000 images, as A2),
decoupled decay on every parameter. Same as A2 except the network.

**Sweep.** p ∈ {0.90, 0.95, 0.99, 1.0} × decay ∈ {0, 1e-4, 1e-3, 1e-2, 3e-2, 1e-1, 3e-1, 1} ×
seeds 300-309 = 320 main runs. With controls, 560 runs.

**Admission rule.** As A2: a cell is admitted if all ten seeds reach a training accuracy of at
least (that seed's colour-agreement fraction) − 0.005. A4 keeps this rule, unlike A3, because
A4 is a replication of A2's decision and must score it the same way.

### Statistics, pass marks and decision rule

**The same as A2**, with the same definitions and the same pass marks (to confirm):

| # | Statistic | Pass mark |
|---|---|---|
| S1 | Agreement effect E: level mean shifted accuracy at p = 0.90 minus p = 1.0 | E ≥ 10 points, lower end of the 95% interval ≥ 5 points |
| S1b | Graded statistic G: level mean at p = 0.90 minus p = 0.99 | GRADED if G ≥ 3 points and the lower end > 0; else CLIFF |
| S2 | Decay range Δ_p at each p ≤ 0.99 | "Decay matters" if Δ_p ≥ 3 points AND Δ_p > N_p (95th percentile of 10,000 decay-label permutations) |
| S3 | Decay range at p = 1.0 | As S2 |
| S4 | Spearman ρ between decay and shifted accuracy at p = 1.0 | Reported only |

| Condition | Outcome |
|---|---|
| Any level has fewer than two admitted decay values | **NOT SCORABLE** |
| S2 yes at any p ≤ 0.99 | **FIT MATTERS** |
| S1 passes, S2 no, S3 yes | **DATA + TIE-BREAKER** |
| S1 passes, S2 no, S3 no | **DATA** |
| S1 fails, S2 no | **NO SIMPLICITY BIAS HERE** |

When S1 passes, the outcome carries GRADED or CLIFF. Bootstrap: 10,000 seed resamples per cell,
percentile method, seed 12345. Permutation seed 54321.

**Replication rule (to confirm).** A2's claim replicates on Colored MNIST if the A4 decision is
DATA. The GRADED or CLIFF label is reported but does not decide replication. Any other decision
means the claim does not replicate, and the A2 claim card must say so before any public use.

**Step location (reported only).** The level means at all four values of p, for comparison with
A2's step between p = 0.95 and 0.99.

### Memorization measurements (from A3)

| Name | Definition |
|---|---|
| `conf_train_acc` | Training accuracy on the counter-examples (colour disagrees with y) |
| `conf_train_acc_shape_swap` | Each training counter-example gets the image of a different agreeing training image of the same digit, and keeps its own colour. A network that learned shape gets it right; a network that memorized the specific image does not |
| `conflict_acc` | Accuracy on a fresh test set where the colour is always wrong |

The A3 lesson on scrambles is applied: A3 found that shuffling the true feature across training
rows cannot tell memorization from learning. The shape swap above keeps the true feature (same
digit) and changes only the per-image detail, which is the A3 noise shuffle's role.

**A3-based prediction (reported only, no effect on the decision or replication).**

- P1: at p = 0.99, decay 0, the network memorizes: mean `conf_train_acc` ≥ 0.90, mean
  `conflict_acc` ≤ 0.10 and mean `conf_train_acc_shape_swap` ≤ 0.20.
- P2: at p = 0.90, decay 0, the network learns shape: mean `conflict_acc` ≥ 0.80.
- The memorization signature (all three P1 parts) is reported for every cell with p < 1.0.

### Gates

| Gate | Check | Pass rule |
|---|---|---|
| 2, score dependence | Per cell: the memorization measurements above; shifted accuracy with colour removed (the image in both channels); IID accuracy with digit shapes shuffled across images (colour and label kept) | Reported. **Memorization flag** (p < 1.0): mean `conf_train_acc` ≥ 0.90 and mean `conflict_acc` ≤ 0.10. A flagged cell is an audit trigger |
| 3, negative control | Colour agreement 0.5 in training, all 8 decay values. Admission rule not applied | Range of cell-mean shifted accuracy < 1 point |
| 3, positive control | Labels drawn independently of the digit (shape carries no label information), p = 0.95 and 1.0, all 8 decay values. Admission rule not applied | Mean shifted accuracy in [0.45, 0.55] in every cell |
| 4, dumbest baseline | (a) Colour only: predict y from the colour. (b) Logistic regression on the 392 raw input values, C = 1 | Report CNN minus each baseline per cell |
| 5, clean copy | Re-run from a fresh checkout of the pre-registration commit, in the same environment | Tolerance 0 on CPU. If the run uses a GPU: 0.5 points per cell mean (to confirm), because GPU kernels are not always deterministic |
| 6, anomaly | A level mean that rises by more than 1 point as agreement rises; a memorization flag; a control failure | Audit before interpretation |

**By construction.** At p = 1.0 the training data cannot tell colour and shape apart, so any
preference comes from the network. The discovered parts are the size of the fall, where it
happens, whether decay moves it, and whether the counter-examples are memorized.

**What A4 cannot show.** One image dataset, one architecture, one optimizer. A replication on
MNIST does not show that the result holds for language models. A4 does not vary the spare input
dimensions as A3 did.

## Design choices to confirm (Mike)

1. N = 20,000 to match A2's counter-example counts, or the full 60,000 MNIST training images.
2. 14 × 14 two-channel images and the CNN above.
3. A2's pass marks and decision table unchanged, plus the replication rule above.
4. The memorization measurements and the A3-based prediction, reported only.
5. MNIST download: four files from `https://ossci-datasets.s3.amazonaws.com/mnist/` (the first
   mirror in torchvision's MNIST loader; about 11 MB in total), checked against the four MD5
   values in torchvision's `MNIST.resources` (confirmed by web search 2026-12-14).
6. Runner and compute (see "Compute").

## Compute

Measured on Mike's Mac on 2026-12-14 with synthetic images of the same size: about 10 s per 300
training steps on one CPU thread, so about 5 to 6 minutes per run. The full program is the pilot
(64 runs), the scored run (560) and the gate 5 clean copy (560): 1,184 runs.

| Option | Wall time | Estimated cost | Gate 5 tolerance |
|---|---|---|---|
| Mac CPU, 10 workers | about 11 hours for all three | 0 | 0 |
| Modal GPU (T4), by Kolmogorov through Yes Man | under 1 hour at 10 GPUs | about 3 to 10 USD | 0.5 points per cell mean (to confirm); cudnn deterministic mode is on |
| Modal CPU containers | about 1 hour at 100 containers | about 5 to 12 USD | 0 |

GPU estimate: 15 to 40 s per run on a T4 (this small network is limited by kernel launches),
at the Modal list price of 0.000150 USD per T4-second plus about 0.000022 USD per second for 1
CPU core and 4 GiB. The mikehlee workspace has 30 USD of free compute per month on the Starter
plan. The GPU path (`--device cuda`) is not tested on a GPU; the Modal pilot is its first test.

**Proposed route (Mike, 2026-12-14): Kolmogorov runs A4 with Yes Man on Modal.** Kolmogorov
writes `shortcut_reliance/a4_modal.py`, a Modal app that downloads MNIST inside the container,
runs `--prepare`, maps `run_one` over `build_specs(...)` on T4 GPUs, and calls `summarise`. Yes
Man runs it from a clean export of the pinned commit under ledger entry INFRA-0012 (proposed
2026-12-14; Mike confirms with `claw-approvals confirm INFRA-0012`).

## Prior art

Search done 2026-12-14 (web search). No paper found that ties memorization of the
counter-examples to shortcut use on Colored MNIST across an agreement sweep.

- Arjovsky et al. 2019, arXiv 1907.02893: Colored MNIST, with 25% label noise.
- Shah et al. 2020, arXiv 2006.07710: simplicity bias with both features fully predictive.
- Kirichenko, Izmailov & Wilson, ICLR 2023, arXiv 2204.02937: spurious-correlation strength at
  95%, 99% and 100% on Colored MNIST. They report that below 100% the network still learns a
  good representation of the core feature, even when its output uses the spurious one. A4
  measures the output, not the representation.
- Yang et al., AISTATS 2024, *Identifying Spurious Biases Early in Training through the Lens of
  Simplicity*: Colored MNIST at 99.5% agreement, no label noise; plain training relies on colour.
- arXiv 2605.02658, *Deciphering Shortcut Learning from an Evolutionary Game Theory
  Perspective*: binary Colored MNIST at 90% without label noise. Colour is learned first and
  shape later; added Gaussian input noise makes shortcut use worse. That agrees with A3, where
  spare noise dimensions enabled memorization.
- Bayat et al., ICLR 2025, arXiv 2412.07684: memorization of the minority through
  example-specific noise (the A3 mechanism).
- Khanh & Hoa 2026, arXiv 2603.07323: Coloured CIFAR-10, one-factor sweeps of weight decay and
  correlation.
- Nagarajan, Andreassen & Neyshabur 2021: why networks use a spurious feature even when the true
  one is fully predictive.

## Run record

- Author (design and code): Claude Code
- Runner: Kolmogorov with Yes Man on Modal (proposed; see "Compute")
- Independent checker for gates 3-5: Kolmogorov (proposal). Kolmogorov runs GPT-6 Astra, a
  different model family from the author. Because Claude Code wrote the code, Kolmogorov is the
  independent checker in either case.
- Code path: `shortcut_reliance/a4_colored_mnist.py`
- Commands: `--prepare` (hash check and 14 × 14 cache), `--pilot`, `--scored`
- Output: `shortcut_reliance/results/A4_colored_mnist_scored.json`
- Seeds: scored 300-309; pilot 3000, 3001; bootstrap seed 12345; permutation seed 54321;
  shape-swap seed = run seed + 20,000; test-scramble seed = run seed + 10,000
- Environment pin: `requirements_A.lock` (no new package; the script reads MNIST itself)
- Code test 2026-12-14: the full scoring path ran on synthetic images (seeds 9000-9001, 30
  training steps) without a crash. The IDX reader was checked on a generated file. No MNIST data
  was used.
