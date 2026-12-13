# PRE-REGISTRATION — Experiment A2: does the data or the fit regime control shortcut use?

> **Status: PRE-REGISTERED 2026-12-13 (gate 1).** The claim is EXPLORATORY until all eight gates of
> [`RESEARCH_STANDARD.md`](../RESEARCH_STANDARD.md) pass.
> Queue item: AR-016 in the local `.swarm/queue.md` (not published).
> Follows: [`RESULTS_A_WEIGHT_DECAY_2026-12-05.md`](RESULTS_A_WEIGHT_DECAY_2026-12-05.md)
> (Experiment A, FALSIFIED). A2 is a new pre-registration. It does not change or re-score A.
> Pass marks and design choices were set by Mike on 2026-12-11 (chat session with Claude).
> A2 is framed as a follow-up to Khanh & Hoa 2026 (arXiv 2603.07323); see "Prior art".
> This file replaces `PREREG_DRAFT_A2_DATA_VS_FIT_2026-12-08.md`. A change to a pass mark, the
> decision rule or a design value below after this commit is a new pre-registration, and both
> get reported.

## Lock checklist

Claude Code (the author) renamed this file and committed it with the script on Mike's
instruction of 2026-12-13, before the scored run.

- [x] Prior-art search done 2026-12-11. Results in "Prior art". Two close papers found.
- [x] Mike sets the final pass marks (2026-12-11).
- [x] Mike confirms the design choices in "Decisions" (2026-12-11).
- [x] Seeds fixed and listed.
- [x] Code path recorded: `shortcut_reliance/a2_data_vs_fit.py`.
- [x] Compute target and environment pin recorded: Mac CPU in A's environment (Mike, 2026-12-11).
- [x] Author of the run named: Claude Code on Mike's Mac (Mike, 2026-12-11).
- [x] Independent checker for gates 3-5 named: Kolmogorov (Mike, 2026-12-11).
- [ ] Decision rule copied into the claim card section of the result file. (Done at result time.)
- [x] Second dataset listed: Colored MNIST with the same agreement sweep. Required before any
      public claim; not part of this run.
- [x] This file renamed and committed, with the script, before any scored run (2026-12-13).

## The experiment in plain words

We train a small neural network to predict a yes/no label from 20 numbers. One number is an
easy clue (the shortcut): a simple rule on it gets the label right some fixed fraction of the
time. Another is a hard clue (the true feature): it always determines the label, but only
through a more complicated rule. The other 18 are noise. We vary two things: how often the easy
clue is right in training (90%, 95%, 99% or 100%), and how strongly large weights are penalized
(weight decay, eight settings). We then test each network on new data where the easy clue is a
coin flip against the label. A network that learned the hard clue still scores near 100%. One
that leaned on the easy clue falls toward 50%. The test score therefore measures how much the
network relied on the shortcut, and the experiment asks which of the two things we varied moves
that score.

**Why we are running it.** Shortcut learning is a small, measurable case of a general worry: a
system scores well in training for the wrong reason and fails when conditions change. The
practical question is where to intervene. If the data sets shortcut use, the remedy lies in what
the training set rules out. If the fit regime sets it, training settings can help. Experiment A
tested the claim that weight decay drives shortcut use, and the claim was falsified. A2 asks the
broader question.

**What it follows.** A2 is a follow-up to Khanh & Hoa 2026 (arXiv 2603.07323), who varied weight
decay and shortcut correlation one at a time on Coloured CIFAR-10 with 1 to 4 seeds. A2 crosses
the two factors with 10 seeds per cell on a synthetic task where the true feature is known, adds
the 99% level, and fixes size and noise floors in advance.

**How to read the result.**

| Outcome | Reading |
|---|---|
| DATA | The network leans on the easy clue to the extent the data lets it. Weight decay does not materially change that |
| DATA + TIE-BREAKER | Weight decay matters only when the data cannot tell the two clues apart |
| FIT MATTERS | Training settings move shortcut use even when the data rules the shortcut out |
| NO SIMPLICITY BIAS HERE | This dataset cannot answer the question |

A DATA outcome is also labelled GRADED or CLIFF. GRADED means shortcut use already rises between
90% and 99% agreement. CLIFF means it appears only at 100%, where the data stops distinguishing
the two clues. A cliff shows that an undetermined problem is resolved by the learner's bias. It
does not show that the agreement rate controls shortcut use across its range.

## Decisions (Mike, 2026-12-11)

1. **Agreement levels:** 0.90, 0.95, 0.99, 1.0. These give 2,000, 1,000, 200 and 0 conflict
   examples in 20,000 training examples.
2. **Decay values:** 0, 1e-4, 1e-3, 1e-2, 3e-2, 1e-1, 3e-1, 1. This is A's set plus 3e-2 and
   3e-1, to cover the region between 0.01 and 1 where A moved.
3. **Seeds:** 100-109, not A's seeds 0-9. With new seeds, the 0.95 cells are an independent
   replication of A's six shared decay values. Pilot seeds 1000 and 1001 are never scored.
4. **Admission rule:** changed from A (see "Admission rule"). A's fixed 99% rule would select on
   the outcome at agreement 0.99, because a model that uses only the shortcut reaches 99% there.
5. **Effect sizes, not rank tests.** Every effect is stated in accuracy points, with a size
   floor and a noise floor. A's negative control failed on a 0.16-point change because a
   Spearman test has no size floor.
6. **Graded statistic S1b added.** S1 compares only the endpoints 0.90 and 1.0, so it cannot
   tell a graded effect from a cliff at 1.0. S1b compares 0.90 with 0.99.

Three choices were made by Claude while writing the script and confirmed by Mike on 2026-12-11:

- The run is NOT SCORABLE if any agreement level has fewer than two admitted decay values. The
  earlier draft applied this per statistic. One rule for the whole run is simpler to audit.
- The non-monotone anomaly fires when a level mean rises by more than 1 point as agreement
  rises. A strict rule would fire on seed noise between levels that are equal.
- The memorization flag applies at agreement below 1.0 only. At 1.0 there are no conflict
  examples to memorize.

## Prior art

Searched 2026-12-11. Abstract-level or summary-level reading unless stated.

- **Khanh & Hoa 2026, *Norm-Hierarchy Transitions in Representation Learning: When and Why
  Neural Networks Abandon Shortcuts*, arXiv 2603.07323.** The closest work found. Read through a
  fetch-tool summary of the full text, 2026-12-11. On Coloured CIFAR-10 with a six-layer CNN it
  reports a weight-decay sweep at correlation 0.95 (seven values) and a correlation sweep at
  decay 0.1 (0.5, 0.8, 0.95, 1.0; 3 seeds per point). Reported: weak decay leaves shortcuts in
  place, intermediate decay leads to a delayed move away from them, strong decay suppresses
  learning; shortcut reliance rises with correlation, and at 1.0 the model never moves to the
  real features (clean accuracy 10.2%). It also cites a 28-run joint decay-by-correlation
  diagram without listing the grid. Its seed counts are small (1 to 4), the weight-decay sweep
  states no seed count, and "shortcut reliance" has no formal definition in the text. **What
  this means for A2:** the two one-factor sweeps are not new. A2 adds a fully crossed design
  with 10 seeds per cell, the 0.99 level, pre-registered size and noise floors, and the
  graded-versus-cliff test. Its intermediate-decay result is in the same direction as A's
  finding at decay 0.1.
- **Kirichenko, Izmailov & Wilson 2022, *Last Layer Re-Training is Sufficient for Robustness to
  Spurious Correlations*, arXiv 2204.02937.** Search excerpt only. Section 4.2 builds Shah-style
  datasets at 100%, 99% and 95% spurious correlation and reports worst-group performance at
  each. Relevant to S1b. Not read in full; read before any public claim.
- **Qiu, Kuang & Goel 2024, *Complexity Matters: Dynamics of Feature Learning in the Presence of
  Spurious Correlations*, arXiv 2403.03375.** Search excerpt only. Studies how the simplicity of
  a spurious feature slows core-feature learning when the correlation is not perfect.
- Shah et al. 2020, *The Pitfalls of Simplicity Bias in Neural Networks*, arXiv 2006.07710.
  Abstract checked 2026-12-08. The slab setup with both features fully predictive is in the
  paper body (not re-read). A2 at agreement 1.0 is that setting.
- Sagawa, Raghunathan, Koh & Liang 2020, *An Investigation of Why Overparameterization
  Exacerbates Spurious Correlations*, arXiv 2005.04345. Abstract checked 2026-12-08. Two
  properties of the training data drive the effect: the proportion of majority to minority
  groups, and the signal-to-noise ratio of the spurious correlation. The cause is an inductive
  bias toward memorizing fewer examples. A2's agreement sweep is the majority/minority
  proportion. The memorization mechanism is a direct threat to A2's reading (see gate 2).
- Sagawa, Koh, Hashimoto & Liang 2019/2020, arXiv 1911.08731. Checked 2026-12-05: strong L2 with
  group DRO raises worst-group accuracy. The abstract makes no claim for plain ERM.
- Bombari & Mondelli 2025, arXiv 2502.01347. Checked 2026-12-05 (abstract): in ridge regression,
  spurious reliance increases with regularization over part of the range.
- Geirhos et al. 2020, *Shortcut Learning in Deep Neural Networks*, and D'Amour et al. 2020, on
  underspecification. Cited from memory, not checked.

## Run record

- Author: Claude Code, run natively on Mike's Mac
- Independent checker: Kolmogorov
- Code path: `shortcut_reliance/a2_data_vs_fit.py` (written by Claude in the chat session, 2026-12-11)
- Seeds: scored 100-109; pilot 1000, 1001; bootstrap seed 12345; permutation seed 54321
- Compute: Mac CPU, one thread per run, in A's environment (Mike, 2026-12-11). Estimate: 560 runs
  at about 5.5 s each on 12 workers, about 5 minutes. No paid compute.
- Environment pin: `requirements_A.lock`, Python 3.12
- Checks done before the lock (2026-12-11, chat cloud workspace, no scored seed used):
  - Scoring code tested on synthetic rows for each outcome in the decision table.
  - Code path tested end to end with 50 training steps on seeds 1000 and 1001. Models at 50
    steps are essentially untrained, so the test metrics carry no information about the result.
  - Pilot on seed 1000, training accuracy only: see the pilot note at the end of this file.

---

## Experiment A2

**Question.** When a simple shortcut and a complex true feature are both available, is the amount
of shortcut use set mainly by how well the training data rules the shortcut out (the agreement
rate), or by the fit regime (the weight decay)?

**Two claims, tested together.**

- **C-data:** the agreement rate controls shortcut use. Shifted accuracy falls as agreement rises
  toward 1.0.
- **C-fit:** weight decay controls shortcut use when the data already rules the shortcut out
  (agreement ≤ 0.99).

A third reading is the **tie-breaker**: weight decay moves shortcut use only at agreement 1.0,
where the data does not decide between the features.

**Data.** As in A, with one change: the training agreement p is a sweep variable. 20 inputs,
binary y, 20,000 training and 5,000 per test set.

- x1, the shortcut: sign(x1) agrees with y with probability p; |x1| ~ U[0.1, 1.0].
- x2, the true feature: the A 5-slab coordinate (centres -1, -0.5, 0, 0.5, 1; half-width 0.2).
- 18 noise dimensions, N(0, 1).
- Test sets, drawn in this order after the training set:
  1. IID: agreement p.
  2. Shifted: agreement 0.5 (x1 independent of y). **Primary metric.**
  3. Conflict: agreement 0.0 (x1 always points to the wrong label). Secondary metric. Accuracy
     here runs from 0 (the model follows x1 only) to 1 (the model follows x2 only).

**Model and training.** As in A: MLP 20-256-256-1, ReLU, binary cross-entropy, AdamW, learning
rate 1e-3, batch 256 with replacement, 10,000 steps, decoupled decay on every parameter.

**Sweep.** 4 agreement levels × 8 decay values × 10 seeds = 320 main runs. With the controls,
560 runs.

**Admission rule.** A cell (agreement p, decay d) is admitted if all ten seeds reach a training
accuracy of at least (the fraction of that seed's training examples where x1 agrees with y) −
0.005. In plain words, the model must fit at least as well as the shortcut alone. The rule removes
failed optimization, and it does not remove a model because it uses the shortcut. Excluded cells
are reported.

### Statistics and pass marks

All bootstrap intervals use 10,000 resamples. The bootstrap resamples seeds with replacement inside
each cell and uses percentile intervals. "Points" means percentage points of accuracy. The "level
mean" at agreement p is the mean of the cell means over that level's admitted decay values.

**Noise floor.** For each agreement level, the decay labels are permuted across the admitted runs
of that level, 10,000 times. Each permutation gives a value of the decay range Δ (defined below).
The 95th percentile of those values is the noise floor N_p. A decay effect must exceed both N_p
and the size floor.

| # | Statistic | Definition | Pass mark (final, Mike 2026-12-11) |
|---|---|---|---|
| S1 | Agreement effect E | Level mean of shifted accuracy at p = 0.90 minus at p = 1.0 | E ≥ 10 points, and the lower end of the 95% interval ≥ 5 points |
| S1b | Graded statistic G | Level mean of shifted accuracy at p = 0.90 minus at p = 0.99 | "GRADED" if G ≥ 3 points and the lower end of the 95% interval > 0. Otherwise "CLIFF". Read only when S1 passes |
| S2 | Decay range Δ_p, for p ≤ 0.99 | Highest minus lowest cell-mean shifted accuracy across admitted decay values at level p | "Decay matters at p" if Δ_p ≥ 3 points AND Δ_p > N_p |
| S3 | Decay range Δ_1.0 | The same statistic at p = 1.0 | "Decay matters at 1.0" if Δ_1.0 ≥ 3 points AND Δ_1.0 > N_1.0 |
| S4 | Direction at p = 1.0 (secondary) | Spearman ρ between decay rank and shifted accuracy at p = 1.0, with bootstrap interval | Reported only. No pass mark |

### Decision rule (fixed before the run)

| S1 passes? | S2: decay matters at any p ≤ 0.99? | S3: decay matters at 1.0? | Outcome |
|---|---|---|---|
| Yes | No | No | **DATA**: the agreement rate controls shortcut use. Weight decay has no material effect |
| Yes | No | Yes | **DATA + TIE-BREAKER**: the data controls, and decay moves shortcut use only where the data leaves the choice open. S4 gives the direction |
| any | Yes | any | **FIT MATTERS**: decay moves shortcut use even when the data rules the shortcut out. C-fit is supported at those levels |
| No | No | any | **NO SIMPLICITY BIAS HERE**: the model does not move to the shortcut even at p = 1.0. The data-versus-fit question cannot be answered with this dataset |

S1 fails if E < 10 points or the lower end of its interval is < 5 points. When S1 passes, the
outcome also carries the S1b label, GRADED or CLIFF. The run is **NOT SCORABLE** if any agreement
level has fewer than two admitted decay values.

### Gates

| Gate | Check | Pass rule |
|---|---|---|
| 2, score dependence | Shifted and conflict accuracy depend on the model's use of x1 relative to x2. Report, per cell: shifted accuracy with x1 zeroed, IID accuracy with x1 permuted and with x2 permuted, first-layer weight norm on x1, x2 and the mean noise column. **Memorization check** (p < 1.0 only): if a cell has mean training accuracy ≥ 99% but mean IID accuracy with x2 permuted is within 2 points of p, the model fits the conflict examples by memorization, not by x2 (Sagawa et al. 2020b). Flag every such cell. | Reported. A flagged cell is an audit trigger (gate 6) before interpretation |
| 3, negative control | x1 agreement 0.5 in training, all 8 decay values, seeds 100-109. The admission rule is not applied | Range of cell-mean shifted accuracy across decay values < 1 point |
| 3, positive control | x2 replaced by N(0, 1) noise, at p = 0.95 and p = 1.0, all 8 decay values. The admission rule is not applied | Mean shifted accuracy in [0.45, 0.55] in every cell |
| 4, dumbest baseline | Logistic regression on the raw 20 inputs (scikit-learn defaults, C = 1), per agreement level, seeds 100-109 | Report MLP minus baseline shifted accuracy per cell. No numeric gate |
| 5, clean copy | Re-run from a fresh checkout of the pre-registration commit, in the same environment | Tolerance 0 (A reproduced bit-identically in this environment) |
| 6, anomaly | A level mean that rises by more than 1 point as agreement rises, a flagged memorization cell, or a control failure | Audit before interpretation |

**Replication note.** The cells at p = 0.95 and decay ∈ {0, 1e-4, 1e-3, 1e-2, 1e-1, 1} repeat A's
design with new seeds. Report them next to A's numbers. A difference of more than 2 points in any
shared cell mean is an audit trigger.

**By construction.** At p = 1.0 the training data cannot tell x1 and x2 apart, so any preference
comes from the learner. At p < 1, a model that fits the training set must use x2 or memorize the
conflict examples. The discovered parts are: how far shifted accuracy falls as p rises, whether
the fall is graded or a cliff, whether decay moves it at fixed p, and which mechanism fits the
conflict examples.

**What A2 cannot show.** A2 uses one synthetic dataset, one architecture and one optimizer. A
DATA outcome would say that, in this setup, the agreement rate matters more than weight decay. It
would not say that shortcuts are a property of the problem domain alone, and it says nothing
about language models. The learner's preferences decide which feature wins at p = 1.0.

**Second dataset before any public claim.** Colored MNIST, with color agreement swept at the same
four levels.

## Pilot note

Run 2026-12-11 in the chat cloud workspace (Linux x86_64, Python 3.13.18, torch 2.15.0+cpu; not
the run environment), seed 1000 only, 32 runs (every
agreement level × every decay value), training accuracy only. No test metric was computed.

- All 32 cells meet the admission rule.
- Training accuracy was 1.0000 in 28 cells. The four below 1.0000 were: p = 0.90 at decay 1
  (0.9992), p = 0.95 at decay 1 (0.9979), p = 0.99 at decay 0.3 (0.9978), and p = 0.99 at decay 1
  (0.9922, against a shortcut-agreement fraction of 0.9905 for that seed).
- Wall time: 24 to 37 s per run on 2 cores, 456 s for the 32 runs.

The pilot checks feasibility only. One seed does not show that all ten scored seeds will be
admitted.
