# Shortcut reliance

**Status: EXPLORATORY.** Experiment A is complete and its claim is FALSIFIED. Experiment A2 is
complete: the decision is DATA (GRADED), with gates 6 to 8 open. Experiment A3 is complete: the
decision is MEMORIZATION THROUGH NOISE (COUNT), with gates 7 and 8 open. Experiment A4 (the A2
question on Colored MNIST) is complete: the decision is DATA (GRADED), so A2 replicates on
images. The A4 claim card passes all eight gates of
[`RESEARCH_STANDARD.md`](../RESEARCH_STANDARD.md) (2026-12-17; the gate 8 check was not by a
different model family). The thread stays EXPLORATORY until A2's own gates close, because the A4
claim compares with A2.

## The question

A neural network can give the right answer for the wrong reason. Suppose the training data has a
simple feature (a *shortcut*) that agrees with the label most of the time, and a harder feature
that is the true cause of the label. The network can learn the shortcut instead of the true
feature. It then scores well on data like the training data and fails when the shortcut stops
agreeing with the label (a *distribution shift*).

The experiments in this folder ask which settings control how much a network uses the shortcut:

- **Experiment A:** does more weight decay make a network use the shortcut more?
- **Experiment A2:** is shortcut use set mainly by the training data (how often the shortcut
  agrees with the label) or by the fit regime (the weight decay)?

## Why we run these experiments

1. **Shortcut use is an alignment problem in small form.** A model that passes its training and
   evaluation checks for a reason that does not hold after deployment looks correct until the
   conditions change. A controlled synthetic task lets us measure that failure directly, because
   we know which input is the shortcut and which is the true feature.
2. **The claim in Experiment A was untested.** On 2026-11-27, Claude stated from intuition in a
   chat that more weight decay pushes a network toward the simple shortcut. Weight decay is a
   standard training setting, so the claim would matter in practice if true. The research
   standard does not let an untested claim stand as fact, so we pre-registered it and tested it.
3. **The literature does not agree on the direction.** Strong L2 regularization with group DRO
   raises worst-group accuracy (Sagawa et al. 2019/2020). In ridge regression, spurious reliance
   rises with regularization over part of the range (Bombari & Mondelli 2025). A direct
   measurement in a small network is cheap and gives an answer for one setting.
4. **Experiment A2 follows Mike's question on the A result:** are shortcuts a property of the
   problem domain, or do they come from over- or underfitting? A2 varies the data and the fit
   regime in one sweep, so that the two explanations give different results.
5. **The experiments are small.** Each run takes seconds on a laptop CPU, with no paid compute.
   That makes this folder a full end-to-end test of the eight-gate standard before the larger
   ontology and reasoning-faithfulness experiments in
   [`PLAN_SHORTCUT_ONTOLOGY_FAITHFULNESS_2026-11-28.md`](../PLAN_SHORTCUT_ONTOLOGY_FAITHFULNESS_2026-11-28.md).

## The task

Synthetic data, generated new for each seed. 20 inputs, a binary label y, 20,000 training
examples and 5,000 examples in each test set.

| Input | Role | How it is made |
|---|---|---|
| x1 | Shortcut | The sign of x1 agrees with y with probability p in training. \|x1\| ~ U[0.1, 1.0], so one straight cut separates the classes when x1 agrees. |
| x2 | True feature | Five slabs (centres −1, −0.5, 0, 0.5, 1; half-width 0.2), as in Shah et al. 2020. x2 decides y exactly, but the rule has several pieces. |
| x3–x20 | Noise | 18 dimensions of N(0, 1). |

The main metric is accuracy on a **shifted** test set, where x1 is independent of y. A network
that uses only x2 scores near 1.0 there. A network that uses only x1 scores near 0.5.

The model is an MLP with two hidden layers of 256 units, trained with AdamW (learning rate 1e-3,
batch 256, 10,000 steps). Weight decay applies to every parameter.

## Experiment A: weight decay and shortcut reliance (AR-011)

- **Claim:** raising weight decay increases reliance on the shortcut.
- **Design:** p = 0.95; weight decay 0, 1e-4, 1e-3, 1e-2, 1e-1, 1; ten seeds per value.
- **Result: FALSIFIED.** Shifted accuracy rose from 0.947 (decay 0) to 0.969 (decay 0.1), then
  fell to 0.954 (decay 1). Spearman ρ between decay rank and shifted accuracy was +0.438, with a
  seed-bootstrap 95% interval of [+0.217, +0.639]. The pass mark was ρ ≤ −0.6.
- **What the result shows:** the network learned the true feature x2 at every decay value.
  Because the shortcut was wrong on 5% of training examples, a network that fits the training
  set must learn x2. Experiment A therefore measured residual use of the shortcut next to a
  learned true feature, not exclusive use of the shortcut.
- **Open gates:** gate 3 (the negative control failed by 0.16 points), gate 7 (Mike's
  plain-language read) and gate 8 (independent check).

Full numbers: [`RESULTS_A_WEIGHT_DECAY_2026-12-05.md`](RESULTS_A_WEIGHT_DECAY_2026-12-05.md).
Failure log: the 2026-12-05 entry in [`ISSUES.md`](../ISSUES.md).

## Experiment A2: data or fit regime (AR-016)

- **Question:** does the agreement rate p or the weight decay control shortcut use?
- **Design:** p ∈ {0.90, 0.95, 0.99, 1.0} × eight decay values × ten new seeds
  (100–109). At p = 1.0 the data cannot tell x1 from x2, so any preference comes from the network
  (the setting of Shah et al. 2020). A conflict test set (x1 always wrong) is a second metric.
- **Changes from A:** effects are stated in accuracy points with a size floor and a permutation
  noise floor, not as a rank test. The admission rule compares training accuracy with the
  accuracy of the shortcut alone, so that it does not exclude a network because it uses the
  shortcut. A memorization check flags cells where the network fits the conflict examples by
  memory instead of by x2 (Sagawa et al. 2020, arXiv 2005.04345).
- **Possible outcomes:** DATA, DATA + TIE-BREAKER, FIT MATTERS, NO SIMPLICITY BIAS HERE, or NOT
  SCORABLE. The decision table in the pre-registration defines each outcome.
- **Status:** pre-registered 2026-12-13 (gate 1). Mike set the pass marks and design choices on
  2026-12-11. The pre-registration and the run code (`a2_data_vs_fit.py`) were committed
  together (commit `52d4218`) before the scored run.
- **Result: DATA, GRADED.** Shifted accuracy fell by 49.4 points from p = 0.90 to p = 1.0 (95%
  interval [49.3, 49.5]). The level means were 0.993 (p = 0.90), 0.963 (0.95), 0.516 (0.99) and
  0.499 (1.0). No weight-decay range reached the 3-point size floor at any level. The largest
  was 2.69 points at p = 0.95.
- **What the result shows:** the fall is one step between p = 0.95 and p = 0.99. At p ≤ 0.95 the
  network learns x2. At p = 0.99 it fits the 200 conflict examples by memorization and uses x1
  everywhere else. At p = 1.0 its output equals sign(x1). The memorization reading comes from
  the gate 6 audit (weight norms and scramble metrics), not from a direct test.
- **Gates:** 1 to 5 pass. Both controls pass. The clean-copy re-run was bit-identical over all
  560 runs. Open: gate 6 (Mike accepts the memorization audit), gate 7 (Mike's plain-language
  read) and gate 8 (independent check by Kolmogorov).

Pre-registration: [`PREREG_A2_DATA_VS_FIT_2026-12-13.md`](PREREG_A2_DATA_VS_FIT_2026-12-13.md).
Full numbers: [`RESULTS_A2_DATA_VS_FIT_2026-12-13.md`](RESULTS_A2_DATA_VS_FIT_2026-12-13.md).

## Experiment A3: does the network memorize the conflict examples? (AR-020)

- **Question:** the A2 audit concluded from indirect evidence that at p = 0.99 the network
  memorizes the 200 conflict examples and uses x1 everywhere else. A3 tests that reading
  directly.
- **Why:** the mechanism decides what the A2 result means in practice. If the network memorizes
  a small number of counter-examples, more counter-examples beyond some count fix the problem,
  and more input dimensions make it worse.
- **Design:** p ∈ {0.95, 0.99} × noise columns K ∈ {18, 4, 0} × training size N ∈ {20,000;
  100,000} × decay ∈ {0, 0.1} × seeds 200–209. New measurements: training accuracy on the
  conflict examples, before and after the noise columns (or x2) are shuffled across rows. The
  large N gives 1,000 conflict examples at p = 0.99, which tests whether the count or the
  fraction of exceptions decides.
- **Possible outcomes:** MEMORIZATION THROUGH NOISE, MEMORIZATION NOT ONLY THROUGH NOISE,
  EXCEPTIONS NOT FITTED, NOT MEMORIZATION, or NOT SCORABLE, plus the label COUNT, FRACTION or
  UNRESOLVED.
- **Prior art:** Bayat et al. 2025 (ICLR, arXiv 2412.07684) report memorization of the minority
  through example-specific noise. A3 tests that account in A2's setting.
- **Status:** pre-registered 2026-12-14 (gate 1, commit `50bb250`) before the scored run.
  Author Claude Code; independent checker Kolmogorov.
- **Result: MEMORIZATION THROUGH NOISE, COUNT.** At p = 0.99 the network fits all its training
  exceptions but keeps only 3–4% of them after the noise columns are shuffled across rows, and
  gets 96–97% of new exceptions wrong. At p = 0.95 the same shuffle leaves 91–95% in place.
  Without noise columns, shifted accuracy at p = 0.99 rises from 0.51 to 1.00 (+48.6 points).
  With 1,000 instead of 200 exceptions at the same 1% share, it rises to 0.96–0.98 (+46.3 and
  +44.7 points).
- **What the result shows:** the shortcut failure in A2 needs both few counter-examples and
  spare input dimensions to memorize them through. Remove either and the network learns x2.
  The result file opens with a plain-language account of the experiment.
- **Gates:** 1 to 6 pass. Open: gate 7 (Mike's read) and gate 8 (Kolmogorov).

Pre-registration: [`PREREG_A3_MEMORIZATION_2026-12-14.md`](PREREG_A3_MEMORIZATION_2026-12-14.md).
Full numbers and the plain-language account:
[`RESULTS_A3_MEMORIZATION_2026-12-14.md`](RESULTS_A3_MEMORIZATION_2026-12-14.md).

## Experiment A4: does the A2 result hold on Colored MNIST? (AR-021)

- **Question:** does A2's decision (DATA: the training data, not the fit regime, controls
  shortcut use) hold on images?
- **Why:** A2's task is synthetic. Its true feature is a band pattern and its spare inputs are
  random columns. Real images have a true feature (the digit shape) that a network must work to
  learn. The A2 pre-registration requires a second dataset before any public claim, and A4 is
  that dataset. A3 also predicts that the network can memorize counter-examples through the
  details of each person's handwriting; A4 measures this.
- **Design:** each image is a handwritten digit; the label is "0-4" or "5-9". The digit is red
  or green, and the colour agrees with the label in 90%, 95%, 99% or 100% of training images.
  The shape always decides the label. A small CNN is trained at 8 weight-decay values with 10
  seeds, then tested where the colour is a coin flip. The pass marks and the decision table are
  A2's, unchanged.
- **Possible outcomes:** A2's outcomes (FIT MATTERS, DATA + TIE-BREAKER, DATA, NO SIMPLICITY BIAS
  HERE, NOT SCORABLE). A2's claim replicates only if the A4 decision is DATA.
- **Compute:** Modal T4 GPUs. Kolmogorov wrote the Modal wrapper (`a4_modal.py`); Yes Man
  operates the Modal account under ledger entry INFRA-0013. The 64-run pilot took 23 to 30 s per
  run and met the admission rule in every cell.
- **Status:** pre-registered 2026-12-14 (gate 1, commit `644f368`) before the scored run.
  Author Claude Code; runner and independent checker Kolmogorov. Scored run 2026-12-15 at run
  commit `a42f427`.
- **Result: DATA, GRADED — A2 replicates.** Shifted accuracy falls from 0.959 at 90% agreement
  to 0.502 at 100% (agreement effect 45.7 points). Weight decay stays under the pre-registered
  3-point mark at every level. At 99% there is a consistent decay effect of about 3 points
  (2.97), under the pre-registered 3-point mark; A7 tests it. The fall comes later than in A2:
  at 99% agreement the network scores 0.809, against 0.516 in A2.
- **What A3 predicted:** memorization of the counter-examples at 99%. That prediction failed.
  The network fits them, but 62% stay right after each image is swapped for another
  handwriting of the same digit. On images, the counter-examples teach part of the shape.
- **Gates:** all eight pass. The clean copy matched every value exactly. Mike read the
  plain-language account on 2026-12-17 (gate 7). Kolmogorov recomputed every statistic with
  separate code on 2026-12-17, and Mike accepted the check (gate 8). Limit: Kolmogorov ran on
  Opus 5.5 for the check, the author's model family, not GPT-6 Astra as planned.

Pre-registration: [`PREREG_A4_COLORED_MNIST_2026-12-14.md`](PREREG_A4_COLORED_MNIST_2026-12-14.md).
Full numbers and the plain-language account:
[`RESULTS_A4_COLORED_MNIST_2026-12-16.md`](RESULTS_A4_COLORED_MNIST_2026-12-16.md).

## What we learned from A4

**About shortcuts.**

1. **The A2 claim holds on images.** The agreement rate of the shortcut in training controls
   shortcut use. Weight decay stays under the pre-registered 3-point mark. This is now true on
   two datasets with two network types. At 99% agreement on images, decay has a consistent
   effect of about 3 points, under the pre-registered 3-point mark.
2. **The fall comes later on images.** On A2's task the large fall was between 95% and 99%
   agreement. On MNIST, 12.6 points fall between 95% and 99%, and 30.6 points between 99% and
   100%. Two hundred counter-examples teach a CNN a good part of the digit shape.
3. **A3's mechanism is the extreme case.** On A2's task the network memorized its
   counter-examples through random columns and learned nothing from them. On images it fits them
   and also learns shape from them: 62% stay right after the handwriting is swapped. When the
   counter-examples carry the true clue and offer no spare dimensions, the network learns from
   them in part.
4. **A network can know the true clue and still not use it.** With the colour removed, the 99%
   networks score 0.89-0.95. With the colour present, they score 0.79-0.82 on the coin-flip test.
   This agrees with Kirichenko et al. 2023.

**About method.**

1. **A failed prediction is a result.** A3's prediction P1 failed in A4. The pre-registration
   kept it out of the decision, so the failure changed what A3 means without moving A4's outcome.
2. **Cells that share a seed are paired.** One seed draws the same images in every cell. A4
   reported the paired-seed bootstrap beside A2's unpaired statistics. The A5-A7 drafts use the
   paired bootstrap as the primary interval.
3. **A value just under a mark stays under the mark.** The decay range at 99% was 2.97 points
   against a 3-point mark. The result file reports "no" and does not round. The question goes to
   a new pre-registration (A7) with enough seeds to answer it.
4. **Partial results must not reach a person before the run ends.** The first scored attempt
   stopped at 206 of 560 runs when the operator's client disconnected, and rough means from the
   partial rows reached a chat. No choice used them, but the A5-A7 drafts forbid any test metric
   from partial rows, and an aborted run is re-run in full from the same commit.
5. **Deterministic GPU settings can give bit-identical runs.** With cuDNN deterministic mode,
   deterministic algorithms and a fixed cuBLAS workspace, the clean copy on a separate Modal app
   matched all 560 runs exactly. The 0.5-point GPU tolerance stays in the drafts as a limit, not
   an expectation.
6. **Size the run to the account limits.** The first attempt reached the workspace limit of
   10 GPUs. Runs now use 5 GPUs and must fit inside the 2-hour limit of the approval.

## Next experiments (pre-registration drafts, not locked)

Each draft needs Mike's confirmation of the design choices and pass marks, the science code and a
pilot before it is locked.

| Draft | Question | Why |
|---|---|---|
| [`A5`](PREREG_DRAFT_A5_AGREEMENT_CURVE_2026-12-17.md) (AR-023) | What is the shape of the agreement curve? Ten levels: 90, 95, 96, 97, 98, 99, 99.5, 99.8, 99.9 and 100% | A4 measured four points. Mike's read: the 95-99% part has a real slope. The 99-100% part shows how few counter-examples still teach shape |
| [`A6`](PREREG_DRAFT_A6_NOISE_CHANNELS_2026-12-17.md) (AR-024) | Do added noise channels make the network memorize counter-examples on images? | A3 and A4 disagree. The difference may be the spare dimensions that A3's task had and images do not |
| [`A7`](PREREG_DRAFT_A7_DECAY_AT_99_2026-12-17.md) (AR-025) | Does weight decay move shortcut use by 3 points or more at 99% agreement? | A4's range was 2.97 points, just under the mark. 40 seeds and a paired test decide it |

## Files

| File | Content |
|---|---|
| [`PREREG_A_WEIGHT_DECAY_2026-12-05.md`](PREREG_A_WEIGHT_DECAY_2026-12-05.md) | Locked pre-registration for A (commit `320dd33`, pushed before the scored run) |
| [`a_weight_decay.py`](a_weight_decay.py) | Code for A: `--pilot` (training accuracy only) and `--scored` (sweep, controls, baseline) |
| [`requirements_A.lock`](requirements_A.lock) | Environment pin for A |
| [`results/A_weight_decay_scored_2026-12-05.json`](results/A_weight_decay_scored_2026-12-05.json) | Raw output of the scored run (180 MLP runs, 10 baseline runs) |
| [`RESULTS_A_WEIGHT_DECAY_2026-12-05.md`](RESULTS_A_WEIGHT_DECAY_2026-12-05.md) | A result, claim card and gate notes |
| [`PREREG_A2_DATA_VS_FIT_2026-12-13.md`](PREREG_A2_DATA_VS_FIT_2026-12-13.md) | Locked pre-registration for A2 |
| [`a2_data_vs_fit.py`](a2_data_vs_fit.py) | Code for A2: `--pilot` (training accuracy only) and `--scored` (sweep, controls, baseline) |
| [`results/A2_data_vs_fit_scored.json`](results/A2_data_vs_fit_scored.json) | Raw output of the A2 scored run (560 MLP runs, 40 baseline runs) |
| [`RESULTS_A2_DATA_VS_FIT_2026-12-13.md`](RESULTS_A2_DATA_VS_FIT_2026-12-13.md) | A2 result, claim card, memorization audit and gate notes |
| [`PREREG_A3_MEMORIZATION_2026-12-14.md`](PREREG_A3_MEMORIZATION_2026-12-14.md) | Locked pre-registration for A3 |
| [`a3_memorization.py`](a3_memorization.py) | Code for A3: `--pilot` (training accuracy only) and `--scored` (sweep, controls, baseline) |
| [`results/A3_memorization_scored.json`](results/A3_memorization_scored.json) | Raw output of the A3 scored run (280 MLP runs, 120 baseline runs) |
| [`RESULTS_A3_MEMORIZATION_2026-12-14.md`](RESULTS_A3_MEMORIZATION_2026-12-14.md) | A3 result, plain-language account, claim card and gate notes |
| [`PREREG_A4_COLORED_MNIST_2026-12-14.md`](PREREG_A4_COLORED_MNIST_2026-12-14.md) | Locked pre-registration for A4, with the pilot record |
| [`a4_colored_mnist.py`](a4_colored_mnist.py) | Science code and scorer for A4: `--prepare` (MNIST hash check and cache), `--pilot`, `--scored` |
| [`a4_modal.py`](a4_modal.py) | Modal wrapper for A4 by Kolmogorov: pilot, `::scored` and `::clean_copy` entry points (run commit `a42f427`) |
| [`test_a4_modal.py`](test_a4_modal.py) | Unit tests for the Modal wrapper (no Modal or GPU needed) |
| [`A4_MODAL_RUNBOOK.md`](A4_MODAL_RUNBOOK.md) | Kolmogorov's runbook and review notes for the A4 Modal runs |
| [`results/A4_colored_mnist_scored.json`](results/A4_colored_mnist_scored.json) | Raw output of the A4 scored run (560 CNN runs, 40 baseline runs) |
| [`results/A4_colored_mnist_clean_copy.json`](results/A4_colored_mnist_clean_copy.json) | Raw output of the A4 clean copy (gate 5) |
| [`RESULTS_A4_COLORED_MNIST_2026-12-16.md`](RESULTS_A4_COLORED_MNIST_2026-12-16.md) | A4 result, plain-language account, claim card and gate notes |
| [`PREREG_DRAFT_A5_AGREEMENT_CURVE_2026-12-17.md`](PREREG_DRAFT_A5_AGREEMENT_CURVE_2026-12-17.md) | A5 pre-registration draft (not locked): ten agreement levels |
| [`PREREG_DRAFT_A6_NOISE_CHANNELS_2026-12-17.md`](PREREG_DRAFT_A6_NOISE_CHANNELS_2026-12-17.md) | A6 pre-registration draft (not locked): noise channels on images |
| [`PREREG_DRAFT_A7_DECAY_AT_99_2026-12-17.md`](PREREG_DRAFT_A7_DECAY_AT_99_2026-12-17.md) | A7 pre-registration draft (not locked): weight decay at 99% agreement, 40 seeds |
| [`a7_decay_at_99.py`](a7_decay_at_99.py) | A7 run list and scorer (draft); runs A4's `run_one` unchanged |
| [`test_a7_decay_at_99.py`](test_a7_decay_at_99.py) | Unit tests for the A7 scorer (no MNIST, GPU or Modal needed) |
| [`checks/A4_INDEPENDENT_CHECK_2026-12-17.md`](checks/A4_INDEPENDENT_CHECK_2026-12-17.md) | Kolmogorov's gate 8 check of A4 |
| [`checks/A4_independent_check.py`](checks/A4_independent_check.py) | The gate 8 recomputation script (standard library only; reads the two A4 result files) |

## Reproduce Experiment A

Run from the repository root, in a virtual environment (Python 3.12):

```bash
python -m venv .venv
.venv/bin/pip install -r shortcut_reliance/requirements_A.lock
.venv/bin/python shortcut_reliance/a_weight_decay.py --scored --out /tmp/A_rerun.json
```

The scored run takes about two minutes on a 12-core laptop CPU. The clean-copy reproduction of
commit `320dd33` matched the committed JSON exactly over all 180 runs.

## Reproduce Experiment A2

Run from the repository root, in the same virtual environment:

```bash
.venv/bin/python shortcut_reliance/a2_data_vs_fit.py --scored --out /tmp/A2_rerun.json
```

The scored run takes about six minutes on a 12-core laptop CPU. The clean-copy reproduction of
commit `52d4218` matched the committed JSON exactly over all 560 runs.

## Reproduce Experiment A3

Run from the repository root, in the same virtual environment:

```bash
.venv/bin/python shortcut_reliance/a3_memorization.py --scored --out /tmp/A3_rerun.json
```

The scored run takes about ten minutes on a 12-core laptop CPU. The clean-copy reproduction of
commit `50bb250` matched the committed JSON exactly over all 280 runs.

## Reproduce Experiment A4

A4 runs on Modal T4 GPUs through Yes Man (ledger entry INFRA-0015). From a clean clone at the
run commit:

```bash
modal run shortcut_reliance/a4_modal.py::scored --expected-sha a42f427574ee4251d945752cc161bd6d039b8ed6
```

The scored run takes about 82 minutes at 5 GPUs. The clean-copy run (`::clean_copy`) from a
fresh clone of `a42f427` matched the committed JSON exactly over all 560 runs.
