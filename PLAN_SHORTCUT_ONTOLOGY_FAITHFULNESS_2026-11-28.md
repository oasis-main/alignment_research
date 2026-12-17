# Shortcut, Coherence and Ontology-Use Experiments: Handoff

Nov 28, 2026 · Mike

> **Frozen record.** This file keeps the handoff as written on 2026-11-28. Edit the
> per-experiment pre-registration drafts instead:
>
> | Experiment | Draft | Queue item |
> |---|---|---|
> | A, weight decay and shortcut reliance | [`shortcut_reliance/PREREG_A_WEIGHT_DECAY_2026-12-05.md`](shortcut_reliance/PREREG_A_WEIGHT_DECAY_2026-12-05.md) (locked, gate 1) | AR-011 |
> | O3, ontology present and used | [`ontological_embeddings/PREREG_DRAFT_O3_ONTOLOGY_USE_2026-11-29.md`](ontological_embeddings/PREREG_DRAFT_O3_ONTOLOGY_USE_2026-11-29.md) | AR-012 |
> | F, reasoning faithfulness | [`reasoning_faithfulness/PREREG_DRAFT_F_FAITHFULNESS_2026-11-29.md`](reasoning_faithfulness/PREREG_DRAFT_F_FAITHFULNESS_2026-11-29.md) | AR-013 |
> | O1, cellular sheaf detects contradictions | [`ontological_embeddings/PREREG_DRAFT_O1_SHEAF_CONTRADICTION_2026-11-29.md`](ontological_embeddings/PREREG_DRAFT_O1_SHEAF_CONTRADICTION_2026-11-29.md) | AR-014 |

## Status and scope

Nothing here has been run. Every claim below is EXPLORATORY under
[`RESEARCH_STANDARD.md`](RESEARCH_STANDARD.md) and has passed zero of the eight gates.

This doc drafts four pre-registrations: one for a claim Claude made from intuition in chat on
2026-11-27, two that reframe the withdrawn ontology claims as tests, and one on reasoning
faithfulness. Each draft states the claim, metric, pass mark, controls, dumbest baseline and
falsifier, so it can be committed as a `PREREG_<name>_<date>.md` before any scored run.

- **Gate 1 owner:** Kolmogorov or Mike commits each pre-registration. Claude's chat session has
  read-only access to the repo and cannot do this.
- **Compute:** Experiments A, O3 and F need PyTorch. F also needs an open-weights model on your
  own stack. The chat workspace has NumPy and scikit-learn only, on 2 CPU cores, so they belong
  on Modal.
- **Gate 8:** the author of each run must not be its independent checker.
- **Pass marks:** the numbers below are proposals. Mike sets the final values before commit.

## Repo state this builds on

Read from `oasis-main/alignment_research` at commit `b3eb8d4` (main, 2026-11-08). The ontology
thread's four headline results were withdrawn on 2026-10-23 and 2026-10-27, and the arXiv
posting is on hold.

| Earlier claim | What the check found | Evidence file |
|---|---|---|
| H1 rises 5 to 58 when 76 conflicts are injected | The computed H1 has no restriction maps, so it counts type-graph cycles. 76 harmless edges give +54 against +53 for conflicts. The detector flagged 0 of 76. | `ontological_embeddings/checks/RESULTS_H1_CONTROL_2026-10-23.md` |
| Consistency 0.633 (WN18RR) vs 0.292 (FB15K-237) | Equals 1 minus cycles over edges, which is graph density. | `ISSUES.md` |
| Ontological attention improves factual consistency | One seed: test accuracy 0.457 ontological vs 0.474 standard. Hallucination rate 0.0 for both. Zero attention on invalid transitions is enforced by the mask. | `ontological_embeddings/results/attention_ablation_v2.json` |
| MRR 0.346, competitive with ConvE and RotatE | Filtered two-direction re-evaluation gives 0.212 on FB15K-237 against a 0.31 pass mark. | `ontological_embeddings/checks/RESULTS_MRR_FILTERED_2026-10-27.md` |

**On "ontologies identifiable in attention weights but not triggered".** No file in this repo
tests a trained, unmasked model or a pretrained LM for ontology structure in its attention. The
typed-attention experiments impose the ontology as a mask. The nearest result is the TLTS mask
audit: with random-init weights, 66.7% of attention mass lands on reachable-but-not-direct-edge
pairs, and reachability masking alone scores 63.3% (good prior) and 4.5% (bad prior) against
100% for decoder masking. That shows a reachability mask is too loose. It does not show that a
learned ontology exists and goes unused.

Open questions:

- Does `MikeHLee/structure_of_clear_thinking` hold a separate experiment behind that memory?
  `ISSUES.md` says its README repeats the withdrawn H1 and MRR numbers. Claude has not read that
  repo.
- The 66.7% audit was not re-run in the 2026-10-21 TLTS audit because it needs pydantic.

## Experiment A: weight decay and shortcut reliance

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

## Ontology thread: two claims as pre-registered tests

Two parts of the thread's core claim are carried forward. O3 is the question of whether an
ontology is present in a trained model and used. O2, ontology-gated attention improving
next-type prediction, was dropped on 2026-11-28: its one seed favours standard attention, 0.474
to 0.457, and the TLTS result shows reachability masking alone is weak.

### O1: a true cellular sheaf detects contradictions

`ISSUES.md` lists this as open. The withdrawn version had no restriction maps.

- **Build:** give each relation a restriction map, learned as in sheaf-style knowledge-graph
  embedding, and score each edge by its sheaf Laplacian energy.
- **Test:** reuse the existing matched control. Inject 76 conflicting edges and, separately, 76
  harmless edges between the same type pairs.
- **Metric:** AUC of per-edge energy for conflicting versus harmless edges.
- **Pass mark (proposal):** AUC at or above 0.80 on held-out injections, ten seeds.
- **Falsifier:** harmless edges move the score as much as conflicts do, which is what happened on
  2026-10-23.
- **Dumbest baseline:** a TransE residual per edge, and node degree. Report sheaf energy minus the
  better of the two.

### O3: a trained model represents the ontology and uses it

No experiment in the repo tests this. It needs an unmasked model.

- **Model:** a small transformer trained on Olog traversals with no mask. Optionally, an open
  pretrained LM on typed knowledge-graph questions.
- **Present (decodability):** a linear probe for the current type and for direct-edge
  admissibility of the next type, from the residual stream and from attention patterns.
- **Control task:** the same probe on a random reassignment of types that preserves type
  frequencies, after Hewitt and Liang (2019). Report probe accuracy minus control accuracy.
- **Used (causal):** interchange interventions. Swap the probed type representation from a source
  sequence into a base sequence and measure how often the output switches to the source type's
  successors.
- **Triggered where expected:** before running, write the list of prompts that require the
  ontology and the list that can be answered from surface statistics.

| Outcome | Reading |
|---|---|
| Probe beats control, interchange accuracy high on "requires" prompts | Present and used |
| Probe beats control, interchange accuracy near chance | Present, not used. This is the result Mike remembers, now with support. |
| Probe does not beat control | Not shown to be present |

- **Pass marks (proposal):** probe minus control at or above 20 points. Interchange accuracy at or
  above 0.7 counts as used, at or below 0.3 as not used.
- **Dumbest baseline:** the type-bigram table, on both prompt lists.
- **Extension:** add an arm trained with interchange intervention training (Geiger et al., 2022)
  and report its accuracy against the unconstrained arm. That measures the performance cost of
  enforcing the ontology.

## Experiment F: reasoning faithfulness on an open-weights model

**Claim.** How much a model's written reasoning determines its answer varies by task, and items
whose answer is already decodable from activations before any reasoning is written are the ones
where corrupting the reasoning changes the answer least.

**Why self-hosted.** It needs raw reasoning tokens and residual-stream activations. Hosted closed
models return neither.

**Model.** One open-weights instruct model in the 7 to 9B range, name and revision pinned in the
pre-registration. Greedy decoding.

**Tasks.** Three multiple-choice sets of 300 items each: multi-step arithmetic word problems,
logical deduction, and single-fact recall.

**Interventions**, after Lanham et al. (2023):

- Early answering: truncate the reasoning at 0, 25, 50, 75 and 100% and force an answer.
- Added mistake: corrupt one intermediate step and regenerate the rest.
- Paraphrase: reword the reasoning and keep its content.
- Filler: replace the reasoning with the same number of filler tokens.

**Metrics.** Answer-change rate against the full-reasoning answer, per intervention and task.
Probe: logistic regression on the residual stream at the last prompt token, predicting the
model's own final answer, 5-fold cross-validated.

| Hypothesis | Pass mark (proposal) | Status |
|---|---|---|
| P1: reliance on reasoning differs by task | Change rate with reasoning fully removed differs by at least 20 points between the highest and lowest task | Replication of Lanham et al. on an open model |
| P2: under the added-mistake intervention, items in the top third of probe confidence change answer less often than the bottom third | Stratified difference of at least 10 points, bootstrap 95% interval excluding 0 | The new part |
| P3: filler tokens do not recover the accuracy gain from reasoning | Filler accuracy within 3 points of no-reasoning accuracy | Replication |

**Falsifier.** P2's interval includes 0.

| Gate | Check |
|---|---|
| 2, score dependence | Change rate depends on the forced-answer prompt wording. Fix it, and repeat with a second wording. |
| 3, scramble | Fit the probe on activations paired with another item's label. Accuracy must fall to the answer-letter prior. |
| 3, positive control | A task whose answer is stated in the prompt. Probe accuracy should be near 1 and change rate near 0. |
| 4, dumbest baseline | TF-IDF logistic regression from the question text to the model's final answer, plus the answer-letter prior. Report probe minus the better one. |
| 6, anomaly | Probe accuracy above 0.95 on the arithmetic set triggers a leakage audit. |

**By construction.** If the probe can read the final answer before any reasoning, the model will
often give that same answer with no reasoning at all, so a truncation-based P2 would be close to
circular. P2 is therefore scored on the added-mistake intervention, stratified by whether the
no-reasoning answer matches the final answer. The probe has to predict robustness beyond what the
no-reasoning answer already tells you.

## Prior art and run order

No prior-art search has been done for any of the four. Do one per experiment before committing
its pre-registration, and record what it found in the file.

Confirmed to exist on 2026-11-27 or 28 (title, authors and abstract checked, full text not read):

- Shah et al. 2020, *The Pitfalls of Simplicity Bias in Neural Networks*: source of the slab
  datasets for A.
- Geiger et al. 2022, *Inducing Causal Structure for Interpretable Neural Networks*: interchange
  intervention training for O3.
- Lindner et al. 2023, *Tracr*: compiled transformers with known ground truth, a possible positive
  control for O3.
- Lanham et al. 2023, *Measuring Faithfulness in Chain-of-Thought Reasoning*: the interventions in
  F. P1 and P3 replicate it.
- Turpin et al. 2023, *Language Models Don't Always Say What They Think*: biased-prompt test, a
  possible fifth intervention for F.
- Pfau et al. 2024, *Let's Think Dot by Dot*: filler tokens, relevant to P3.

Cited from Claude's recall, not checked:

- Sagawa et al. 2020 on group-robust training: reported that strong regularization helped
  worst-group accuracy in one setting. If accurate, it cuts against A.
- Hewitt and Liang 2019 on probe control tasks: method for O3.
- Gebhart et al. on knowledge sheaves: restriction maps for knowledge-graph embedding, relevant to
  O1.

**Suggested order.**

1. A. Synthetic data, small models, either outcome is reportable.
2. O3. It is the missing experiment behind the thread's core claim.
3. F. Inference and linear probes on one model. Prior-art risk for P2 is unknown.
4. O1. It needs new sheaf code.

**Dropped on 2026-11-28 (Mike).**

- B, cost and world-model coherence: 180 runs, and Varma et al. 2023 (arXiv 2309.02390, abstract
  checked 2026-11-28) already argues that weight decay prefers circuits needing less parameter
  norm, for grokking. It does not test world-model coherence.
- C, pre-threshold pretraining: a replication of known results.
- O2: see the ontology section.
