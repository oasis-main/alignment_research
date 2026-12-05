# PRE-REGISTRATION — Experiment A: weight decay and shortcut reliance

> **Status: PRE-REGISTERED 2026-12-05 (gate 1).** The claim is EXPLORATORY until all eight gates of
> [`RESEARCH_STANDARD.md`](../RESEARCH_STANDARD.md) pass.
> Queue item: AR-011 in the local `.swarm/queue.md` (not published).
> Source: [handoff 2026-11-28](../PLAN_SHORTCUT_ONTOLOGY_FAITHFULNESS_2026-11-28.md).
> This file replaces `PREREG_DRAFT_A_WEIGHT_DECAY_2026-11-29.md`. A change to a pass mark, the
> decision rule or a design value below after this commit is a new pre-registration, and both
> get reported.

## Lock checklist

Mike set the pass marks and chose the options on 2026-12-05. Claude Code (the author) wrote this
file and committed it on Mike's instruction, before the scored run.

- [x] Prior-art search done. Results are in the "Prior art" section below.
- [x] Mike set the final pass marks: he accepted the proposed values without change.
- [x] Seeds fixed and listed.
- [x] Code path, environment pin and compute target recorded.
- [x] Author of the run named: Claude Code (Opus 5.5), session in `oasis-x`.
- [x] Independent checker for gates 3-5 named (gate 8): Kolmogorov.
- [ ] Decision rule copied into the claim card section of the result file. (Done at result time.)
- [x] Second dataset chosen: Colored MNIST (color is the shortcut). It is required before any
      public claim. It is not part of this run.

## Prior art

Search done 2026-12-05 (web search and arXiv abstracts; full texts not read).

- Shah et al. 2020, *The Pitfalls of Simplicity Bias in Neural Networks*: source of the slab
  datasets. Abstract checked 2026-11-27/28.
- Sagawa, Koh, Hashimoto & Liang, arXiv 1911.08731 (2019, rev. 2020), *Distributionally Robust
  Neural Networks for Group Shifts*. Checked 2026-12-05. A stronger-than-usual L2 penalty or
  early stopping, **combined with group DRO**, gave 10-40 point higher worst-group accuracy. The
  abstract makes no claim about weight decay under plain ERM. This experiment uses plain ERM, so
  the paper does not directly predict the sign here. A result in either direction does not
  contradict it.
- Bombari & Mondelli, arXiv 2502.01347 (2025), *Spurious Correlations in High Dimensional
  Regression: The Roles of Regularization, Simplicity Bias and Over-Parameterization*. Checked
  2026-12-05 (abstract). In ridge regression, the regularization strength that minimizes
  in-distribution test loss lies in an interval where the spurious-correlation measure increases.
  This supports the direction of the claim, for a linear model and over part of the range only.
- Hong, Papanikolaou & Parbhoo, arXiv 2503.17015 (2025), *Do regularization methods for shortcut
  mitigation work as intended?* Abstract checked 2026-12-05: regularizers can suppress causal
  features along with spurious ones. A search summary said that L1 and L2 increased dependence on
  the spurious feature in their experiments. That detail is from the summary, not checked in the
  paper.
- arXiv 2202.05189, *Understanding Rare Spurious Correlations in Neural Networks*. From a search
  summary, not checked: L2 regularization lowered a spurious score. This cuts against the claim,
  for rare spurious correlations.
- Varma et al. 2023 (arXiv 2309.02390): weight decay prefers circuits that need less parameter
  norm, for grokking. Abstract checked 2026-11-28.

Novelty read: the direction "more weight decay, more shortcut reliance" has theory support in a
linear model and mixed empirical reports. A clean MLP result on Shah slabs adds a controlled data
point. It is not a new phenomenon.

## Run record

- Author: Claude Code (Opus 5.5).
- Independent checker (gate 8): Kolmogorov.
- Code path: `shortcut_reliance/a_weight_decay.py`, at the commit that adds this file.
- Environment pin: `shortcut_reliance/requirements_A.lock` (pip freeze of the venv). Python
  3.12.4, torch 2.15.0, numpy 2.5.5, scipy 1.18.1, scikit-learn 1.9.1.
- Compute: Mike's Mac (arm64), CPU, one thread per run, 12 worker processes. No Modal and no paid
  compute.
- Scored seeds: 0-9 (data, initialization and minibatch order all use the run seed). Bootstrap
  seed: 12345.
- Pilot before the lock: seeds 1000 and 1001, main condition only, all six decay values. The pilot
  printed only training accuracy and wall time, and computed no test metric. Every pilot run
  reached at least 99.6% training accuracy. The pilot seeds are never scored.

---

## Experiment A: weight decay and shortcut reliance

**Claim.** When a simple spurious feature and a complex true feature both fit the training data,
raising weight decay increases reliance on the spurious one.

**Data** (synthetic, generated per seed). 20 input dimensions, binary label y, 20,000 train and
5,000 per test set.

- x1, the shortcut: sign(x1) agrees with y with probability 0.95 in training; |x1| ~ U[0.1, 1.0].
- x2, the true feature: a 5-slab coordinate in the style of Shah et al. (2020). Slab centres
  -1, -0.5, 0, 0.5, 1; half-width 0.2. y = 1 in slabs {-1, 0, 1}, y = 0 in {-0.5, 0.5}. x2
  determines y exactly but needs a piecewise decision rule.
- 18 noise dimensions, N(0, 1).
- Test sets: IID (agreement 0.95, same as train) and shifted (agreement 0.5, x1 independent of y).

**Model and sweep.** MLP 20-256-256-1, ReLU, binary cross-entropy. AdamW, learning rate 1e-3,
batch 256 sampled with replacement, 10,000 steps. Decoupled weight decay on every parameter
(weights and biases) at 0, 1e-4, 1e-3, 1e-2, 1e-1 and 1. Ten seeds per value.

**Admission rule.** A weight-decay value is scored only if all ten seeds reach 99% training
accuracy. Excluded values are reported.

**Metric.** Shifted-test accuracy. Secondary: IID accuracy drop when x1 is permuted across the
test set versus when x2 is permuted.

**Pass mark (final, Mike 2026-12-05).** All three must hold on the admitted values:

1. Spearman correlation between weight-decay rank and shifted accuracy (all admitted runs, ten
   per value) at or below -0.6.
2. The seed-bootstrap 95% interval (10,000 resamples, seeds resampled with replacement inside each
   decay value, percentile interval) lies entirely below 0.
3. Mean shifted accuracy drops by at least 5 points from the smallest admitted decay (decay 0 if
   admitted) to the largest admitted decay.

**Primary set (Mike 2026-12-05).** Admitted values only. The same statistics on all six values
are reported as secondary.

**Decision rule.**

- PASS: all three pass marks hold.
- FALSIFIED: the bootstrap interval includes 0, or the point estimate is positive. The claim is
  then logged as failed in `ISSUES.md`.
- NOT PASSED, NOT FALSIFIED: any other outcome (for example, the interval is below 0 but rho is
  above -0.6, or the drop is under 5 points). Reported as is; no claim.
- NOT SCORABLE: fewer than two admitted values, or the Spearman correlation is undefined (for
  example, every admitted run has the same shifted accuracy). Reported as is.

| Gate | Check | Pass rule (fixed now) |
|---|---|---|
| 2, score dependence | Shifted accuracy depends on x1 only through the model's learned weight on it. Report shifted accuracy with x1 zeroed and IID accuracy with x1 permuted, plus the first-layer weight norm on x1, x2 and the noise columns. | Reported; no numeric gate. |
| 3, negative control | Train with x1 agreement 0.5 (same sweep, same seeds). Weight decay should not move shifted accuracy. | Bootstrap 95% interval of Spearman includes 0. |
| 3, positive control | Replace x2 by N(0, 1) noise (same sweep, same seeds). Shifted accuracy should sit at 50%. The admission rule does not apply. | Mean shifted accuracy in [0.45, 0.55] at every decay value. |
| 4, dumbest baseline | Logistic regression on the raw 20 inputs (scikit-learn defaults, C = 1), seeds 0-9. Report MLP minus baseline shifted accuracy per decay value. | Reported; no numeric gate. |
| 6, anomaly | A non-monotone curve triggers an audit of the admission rule before any interpretation. | Audit before interpretation. |

**Second dataset before any public claim.** Repeat on Colored MNIST. One synthetic dataset is one
scale, which gate 6 treats as an audit trigger.

**By construction.** That x1 hurts under shift is built in. The discovered part is only the
direction of the weight-decay effect.
