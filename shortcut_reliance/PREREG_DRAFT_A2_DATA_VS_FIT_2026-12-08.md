# PRE-REGISTRATION DRAFT — Experiment A2: does the data or the fit regime control shortcut use?

> **Status: DRAFT, NOT A PRE-REGISTRATION.** Gate 1 of
> [`RESEARCH_STANDARD.md`](../RESEARCH_STANDARD.md) is not passed. Claim is EXPLORATORY.
> Queue item: AR-016 in the local `.swarm/queue.md` (not published).
> Follows: [`RESULTS_A_WEIGHT_DECAY_2026-12-05.md`](RESULTS_A_WEIGHT_DECAY_2026-12-05.md)
> (Experiment A, FALSIFIED). A2 is a new pre-registration. It does not change or re-score A.
> Values marked "(proposal)" are for Mike to set. Edit this file.

## Before commit as `PREREG_A2_<date>.md`

Mike or Kolmogorov completes each item, then renames this file and commits it before any scored run.

- [ ] Prior-art search done. The papers below were checked at abstract level 2026-12-05/08.
- [ ] Mike sets the final pass marks. Replace each "(proposal)" with the final value.
- [ ] Mike confirms the design choices in "Decisions for Mike".
- [ ] Seeds fixed and listed.
- [ ] Code path and environment pin recorded. Compute target: Mac CPU (as in A).
- [ ] Author of the run named: ______
- [ ] Independent checker for gates 3-5 named (not the author, gate 8): ______
- [ ] Decision rule copied into the claim card section of the result file.
- [ ] Second dataset listed: Colored MNIST with the same agreement sweep. Required before any
      public claim; not part of this run.

## Decisions for Mike

1. **Agreement levels:** 0.90, 0.95, 0.99, 1.0 (proposal). These give 2,000, 1,000, 200 and 0
   conflict examples in 20,000 training examples.
2. **Decay values:** 0, 1e-4, 1e-3, 1e-2, 3e-2, 1e-1, 3e-1, 1 (proposal). This is A's set plus
   3e-2 and 3e-1, to cover the region between 0.01 and 1 where A moved.
3. **Seeds:** 100-109 (proposal), not A's seeds 0-9. With new seeds, the 0.95 cells are an
   independent replication of A's six shared decay values.
4. **Admission rule:** changed from A (see "Admission rule"). A's fixed 99% rule would select on
   the outcome at agreement 0.99, because a model that uses only the shortcut reaches 99% there.
5. **Effect sizes, not rank tests.** A's negative control failed on a 0.16-point change, because
   a Spearman test has no size floor. A2 states every effect in accuracy points, with a size floor
   and a noise floor.

## Prior art

- Shah et al. 2020, *The Pitfalls of Simplicity Bias in Neural Networks*, arXiv 2006.07710.
  Abstract checked 2026-12-08: networks "can exclusively rely on the simplest feature and remain
  invariant to all predictive complex features." The slab setup with both features fully
  predictive is in the paper body (not re-read). A2 at agreement 1.0 is that setting.
- Sagawa, Raghunathan, Koh & Liang 2020, *An Investigation of Why Overparameterization Exacerbates
  Spurious Correlations*, arXiv 2005.04345. Abstract checked 2026-12-08. Two properties of the
  training data drive the effect: the proportion of majority to minority groups, and the
  signal-to-noise ratio of the spurious correlation. The cause is an inductive bias toward
  memorizing fewer examples. A2's agreement sweep is the majority/minority proportion. The
  memorization mechanism is a direct threat to A2's reading (see gate 2).
- Sagawa, Koh, Hashimoto & Liang 2019/2020, arXiv 1911.08731. Checked 2026-12-05: strong L2 with
  group DRO raises worst-group accuracy. The abstract makes no claim for plain ERM.
- Bombari & Mondelli 2025, arXiv 2502.01347. Checked 2026-12-05 (abstract): in ridge regression,
  spurious reliance increases with regularization over part of the range.
- Geirhos et al. 2020, *Shortcut Learning in Deep Neural Networks*, and D'Amour et al. 2020, on
  underspecification. Cited from memory, not checked. Both frame shortcut use as set by what the
  training data leaves undecided and by the learner's preferences.

## Run record

- Author:
- Independent checker:
- Code path: `shortcut_reliance/a2_data_vs_fit.py` (not written yet; extends `a_weight_decay.py`)
- Environment pin:
- Compute: Mac CPU, one thread per run. Estimate: 560 runs at about 5.5 s each on 12 workers,
  about 5 minutes. No paid compute.
- Seeds:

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

**Sweep.** 4 agreement levels × 8 decay values × 10 seeds = 320 main runs.

**Admission rule.** A cell (agreement p, decay d) is admitted if all ten seeds reach a training
accuracy of at least (the fraction of that seed's training examples where x1 agrees with y) −
0.005. In plain words, the model must fit at least as well as the shortcut alone. The rule removes
failed optimization, and it does not remove a model because it uses the shortcut. Excluded cells
are reported.

### Statistics and pass marks

All bootstrap intervals use 10,000 resamples. The bootstrap resamples seeds with replacement inside
each cell and uses percentile intervals. "Points" means percentage points of accuracy.

**Noise floor.** For each agreement level, the decay labels are permuted across the 80 runs of
that level, 10,000 times. Each permutation gives a value of the decay range Δ (defined below).
The 95th percentile of those values is the noise floor N_p. A decay effect must exceed both N_p
and the size floor.

| # | Statistic | Definition | Pass mark (proposal) |
|---|---|---|---|
| S1 | Agreement effect E | Mean shifted accuracy at p = 0.90 minus at p = 1.0, averaged over admitted decay values | E ≥ 10 points, and the lower end of the 95% interval ≥ 5 points |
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

S1 fails if E < 10 points or the lower end of its interval is < 5 points. Fewer than two
admitted decay values at any agreement level, or an excluded p = 0.90 or p = 1.0 level, makes the
run **NOT SCORABLE** for the statistics that need those cells.

### Gates

| Gate | Check | Pass rule (proposal) |
|---|---|---|
| 2, score dependence | Shifted and conflict accuracy depend on the model's use of x1 relative to x2. Report, per cell: shifted accuracy with x1 zeroed, IID accuracy with x1 permuted and with x2 permuted, first-layer weight norm on x1, x2 and the mean noise column. **Memorization check:** if a cell has training accuracy ≥ 99% but IID accuracy with x2 permuted is within 2 points of p, the model fits the conflict examples by memorization, not by x2 (Sagawa et al. 2020b). Flag every such cell. | Reported. A flagged cell is an audit trigger (gate 6) before interpretation |
| 3, negative control | x1 agreement 0.5 in training, all 8 decay values, seeds 100-109 | Range of cell-mean shifted accuracy across decay values < 1 point |
| 3, positive control | x2 replaced by N(0, 1) noise, at p = 0.95 and p = 1.0, all 8 decay values. The admission rule does not apply | Mean shifted accuracy in [0.45, 0.55] in every cell |
| 4, dumbest baseline | Logistic regression on the raw 20 inputs (scikit-learn defaults, C = 1), per agreement level, seeds 100-109 | Report MLP minus baseline shifted accuracy per cell. No numeric gate |
| 5, clean copy | Re-run from a fresh checkout of the pre-registration commit | Tolerance 0 (A reproduced bit-identically) |
| 6, anomaly | A non-monotone agreement curve, a flagged memorization cell, or a control failure triggers an audit before interpretation | Audit before interpretation |

**Replication note.** The cells at p = 0.95 and decay ∈ {0, 1e-4, 1e-3, 1e-2, 1e-1, 1} repeat A's
design with new seeds. Report them next to A's numbers. A difference of more than 2 points in any
shared cell mean is an audit trigger.

**By construction.** At p = 1.0 the training data cannot tell x1 and x2 apart, so any preference
comes from the learner. At p < 1, a model that fits the training set must use x2 or memorize the
conflict examples. The discovered parts are: how far shifted accuracy falls as p rises, whether
decay moves it at fixed p, and which mechanism fits the conflict examples.

**What A2 cannot show.** A2 uses one synthetic dataset, one architecture and one optimizer. A
DATA outcome would say that, in this setup, the agreement rate matters more than weight decay. It
would not say that shortcuts are a property of the problem domain alone. The learner's
preferences decide which feature wins at p = 1.0.

**Second dataset before any public claim.** Colored MNIST, with color agreement swept at the same
four levels.
