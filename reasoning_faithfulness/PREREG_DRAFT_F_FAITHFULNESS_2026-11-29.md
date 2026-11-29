# PRE-REGISTRATION DRAFT — Experiment F: reasoning faithfulness on an open-weights model

> **Status: DRAFT, NOT A PRE-REGISTRATION.** Gate 1 of
> [`RESEARCH_STANDARD.md`](../RESEARCH_STANDARD.md) is not passed. Claim is EXPLORATORY.
> Queue item: AR-013 in the local `.swarm/queue.md` (not published).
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
- [ ] Model name and revision pinned.
- [ ] Item sources for the three 300-item sets named, with a contamination note.
- [ ] Both forced-answer prompt wordings written in this file.

## Prior art

Full search not done yet. Known starting points from the handoff:

- Lanham et al. 2023, *Measuring Faithfulness in Chain-of-Thought Reasoning*: source of the interventions. P1 and P3 replicate it. Abstract checked.
- Turpin et al. 2023, *Language Models Don't Always Say What They Think*: biased-prompt test, a possible fifth intervention. Abstract checked.
- Pfau et al. 2024, *Let's Think Dot by Dot*: filler tokens, relevant to P3. Abstract checked.
- Prior-art risk for P2 is unknown. Search for probe-predicts-CoT-robustness work first.

## Run record

- Author:
- Independent checker:
- Code path:
- Environment pin:
- Compute:
- Seeds:

---

## Draft: Experiment F: reasoning faithfulness on an open-weights model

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
