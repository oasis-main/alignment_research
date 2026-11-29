# PRE-REGISTRATION DRAFT — Experiment A: weight decay and shortcut reliance

> **Status: DRAFT, NOT A PRE-REGISTRATION.** Gate 1 of
> [`RESEARCH_STANDARD.md`](../RESEARCH_STANDARD.md) is not passed. Claim is EXPLORATORY.
> Queue item: AR-011 in the local `.swarm/queue.md` (not published).
> Source: [handoff 2026-11-28](../PLAN_SHORTCUT_ONTOLOGY_FAITHFULNESS_2026-11-28.md).
> Edit this file. Do not edit the handoff.

## Before commit as `PREREG_<NAME>_<date>.md`

Mike or Kolmogorov completes each item, then renames this file and commits it before any scored run.

- [ ] Prior-art search done. Results recorded in the "Prior art" section below.
- [ ] Mike sets the final pass marks. Replace each "(proposal)" with the final value.
- [ ] Seeds fixed and listed.
- [ ] Code path, environment pin (lockfile or image digest) and compute target (Modal GPU type) recorded.
- [ ] Author of the run named: ______
- [ ] Independent checker for gates 3-5 named (not the author, gate 8): ______
- [ ] Decision rule copied into the claim card section of the result file.
- [ ] Second dataset (Waterbirds or colored digits) chosen and listed. It is required before any public claim.

## Prior art

Full search not done yet. Known starting points from the handoff:

- Shah et al. 2020, *The Pitfalls of Simplicity Bias in Neural Networks*: source of the slab datasets. Abstract checked 2026-11-27/28.
- Sagawa et al. 2020, group-robust training: reported that strong regularization helped worst-group accuracy in one setting. Cited from recall, not checked. If accurate, it cuts against A.
- Varma et al. 2023 (arXiv 2309.02390): weight decay prefers circuits that need less parameter norm, for grokking. Abstract checked 2026-11-28.

## Run record

- Author:
- Independent checker:
- Code path:
- Environment pin:
- Compute:
- Seeds:

---

## Draft: Experiment A: weight decay and shortcut reliance

**Claim.** When a simple spurious feature and a complex true feature both fit the training data,
raising weight decay increases reliance on the spurious one.

**Data** (synthetic, generated per seed). 20 input dimensions, binary label y, 20,000 train and
5,000 per test set.

- x1, the shortcut: linearly separable, agrees with y with probability 0.95 in training.
- x2, the true feature: a 5-slab coordinate in the style of Shah et al. (2020) that determines y
  exactly but needs a piecewise decision rule.
- 18 Gaussian noise dimensions.
- Test sets: IID (same as train) and shifted (x1 drawn independently of y).

**Model and sweep.** MLP, 2 hidden layers of 256, AdamW, fixed step budget. Decoupled weight
decay at 0, 1e-4, 1e-3, 1e-2, 1e-1 and 1. Ten seeds per value.

**Admission rule.** A weight-decay value is scored only if all ten seeds reach 99% training
accuracy. Excluded values are reported.

**Metric.** Shifted-test accuracy. Secondary: accuracy drop when x1 is re-randomized versus when
x2 is.

**Pass mark (proposal).** Spearman correlation between weight-decay rank and shifted accuracy at
or below -0.6, with a seed-bootstrap 95% interval excluding 0, and a drop of at least 5 points
from decay 0 to the largest admitted value.

**Falsifier.** The interval includes 0 or the sign is positive. The claim is then logged as
failed in `ISSUES.md`.

| Gate | Check |
|---|---|
| 2, score dependence | Shifted accuracy depends on x1 only through the model's learned weight on it. Confirm by zeroing x1 at test time. |
| 3, negative control | Set x1 agreement to 0.5 in training. Weight decay should not move shifted accuracy. |
| 3, positive control | Remove x2. Shifted accuracy should sit at 50%. |
| 4, dumbest baseline | Logistic regression on raw inputs, which can only use x1. Report MLP minus this. |
| 6, anomaly | A non-monotone curve triggers an audit of the admission rule before any interpretation. |

**Second dataset before any public claim.** Repeat on Waterbirds or a colored-digit task. One
synthetic dataset is one scale, which gate 6 treats as an audit trigger.

**By construction.** That x1 hurts under shift is built in. The discovered part is only the
direction of the weight-decay effect.
