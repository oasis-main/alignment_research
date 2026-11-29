# PRE-REGISTRATION DRAFT — O1: a true cellular sheaf detects contradictions

> **Status: DRAFT, NOT A PRE-REGISTRATION.** Gate 1 of
> [`RESEARCH_STANDARD.md`](../RESEARCH_STANDARD.md) is not passed. Claim is EXPLORATORY.
> Queue item: AR-014 in the local `.swarm/queue.md` (not published).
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
- [ ] Held-out split of the injections defined (which of the 76 + 76 edges are held out per seed).

## Prior art

Full search not done yet. Known starting points from the handoff:

- Gebhart et al., knowledge sheaves: restriction maps for knowledge-graph embedding. Cited from recall, not checked.
- Matched control and its script: `ontological_embeddings/checks/h1_benign_edge_control.py` and `RESULTS_H1_CONTROL_2026-10-23.md`.

## Run record

- Author:
- Independent checker:
- Code path:
- Environment pin:
- Compute:
- Seeds:

---

## Draft: O1: a true cellular sheaf detects contradictions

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
