# PRE-REGISTRATION DRAFT — O3: a trained model represents the ontology and uses it

> **Status: DRAFT, NOT A PRE-REGISTRATION.** Gate 1 of
> [`RESEARCH_STANDARD.md`](../RESEARCH_STANDARD.md) is not passed. Claim is EXPLORATORY.
> Queue item: AR-012 in the local `.swarm/queue.md` (not published).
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
- [ ] The "requires the ontology" and "surface statistics" prompt lists written and committed in this file.
- [ ] Optional pretrained-LM arm: model name and revision pinned, or arm removed.

## Prior art

Full search not done yet. Known starting points from the handoff:

- Hewitt and Liang 2019, probe control tasks. Cited from recall, not checked.
- Geiger et al. 2022, *Inducing Causal Structure for Interpretable Neural Networks*: interchange intervention training. Abstract checked.
- Lindner et al. 2023, *Tracr*: compiled transformers with known ground truth, a possible positive control. Abstract checked.

## Run record

- Author:
- Independent checker:
- Code path:
- Environment pin:
- Compute:
- Seeds:

---

## Draft: O3: a trained model represents the ontology and uses it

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
