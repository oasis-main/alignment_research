# Results — Experiment A4: does the A2 result hold on Colored MNIST? (AR-021)

Scored run 2026-12-15 on Modal T4 GPUs. Runner: Kolmogorov (GPT-6 Astra), who wrote the Modal
wrapper. Operator of the Modal account: Yes Man. Design, science code and this file: Claude Code
(Opus 5.5). Status: **all eight gates pass for the A4 claim card (2026-12-17)**, with the
gate 8 limit stated under "Gate 8". The claim's comparison with A2 rests on A2's own claim card,
where gates 7 and 8 are still open, so the shortcut-reliance thread stays EXPLORATORY for
public use until A2 closes them.

- Pre-registration: [`PREREG_A4_COLORED_MNIST_2026-12-14.md`](PREREG_A4_COLORED_MNIST_2026-12-14.md),
  lock commit `644f368`, 2026-12-14 16:56:29 -0500. The lock commit was pushed to GitHub inside
  branch `kolmogorov/a4-scored` at about 01:11Z on 2026-12-15, before the scored run that this
  file reports.
- Run commit: `a42f427` (branch `kolmogorov/a4-scored`). It descends from the lock commit and
  changes only `a4_modal.py` and `test_a4_modal.py`, as the "Run commit" rule allows. Science
  code [`a4_colored_mnist.py`](a4_colored_mnist.py) SHA-256 `74a927d9…6471` and the
  pre-registration SHA-256 `472a8a3f…48d0` are unchanged.
- Environment: Modal T4 (Tesla T4 on all 560 runs), image `im-wEoxKT5XtAQWemYp3BxlKw`, Python
  3.12.1, torch 2.15.0+cu132, numpy 2.5.5, scipy 1.18.1, scikit-learn 1.9.1. MNIST SHA-256 values
  checked against the four values pinned in the pre-registration.
- Raw output: [`results/A4_colored_mnist_scored.json`](results/A4_colored_mnist_scored.json)
  (320 main runs, 80 negative-control runs, 160 positive-control runs, 40 baseline runs; Modal
  app `ap-932xhS880X2Qo6PnSACbF1`; 4,915 s wall time at 5 GPUs).
- Clean copy (gate 5): [`results/A4_colored_mnist_clean_copy.json`](results/A4_colored_mnist_clean_copy.json)
  (Modal app `ap-HEdFEHeFUqQaIHVnju7yJb`, 5,389 s wall time).

## The experiment as a story

**The question.** A2 asked a simple question on a made-up task: when a network can use an easy
clue (a shortcut) or a harder true clue, what decides which one it uses? The answer was the
training data. When the shortcut agreed with the label 90% or 95% of the time, the network
learned the true clue. At 99% and 100%, it used the shortcut. Weight decay, the usual knob for
"simpler" solutions, made almost no difference. A3 then showed why the 99% network failed: it
memorized its 200 counter-examples one by one, through 18 columns of random numbers, instead of
learning the true clue.

A made-up task can mislead. Its true clue was a band pattern on one number, and its random
columns gave each example a unique address. A4 asks the A2 question on real images, the second
dataset that A2 requires before any public claim.

**The setup.** Each image is a handwritten digit from MNIST. The label is "digit 0-4" or "digit
5-9". The true clue is the shape of the digit, and the shape always decides the label. The easy
clue is colour: the digit is drawn in red or green, and the colour agrees with the label in 90%,
95%, 99% or 100% of the 20,000 training images. A small convolutional network learns from those
images at eight weight-decay values, with ten seeds each. Then it meets new images where the
colour is a coin flip. A network that learned shape scores near 100% on that test. A network
that learned colour scores near 50%.

**What happened.**

- At 90% agreement, the network learned shape: 95.9% on the coin-flip test. At 95%, it scored
  93.5%.
- At 99% agreement (about 200 counter-examples), it scored 80.9%. That is far above A2's 51.6% at
  the same setting. On images, 200 counter-examples were enough to teach a good part of the
  shape.
- At 100% agreement, the network used colour and nothing else. It scored 50.2% at every decay
  value, the same as a rule that reads only the colour, and it got every image wrong where the
  colour was wrong.
- Weight decay moved the result by less than 3 points at 90%, 95% and 100%. At 99% there is a
  consistent decay effect of about 3 points (2.97), under the pre-registered 3-point mark: more
  decay gave more shortcut use in 9 of 10 seeds (see audit item 1 and gate 8).
- The clean copy, a second full run from a fresh copy of the code, gave the same number for
  every one of the 560 runs.

**What A3 predicted, and what happened instead.** A3 predicted that at 99% the network would
memorize its counter-examples, as it did on the made-up task. It did fit all of them. But when we
replaced each counter-example's image with a different handwriting of the same digit, the
network still got 61% of them right, and it got 61% of brand-new counter-examples right. A
memorizing network would score near 0% on both. So the network memorized part of each
counter-example (the part tied to one person's handwriting) and learned the shape from the rest.
Images do not give the network free random dimensions: the details of handwriting are tied to
the digit's shape, so fitting an odd example also teaches some shape.

**What it means.** A2's main claim survives a change of data and network: the agreement rate of
the shortcut in training controls shortcut use, and weight decay does not reach the
pre-registered mark at any level. At 99% agreement, decay has a consistent effect of about
3 points, just under that mark; Experiment A7 tests it with 40 seeds. The details change.
On images, the network resists the shortcut longer: the large fall comes between 99% and 100%,
not between 95% and 99%. The A3 mechanism (pure memorization through spare dimensions) is the
extreme case, not the general rule. When the counter-examples carry the true clue, the network
learns some of it from even a few hundred of them.

## Decision: DATA, GRADED — A2 replicates

The pre-registered decision rule gives **DATA** with the label **GRADED**. Under the replication
rule (A2 replicates only if the A4 decision is DATA), **A2's claim replicates on Colored MNIST**.

| # | Statistic | Pass mark | A4 result | A2 result | Outcome |
|---|---|---|---|---|---|
| S1 | Agreement effect E: level mean at p = 0.90 minus p = 1.0 | ≥ 10 points, CI low ≥ 5 | **45.7 points**, CI [45.5, 45.8] | 49.4 points | Pass |
| S1b | Graded statistic G: level mean at p = 0.90 minus p = 0.99 | ≥ 3 points, CI low > 0 | **15.0 points**, CI [14.6, 15.4] | 47.7 points | GRADED |
| S2 | Decay range Δ_p, p ≤ 0.99 | Δ_p ≥ 3 points AND Δ_p > N_p | 0.90: 0.49 (N 0.45); 0.95: 1.25 (N 0.89); 0.99: **2.97** (N 2.78) | no level | No level |
| S3 | Decay range at p = 1.0 | as S2 | 0.00 (N 0.75) | no | No |
| S4 | Spearman ρ, decay vs shifted acc at p = 1.0 | reported only | 0.00, CI [−0.22, +0.22] | — | — |

Every cell met the admission rule, so all 8 decay values are admitted at every level. The
smallest margin was exactly 0.005 (p = 1.0, decay 0, seed 300: training accuracy 1.0 against a
limit of 0.995).

## Per-cell mean shifted accuracy (ten seeds each)

| p \ decay | 0 | 1e-4 | 1e-3 | 1e-2 | 3e-2 | 1e-1 | 3e-1 | 1 | Level mean |
|---|---|---|---|---|---|---|---|---|---|
| 0.90 | 0.959 | 0.959 | 0.960 | 0.959 | 0.959 | 0.959 | 0.961 | 0.956 | **0.959** |
| 0.95 | 0.936 | 0.935 | 0.935 | 0.935 | 0.935 | 0.936 | 0.940 | 0.927 | **0.935** |
| 0.99 | 0.817 | 0.816 | 0.815 | 0.816 | 0.813 | 0.806 | 0.798 | 0.788 | **0.809** |
| 1.0 | 0.502 | 0.502 | 0.502 | 0.502 | 0.502 | 0.502 | 0.502 | 0.502 | **0.502** |

A2's level means at the same agreement values were 0.993, 0.963, 0.516 and about 0.499.

**Training counter-examples per seed:** 1,898–2,076 at p = 0.90; 970–1,045 at p = 0.95; 183–239
at p = 0.99; none at p = 1.0.

## Memorization measurements (from A3)

Cell means; range over the eight decay values.

| p | `conf_train_acc` | `conf_train_acc_shape_swap` | `conflict_acc` | Shifted acc, colour removed | IID acc, shapes shuffled |
|---|---|---|---|---|---|
| 0.90 | 0.975–1.000 | 0.916–0.924 | 0.920–0.928 | 0.937–0.974 | 0.531–0.534 |
| 0.95 | 0.961–1.000 | 0.857–0.877 | 0.860–0.881 | 0.912–0.969 | 0.556–0.564 |
| 0.99 | 0.923–1.000 | **0.565–0.626** | **0.571–0.628** | 0.892–0.951 | 0.682–0.710 |
| 1.0 | n/a | n/a | 0.000 | 0.496–0.508 | 1.000 |

"n/a": there are no counter-examples in training at p = 1.0.

**A3-based prediction (reported only; no effect on the decision).**

- **P1 (memorization at p = 0.99, decay 0): FAILED.** The marks were `conf_train_acc` ≥ 0.90,
  `conflict_acc` ≤ 0.10 and `conf_train_acc_shape_swap` ≤ 0.20. The results were 1.000, 0.628
  and 0.623. The first part holds; the other two miss by a wide margin. Per seed, `conflict_acc`
  is 0.578–0.658 and the shape-swap value is 0.530–0.724.
- **P2 (shape learning at p = 0.90, decay 0): PASSED.** `conflict_acc` 0.925 (mark ≥ 0.80).
- The memorization signature (all three P1 parts) holds in no cell.

## What the numbers show

1. **The agreement rate controls shortcut use on images, as in A2.** Shifted accuracy falls at
   every step: 0.959, 0.935, 0.809, 0.502. The fall is 45.7 points in total.
2. **Weight decay does not reach the pre-registered mark.** No level reaches the 3-point mark.
   At p = 0.90 and 0.95 the decay range is 0.5 and 1.3 points. At p = 0.99 there is a
   consistent decay effect of about 3 points (2.97), under the pre-registered 3-point mark.
3. **The fall comes later than in A2.** In A2 the large step was between p = 0.95 and 0.99 (44.7
   points). On MNIST, 12.6 points fall between 0.95 and 0.99, and 30.6 points between 0.99 and
   1.0. So G is 15.0 points here, against 47.7 in A2. Both are GRADED under the pre-registered
   rule, but the shape of the curve differs.
4. **At p = 0.99, the network partly memorizes and partly learns shape.** It fits its training
   counter-examples (1.000 at decay 0). At decay 0, 62.3% stay right after the shape swap, and
   the network gets 62.8% of new counter-examples right. As in A3, the shape-swap value and the
   conflict accuracy agree closely: within 1.2 points in every cell with p < 1.0. So the shape
   swap measures the part of the fit that generalizes. At decay 0, about 38% of the fit at
   p = 0.99 is specific to the individual image.
5. **The networks know the shape even when they do not use it.** With the colour removed, the
   p = 0.99 networks score 0.89–0.95. When the colour is present, they score 0.79–0.82 on the
   coin-flip test. The colour wins over the shape on part of the test images. This agrees with
   Kirichenko et al. 2023 (a network can hold a good representation of the core feature while
   its output uses the spurious one). The colour-removed input is out of distribution, so this is
   a diagnostic only (see the limits in the pre-registration).
6. **At p = 1.0, the network reads only the colour.** Shifted accuracy equals the colour-only
   rule (0.502) in every cell, conflict accuracy is 0.000, and accuracy with the colour removed
   is at chance (0.496–0.508). The network learned no usable shape at all, at any decay value.

## Claim card

```
Claim (one sentence, plain words): On Colored MNIST, as on A2's synthetic task, how often the
  shortcut agrees with the label in training controls whether a small network uses the
  shortcut. Weight decay stays under the pre-registered 3-point mark at every agreement
  level; at p = 0.99 there is a consistent decay effect of about 3 points, under the
  pre-registered 3-point mark.
Pre-registration: shortcut_reliance/PREREG_A4_COLORED_MNIST_2026-12-14.md, lock commit
  644f368, 2026-12-14 16:56:29 -0500; run commit a42f427 (wrapper files only, per the
  pre-registered run-commit rule)
Decision rule (copied from the pre-registration; the same as A2):
  S1  Agreement effect E = level mean at p = 0.90 minus p = 1.0. Pass: E >= 10 points and
      CI low >= 5 points.
  S1b G = level mean at p = 0.90 minus p = 0.99. GRADED if G >= 3 points and CI low > 0;
      else CLIFF.
  S2  At each p <= 0.99, "decay matters" if the decay range >= 3 points AND the range > N_p
      (95th percentile of 10,000 decay-label permutations).
  S3  As S2, at p = 1.0.
  Any level with fewer than two admitted decay values -> NOT SCORABLE
  S2 yes at any p <= 0.99                            -> FIT MATTERS
  S1 passes, S2 no, S3 yes                           -> DATA + TIE-BREAKER
  S1 passes, S2 no, S3 no                            -> DATA
  S1 fails, S2 no                                    -> NO SIMPLICITY BIAS HERE
  Replication: A2's claim replicates if the A4 decision is DATA.
  Bootstrap: 10,000 seed resamples per cell, percentile method, seed 12345. Permutation
  seed 54321.
Result: DATA, GRADED (E = 45.7 points, CI [45.5, 45.8]; G = 15.0 points, CI [14.6, 15.4];
  largest decay range 2.97 points at p = 0.99). A2 replicates. At p = 0.99 there is a
  consistent decay effect of about 3 points, under the pre-registered 3-point mark
  (exploratory within-seed permutation p = 0.0005; tested in A7).

1 Pre-registered ............ [x] PREREG_A4_COLORED_MNIST_2026-12-14.md @ 644f368
2 Score dependence written .. [x] this file, "Memorization measurements" and "What the
    numbers show" (4)-(6)
    inputs it actually depends on: shape at p <= 0.95; shape plus image-specific detail
    plus colour at p = 0.99; colour only at p = 1.0
3 Scramble / controls ....... [x] PASS
    negative control (p = 0.5): range of cell-mean shifted accuracy 0.31 points
    (rule < 1 point)
    positive control (shape carries no label information): 0.499-0.500 in every cell
    (rule within [0.45, 0.55])
4 Dumbest baseline .......... [x] colour-only rule; logistic regression on the 392 inputs,
    C = 1. CNN minus logistic regression in shifted accuracy: +21.6 to +22.1 points
    (p = 0.90), +25.7 to +26.9 (0.95), +24.5 to +27.5 (0.99), 0.0 (1.0)
5 Clean-copy reproduction ... [x] fresh clone of a42f427, same image, separate Modal app;
    tolerance 0.5 points per cell mean with the same decision labels
    observed: difference 0 in all 560 runs, all 40 baseline runs, all 272 cell means, every
    decision label and the paired-seed results (bit-identical; wall time excluded:
    4,915 s and 5,389 s)
6 Anomalies and audits ...... [x] no pre-registered trigger; four audit items below
7 Plain-language read ....... [x] Mike, 2026-12-17: the plain-language account matches his
    reading of the result
8 Independent check ......... [x] Kolmogorov, 2026-12-17, accepted by Mike 2026-12-17:
    checks/A4_INDEPENDENT_CHECK_2026-12-17.md and checks/A4_independent_check.py
    (standard library only; does not import the author's scorer). Recomputed every
    statistic and the decision: DATA, GRADED, A2 replicates. Limit: Kolmogorov ran on
    Opus 5.5 for this check, the author's model family, not GPT-6 Astra as the
    pre-registration planned. Different agent and different code, same model family
What would falsify it: a decay range >= 3 points above its noise floor at any p <= 0.99
  (FIT MATTERS), or an agreement effect under 10 points.
Where it is published (every location): nowhere (repository only).
```

## Gate 3: controls

- **Negative control (colour agreement 0.5 in training):** with no shortcut, the network learns
  shape. Cell-mean shifted accuracy is 0.977–0.980 at every decay value (per seed 0.973–0.983).
  The range is 0.31 points, under the 1-point mark.
- **Positive control (labels drawn independently of the digit):** the shape carries no
  information, so the network can only memorize or read the colour. Shifted accuracy is
  0.499–0.500 in every cell (per seed 0.488–0.506). This control checks only that the test reads
  chance when there is nothing to learn. It does not plant and recover the S1 or S2 pattern.

## Gate 4: baselines

- **Colour only:** 0.502 shifted accuracy at every level (the colour-only rule is the same at
  every p on the coin-flip test), and 0.000 conflict accuracy.
- **Logistic regression on the 392 raw inputs:** shifted accuracy 0.740 at p = 0.90, 0.671 at
  0.95, 0.542 at 0.99 and 0.502 at 1.0. A linear model also uses the colour more as agreement
  rises, but less shape survives in it. The CNN is 21.6–27.5 points better at every p ≤ 0.99.
  At p = 1.0 the CNN, the logistic regression and the colour-only rule are equal.

## Gate 5: clean copy

Yes Man ran `::clean_copy` from a second fresh clone of `a42f427`, after the scored run had
finished and its result file existed. The clean copy used the same image and a separate Modal
app. Every value matched: 560 runs × 9 measurements, 40 baseline runs, 272 cell means, every
statistic, every decision label and the paired-seed results. The pre-registered GPU tolerance
(0.5 points) was not needed. The deterministic settings in `run_one` (cuDNN deterministic mode,
`torch.use_deterministic_algorithms`, `CUBLAS_WORKSPACE_CONFIG`) gave bit-identical results on
this image and GPU type.

## Gate 6: anomalies and audits

The pre-registration lists three triggers. None fired.

1. **A level mean that rises by more than 1 point as agreement rises:** not triggered. The level
   means fall at every step.
2. **A memorization flag** (mean `conf_train_acc` ≥ 0.90 and mean `conflict_acc` ≤ 0.10, p < 1.0):
   not triggered in any cell. The lowest cell-mean `conflict_acc` below p = 1.0 is 0.571.
3. **A control failure:** not triggered.

**Audit item 1: the decay range at p = 0.99 is just under the mark.** The range is 2.966 points
(0.817 at decay 0, 0.788 at decay 1). The noise floor N is 2.778 points, so the range passes the
noise part of the S2 rule and fails only the 3-point size part. The pre-registered rule gives
"no", and this file does not round the value. Three facts belong next to it:

- The direction is consistent. More decay gives more shortcut use at p = 0.99: 9 of 10 seeds
  score lower at decay 1 than at decay 0 (per-seed change −6.1 to +1.3 points). Most of the fall
  comes at the three largest decay values (0.1, 0.3, 1).
- The paired-seed bootstrap interval for the range is [1.7, 4.4] points. It includes 3.
- The direction is the one that Experiment A predicted and that Experiment A falsified on the
  synthetic task. A4 does not revive Experiment A's claim: the effect here is under the size mark,
  at one level only, and mostly at decay values larger than the usual range.

**Audit item 2: the A3 prediction P1 failed.** See "Memorization measurements". This does not
change the A4 decision. It changes what A3 means: memorization through spare dimensions is what
a network does when the counter-examples carry no learnable signal. On MNIST they carry some
shape, and the network learns from them in part.

**Audit item 3: the paired-seed S2 has no pre-registered cutoff.** The pre-registration asked for
paired-bootstrap intervals for E, G and each Δ_p, and did not define a paired version of the S2
noise floor. Kolmogorov's wrapper reports the intervals and leaves a paired S2 outcome undefined
(`paired_S2_outcome: null`), rather than inventing a test after the run. That is the correct
reading. Paired results: E CI [45.3, 46.0], G CI [14.3, 15.7]; S1 and S1b agree with the primary
result. The paired intervals are a little wider than the primary ones, as expected when the
seed pairing is respected.

**Audit item 4: an aborted run and a partial-data view.** The run history is below.

- The first scored attempt (run commit `f1ea381`, Modal app `ap-IpkPxyZVk95VJfW62HMAvC`, started
  22:19Z on 2026-12-14) stopped at 22:52:45Z when Yes Man's local client disconnected. It had
  finished the 40 baselines and 206 of the 560 GPU runs (p = 0.90 and 0.95 complete, p = 0.99 in
  part). It wrote no summary and no result file. Its checkpoints are kept in Yes Man's workspace
  at `reports/a4-scored-partial-20261214/` (`completed.jsonl` SHA-256 `6bf62d8e…67c0`,
  `baselines.jsonl` `f84cf585…1d15`, `manifest.json` `1aecd670…5a`). These rows are not scored
  and are not mixed into this result.
- At 23:15Z, Yes Man computed rough means of IID, shifted and conflict accuracy at p = 0.90, 0.95
  and 0.99 from those partial rows and sent them to Mike's chat only. Mike reported that he did
  not read them. Claude Code and Kolmogorov did not see them. No analysis or protocol choice
  after that time used them. The only change before the rerun was `MAX_GPUS` 10 → 5 (commit
  `a42f427`), because the first attempt reached the workspace limit of 10 GPUs.
- Kolmogorov and Yes Man chose a full fresh rerun instead of a resume, so that the result file
  comes from one commit.

## Gate 8: independent check

Kolmogorov recomputed A4 from the two result JSON files on 2026-12-17, with a separate script
that uses the Python standard library only and does not import the author's code:
[`checks/A4_independent_check.py`](checks/A4_independent_check.py), report
[`checks/A4_INDEPENDENT_CHECK_2026-12-17.md`](checks/A4_INDEPENDENT_CHECK_2026-12-17.md). Mike
accepted the check on 2026-12-17.

- **Agreement.** Every primary statistic, the admission result, the controls, the baselines and
  the memorization numbers match. The bootstrap intervals and noise floors, from a different
  random-number generator, agree within 0.02 points. The decision rule is applied correctly:
  DATA, GRADED, and A2 replicates. The scored run and the clean copy are bit-identical.
- **Limit.** The pre-registration named the checker as GPT-6 Astra, a different model family
  from the author. For this check Kolmogorov ran on Opus 5.5, the author's model family. The
  check is by a different agent with different code, but not by a different model family.
- **Finding 1: the decay effect at p = 0.99 is probably real, but small.** A permutation that
  shuffles the decay labels within each seed (exploratory, not pre-registered) gives a 95% noise
  floor of 2.11 points; the observed 2.97 points has p = 0.0005. In the paired bootstrap, the
  chance that the range is 3 points or more is 0.52. So at p = 0.99, "decay does not matter"
  rests only on the 3-point size mark. The claim card now says: a consistent decay effect of
  about 3 points at p = 0.99, under the pre-registered 3-point mark.
- **Finding 2: the simplest baseline also passes S1.** Logistic regression gives E = 23.8
  points. The agreement effect is a property of the data that a linear model also shows. That
  fits the claim (data, not fit), but S1 alone says nothing about the CNN's own preferences.
- **Finding 3: E is large partly by design.** Training at p = 1.0 cannot reward shape. The new
  information in A4 is in G (15.0 points) and in the p = 0.99 cell.

Claude Code re-ran the check script on 2026-12-17 (0.9 s on a laptop CPU) and confirmed the
permutation result and E = 23.8 points with separate code.

## Run history and cost

| Time (UTC) | Event |
|---|---|
| 2026-12-14 21:36 | Pilot, 64 runs, commit `45291b1` (before the lock) |
| 2026-12-14 21:56 | Lock commit `644f368` |
| 2026-12-14 22:19–22:52 | First scored attempt, `f1ea381`; aborted at 206/560 (client disconnect) |
| 2026-12-15 01:11 | Run commit `a42f427` pushed (`MAX_GPUS` 5) |
| 2026-12-15 01:19 | Scored run starts; Mike's go-ahead in his chat with Yes Man at 01:17 |
| 2026-12-15 02:47 | Scored run log ends (run wall time 4,915 s) |
| 2026-12-15 04:18 | Clean copy log ends (run wall time 5,389 s); Mike's go-ahead for it at 02:26 |

Cost: Modal billed 1.20 USD for the aborted attempt and 0.31 USD for the pilots (Yes Man's
report). The function-time estimate is 2.99 USD for the scored run and 3.03 USD for the clean
copy. The billed amount for these two runs is not yet attached. GPU time per run was 23.0–36.6 s.

## What A4 cannot show

- **One image dataset, one architecture, one optimizer.** MNIST digits are simple, and the CNN is
  small. A4 says nothing yet about language models.
- **Where the fall lies between 99% and 100%.** The design has no level between 0.99 and 1.0, so
  A4 cannot say how few counter-examples still teach shape.
- **Why the counter-examples teach shape on images.** A4 shows that they do in part. It does not
  separate the role of the image's own detail from the role of the CNN's built-in preference for
  local shapes.
- **The decay effect at p = 0.99.** A4 cannot say whether the 3-point boundary case is a real but
  small effect or noise. A test needs a new pre-registration.

## Possible follow-up (each needs a new pre-registration)

Pre-registration drafts for the first three items: A5
([`PREREG_DRAFT_A5_AGREEMENT_CURVE_2026-12-17.md`](PREREG_DRAFT_A5_AGREEMENT_CURVE_2026-12-17.md)),
A6 ([`PREREG_DRAFT_A6_NOISE_CHANNELS_2026-12-17.md`](PREREG_DRAFT_A6_NOISE_CHANNELS_2026-12-17.md))
and A7 ([`PREREG_DRAFT_A7_DECAY_AT_99_2026-12-17.md`](PREREG_DRAFT_A7_DECAY_AT_99_2026-12-17.md)).

- **Fill the gaps between 95% and 100%:** agreement 0.96, 0.97 and 0.98 (800, 600 and 400
  counter-examples), where A4 already shows a 12.6-point slope, and 0.995, 0.998 and 0.999
  (about 100, 40 and 20 counter-examples), to find where shape learning stops on images.
- **A3's question on images:** add pure-noise channels to the MNIST input, at 0.99 agreement. A3
  predicts that the shape-swap value falls toward 0 as the noise channels grow.
- **The decay effect at p = 0.99:** more seeds at decay 0, 0.1, 0.3 and 1 only, with the paired
  test defined in advance.
- **A larger model or a second image dataset**, before any claim beyond small networks.
