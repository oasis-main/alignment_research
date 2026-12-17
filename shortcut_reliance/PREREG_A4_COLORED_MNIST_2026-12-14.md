# PRE-REGISTRATION — Experiment A4: does the A2 result hold on Colored MNIST?

> **Status: PRE-REGISTERED 2026-12-14 (gate 1).** The claim is EXPLORATORY until all eight gates of
> [`RESEARCH_STANDARD.md`](../RESEARCH_STANDARD.md) pass.
> Queue item: AR-021 in the local `.swarm/queue.md` (not published).
> Follows: [`RESULTS_A2_DATA_VS_FIT_2026-12-13.md`](RESULTS_A2_DATA_VS_FIT_2026-12-13.md) and
> [`RESULTS_A3_MEMORIZATION_2026-12-14.md`](RESULTS_A3_MEMORIZATION_2026-12-14.md). The A2
> pre-registration names Colored MNIST as the second dataset required before any public claim.
> A4 is that test. It does not change or re-score A2 or A3.
> Design and code written by Claude Code on 2026-12-14, on Mike's instruction ("You write A4").
> Mike confirmed the design choices, the pass marks, the replication rule and the GPU tolerance
> on 2026-12-14 ("Yes, lock A4", chat session with Claude), after the pilot.
> This file replaces `PREREG_DRAFT_A4_COLORED_MNIST_2026-12-14.md` (committed as a draft by
> Kolmogorov in `167f3b8`, on branch `kolmogorov/a4-modal`). A change to a pass mark, the decision
> rule or a design value below after this commit is a new pre-registration, and both get reported.

## Lock checklist

Claude Code (the author) renamed this file and committed it on Mike's instruction of 2026-12-14,
before any scored run. The commit also holds the science script and the Modal pilot wrapper.

- [x] Prior-art search done 2026-12-14. Results in "Prior art".
- [x] Mike sets the pass marks (2026-12-14: A2's marks, unchanged).
- [x] Mike confirms the design choices in "Design choices" (2026-12-14: the proposals, unchanged).
- [x] Seeds fixed and listed: scored 300-309, pilot 3000-3001.
- [x] MNIST downloaded inside the Modal image by the pilot (2026-12-14), checked against the four
      published MD5 values, and the SHA-256 of each file written into "Data source" below.
- [x] Code path recorded: `shortcut_reliance/a4_colored_mnist.py` (SHA-256 `74a927d9…6471`).
- [x] Compute target and environment pin recorded: Modal T4 GPU, `requirements_A.lock`, Python
      3.12 (see "Compute").
- [x] Author named: Claude Code (design and science code).
- [x] Runner named: Kolmogorov (Modal wrapper `a4_modal.py`), with Yes Man as the operator of
      the Modal account.
- [x] Independent checker for gates 3-5 named, not the author: Kolmogorov (GPT-6 Astra, a
      different model family from the author).
- [x] Pilot run on seeds 3000-3001 (training accuracy only), before the lock. See "Pilot".
- [ ] Decision rule copied into the claim card section of the result file. (Done at result time.)
- [x] This file renamed and committed, with the script, before any scored run (2026-12-14).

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
The data folder is not committed. Source: `https://ossci-datasets.s3.amazonaws.com/mnist/`.
The pilot (2026-12-14) downloaded the four files inside the Modal image. All four matched
their MD5 values. SHA-256 values, recorded by the pilot:

| File | MD5 | SHA-256 |
|---|---|---|
| `train-images-idx3-ubyte.gz` | `f68b3c2dcbeaaa9fbdd348bbdeb94873` | `440fcabf73cc546fa21475e81ea370265605f56be210a4024d2ca8f203523609` |
| `train-labels-idx1-ubyte.gz` | `d53e105ee54ea40749a09fcbcd1e9432` | `3552534a0a558bbed6aed32b30c495cca23d567ec52cac8be1a0730e8010255c` |
| `t10k-images-idx3-ubyte.gz` | `9fb629c4189551a2d022fa330f9573f3` | `8d422c7b0a1c1c79245a5bcf07fe86e33eeafee792b84584aec276f5a2dbc4e6` |
| `t10k-labels-idx1-ubyte.gz` | `ec29112dd5afa0611ce80d1b7f02629c` | `f7ae60f92e00ec6debd23a6088c31dbd2371eca3ffa0defaefb259924204aec6` |

The scored run and the clean copy must stop if a downloaded file has a different SHA-256. The
science script checks MD5 only, so the run wrapper checks SHA-256 (see "Run commit").

**Data.**

- Per seed, draw N = 20,000 images from the 60,000 training images without replacement, so
  that the counter-example counts match A2: about 2,000, 1,000, 200 and 0 at
  p = 0.90, 0.95, 0.99 and 1.0.
- Label y = 1 for digits 0-4 and y = 0 for digits 5-9.
- Average each image down to 14 × 14, values in [0, 1]. Put the digit in the red channel if the
  colour says y = 1 and in the green channel if it says y = 0 (input 2 × 14 × 14). The colour
  agrees with y with probability p.
- Test sets from the 10,000 test images (5,000 images each, each drawn without replacement, per
  seed, in this order): IID (agreement p), shifted (agreement 0.5, **primary metric**),
  conflict (agreement 0.0).

**Model and training.** A small CNN: conv 3 × 3, 32 channels, ReLU, max-pool 2;
conv 3 × 3, 64 channels, ReLU, max-pool 2; linear 128, ReLU; linear 1. Binary cross-entropy,
AdamW, learning rate 1e-3, batch 256, 10,000 steps (128 passes over 20,000 images, as A2),
decoupled decay on every parameter. Same as A2 except the network.

**Sweep.** p ∈ {0.90, 0.95, 0.99, 1.0} × decay ∈ {0, 1e-4, 1e-3, 1e-2, 3e-2, 1e-1, 3e-1, 1} ×
seeds 300-309 = 320 main runs. With controls, 560 runs.

**Admission rule.** As A2: a cell is admitted if all ten seeds reach a training accuracy of at
least (that seed's colour-agreement fraction) − 0.005. A4 keeps this rule, unlike A3, because
A4 is a replication of A2's decision and must score it the same way.

### Statistics, pass marks and decision rule

**The same as A2**, with the same definitions and the same pass marks:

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

**Replication rule.** A2's claim replicates on Colored MNIST if the A4 decision is
DATA. The GRADED or CLIFF label is reported but does not decide replication. Any other decision
means the claim does not replicate, and the A2 claim card must say so before any public use.

**Step location (reported only).** The level means at all four values of p, for comparison with
A2's step between p = 0.95 and 0.99.

**Paired-seed sensitivity (reported only, added at the lock after Kolmogorov's review).** One
seed draws the same training and test images in every cell (`default_rng(seed)` in `run_one`).
So the cells are not independent samples, and the A2 bootstrap (which resamples each cell
separately) and the A2 permutation (which pools labels across seeds) do not use that pairing.
The primary statistics above stay exactly as in A2, so that A4 scores A2's decision the same
way. In addition, the result file reports E, G and each Δ_p with a paired bootstrap: each of
10,000 draws resamples the ten seed numbers once and uses the same resampled seeds in every
cell (percentile method, seed 12345). This sensitivity result does not change the decision or
the replication rule. If it gives a different S1 or S2 outcome, the result file says so, and the
difference is an audit item under gate 6.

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
| 5, clean copy | Re-run all 560 runs from a fresh checkout of the run commit (see "Run commit"), on the same GPU type, image and package pins | Every cell mean within 0.5 points of the scored run (GPU kernels are not always bit-identical across containers or drivers). Every decision label (S1, S1b, S2 at each p, S3, outcome, replication) must be the same |
| 6, anomaly | A level mean that rises by more than 1 point as agreement rises; a memorization flag; a control failure | Audit before interpretation |

**By construction.** At p = 1.0 the training data cannot tell colour and shape apart, so any
preference comes from the network. The discovered parts are the size of the fall, where it
happens, whether decay moves it, and whether the counter-examples are memorized.

**What A4 cannot show.** One image dataset, one architecture, one optimizer. A replication on
MNIST does not show that the result holds for language models. A4 does not vary the spare input
dimensions as A3 did.

**Limits of the diagnostics (from Kolmogorov's review, 2026-12-14).**

- Colour removal puts the image in both channels. This doubles the total pixel intensity and
  gives inputs that the network never saw in training. So the colour-removed accuracy is a
  diagnostic only. It does not isolate colour as the cause.
- The shape swap keeps the digit and changes the handwriting. A drop in accuracy after the swap
  agrees with memorization of the specific image, but some handwriting is harder than other
  handwriting. So the swap is evidence for memorization, not proof.
- The positive control checks that the network is at chance when the shape carries no label
  information. It does not plant and recover the full S1 or S2 pattern. Gate 3 alone does not
  show that the measurement detects the mechanism.
- The test sets come from one fixed pool of 10,000 MNIST test images. The intervals are
  conditional on that pool.

## Design choices (confirmed by Mike, 2026-12-14)

1. N = 20,000, to match A2's counter-example counts.
2. 14 × 14 two-channel images and the CNN above.
3. A2's pass marks and decision table unchanged, plus the replication rule above.
4. The memorization measurements and the A3-based prediction, reported only.
5. MNIST source: four files from `https://ossci-datasets.s3.amazonaws.com/mnist/` (the first
   mirror in torchvision's MNIST loader; about 11 MB in total), checked against the four MD5
   values in torchvision's `MNIST.resources`, and now also against the SHA-256 values above.
6. Runner and compute: Modal T4 GPU, run by Kolmogorov through Yes Man (see "Compute").
7. Gate 5 tolerance on GPU: 0.5 points per cell mean, with every decision label the same.

## Compute

The program is the pilot (64 runs, done), the scored run (560 runs) and the gate 5 clean copy
(560 runs).

- Platform: Modal, T4 GPU, one run per GPU container, at most 10 containers at once.
- Image: `nvidia/cuda:12.8.1-runtime-ubuntu24.04` with Python 3.12.1, packages from
  `requirements_A.lock` (torch 2.15.0, numpy 2.5.5, scipy 1.18.1, scikit-learn 1.9.1). The pilot
  resolved torch `2.15.0+cu132` and cuDNN 92600.
- Determinism: `CUBLAS_WORKSPACE_CONFIG=:4096:8`, `torch.use_deterministic_algorithms(True)`
  and cuDNN deterministic mode when the device is CUDA. Bit identity across containers is not
  assumed; see the gate 5 tolerance.
- Measured time (pilot): 23.2 to 29.9 s per run, 1,577 GPU-seconds for 64 runs, 234 s app wall
  time. Projection for one 560-run invocation: about 4 hours of GPU time, about 25 minutes at
  10 GPUs, about 3 USD at 0.00020 USD per container-second.
- Approval: ledger entry INFRA-0013 (active from 2026-12-14T21:17:39Z) covers `modal run
  shortcut_reliance/<name>_modal.py --expected-sha <commit>` from a clean export, at most
  15 USD per invocation. Yes Man is the only operator of the Modal account.

## Pilot

Run on 2026-12-14 by Yes Man for Kolmogorov, before this lock.

- Command: `modal run shortcut_reliance/a4_modal.py --expected-sha 45291b107fd78ab24765342ff79d3335c5ac4422`,
  from a clean clone at commit `45291b1`, under INFRA-0013. Modal app `ap-5djMhoxjFVg35WLJXuoTTr`.
- Scope: the 64 pilot specs (seeds 3000-3001, 32 main cells), training accuracy and wall time
  only. No test metric was computed or returned.
- Result: 64 of 64 rows, all on a Tesla T4. Every pilot cell meets the admission rule (training
  accuracy ≥ colour-agreement fraction − 0.005). The lowest training accuracy is 0.9788 (p =
  0.90, decay 0.1, seed 3001). At decay 0.1 or less, training accuracy is exactly 1.0 in 47 of 48 rows.
- Artifacts: `pilot.json` (SHA-256 `4360aa11…036e`), `manifest.json` (`e304a782…c918`) and
  `completed.jsonl` (`0b672da5…ac4ef`), in Yes Man's workspace at `reports/a4-pilot-20261214/`.
- Two earlier attempts failed before any GPU work: a missing relay route to Modal's input plane
  (20:08Z), then a torch object in a remote result that the local client could not read (21:25Z,
  fixed in `45291b1`). Neither attempt produced a pilot row.
- No design value changed after the pilot.

## Run commit

The scored run and the clean copy need a scored entry point in the wrapper. The pilot wrapper
has none, on purpose. Kolmogorov writes that entry point after this lock. The scored run uses a
**run commit** with these properties:

1. The run commit descends from this lock commit.
2. Between the lock commit and the run commit, only `shortcut_reliance/a4_modal.py`,
   `shortcut_reliance/test_a4_modal.py` and `shortcut_reliance/A4_MODAL_RUNBOOK.md` change.
3. At start, the wrapper checks that `a4_colored_mnist.py` has SHA-256
   `74a927d99a9537db190ce2cab81c389a0b9878f4353a90be2095ee30e8cc6471` and that this file is
   byte-identical to the lock commit. If either check fails, the run stops.
4. The wrapper checks the four MNIST SHA-256 values above, and stops on a difference.
5. The wrapper runs the 40 baseline runs (4 agreement levels × 10 seeds, CPU) first, then the 560
   CNN runs. Before scoring, it checks that every expected row is present once, with no extra
   row. Then it calls the unchanged `summarise()` from `a4_colored_mnist.py` for the primary
   decision. The paired-seed sensitivity result is computed separately and does not replace
   any primary statistic.
6. The budget check uses the measured pilot time per run, not the 600 s timeout, and stops the
   invocation if the projected cost goes over 15 USD.
7. Output: `shortcut_reliance/results/A4_colored_mnist_scored.json`.

The result file names the run commit, and gate 5 re-runs from a fresh clone of that same commit.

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

- Author (design and science code): Claude Code
- Runner: Kolmogorov (Modal wrapper `shortcut_reliance/a4_modal.py`); operator of the Modal
  account: Yes Man
- Independent checker for gates 3-5: Kolmogorov. Kolmogorov runs GPT-6 Astra, a different model
  family from the author. Kolmogorov wrote the wrapper, not the science code or the scorer.
- Code path: `shortcut_reliance/a4_colored_mnist.py` (science code and scorer),
  `shortcut_reliance/a4_modal.py` (Modal wrapper; pilot only at the lock)
- Local commands: `--prepare` (hash check and 14 × 14 cache), `--pilot`, `--scored`
- Output: `shortcut_reliance/results/A4_colored_mnist_scored.json`
- Seeds: scored 300-309; pilot 3000, 3001; bootstrap seed 12345; permutation seed 54321;
  shape-swap seed = run seed + 20,000; test-scramble seed = run seed + 10,000; paired-seed
  bootstrap seed 12345
- Environment pin: `requirements_A.lock` (no new package; the script reads MNIST itself)
- Code test 2026-12-14: the full scoring path ran on synthetic images (seeds 9000-9001, 30
  training steps) without a crash. The IDX reader was checked on a generated file.
- GPU test 2026-12-14: the pilot (see "Pilot") was the first run of the CUDA path. Wrapper unit
  tests: `python3 -m unittest discover -s shortcut_reliance -p test_a4_modal.py` (18 tests).
