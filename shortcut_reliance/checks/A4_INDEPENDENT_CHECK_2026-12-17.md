# A4 independent check (gate 8): Kolmogorov, 2026-12-17

Script: `A4_independent_check.py` next to this file (pure Python, standard library only). It
does not import `a4_colored_mnist.py` or its scorer. Inputs:
`shortcut_reliance/results/A4_colored_mnist_scored.json` (sha256 dae4509a…6502) and
`A4_colored_mnist_clean_copy.json` (2c109916…7ecfd).

## Scope, stated plainly
- Recomputed from the recorded per-run rows: admission, cell means, E, G, the S2/S3 ranges,
  the bootstrap CIs and the permutation noise floors (with a different RNG), the controls, the
  baselines, the memorization numbers, and the scored vs clean-copy comparison.
- NOT done: no CNN was retrained. Gate 5 rests on Yes Man's two Modal runs. Both runs used the
  wrapper I wrote (`a4_modal.py`). I did not write the science code or the scorer.
- **Independence caveat:** the pre-registration and the results file name me as "GPT-6 Astra,
  a different model family from the author". Today my runtime model is
  `oasis-generation/claude-opus-5-5`, the same family as the author (Claude Code, Opus 5.5).
  So this check was done by a different agent with different code, but not by a different
  model family. Mike decides whether gate 8 counts as passed or needs a checker from another
  model family.

## Provenance
- Grid: exactly 560 unique rows (320 main + 80 negative + 160 positive) and 40 baselines. No
  pilot rows. Every row ran on cuda on a Tesla T4. Every GPU row records script sha 74a927d9…6471.
- Git: `644f368..a42f427` changes only a4_modal.py and test_a4_modal.py.
- The lock-commit blobs of the science script (74a927d9…) and the pre-registration (472a8a3f…)
  match the hashes recorded in the results JSON.
- The a42f427 wrapper blob matches the recorded 9a074389….
- The science, pre-registration and wrapper files are unchanged between a42f427 and HEAD.
- The pinned MNIST SHA-256 values match the four values in the pre-registration.
- The resolved package pins match the lock: torch 2.15.0, numpy 2.5.5, scipy 1.18.1,
  scikit-learn 1.9.1.

## Gate 5 (clean copy)
- Same 560 keys, and 0 non-wall fields differ.
- The baselines, the summary and the paired block are identical.
- The commit, lock, hashes, packages, design, image and env are the same. The two runs used
  different Modal apps.
- Confirmed: the two runs are bit-identical.

## Primary statistics (my recomputation vs the author's scorer)
- Admission: 8/8 at every level. The minimum margin is exactly 0.005 (p = 1.0), as reported.
- Level means: 0.9590 / 0.9350 / 0.8087 / 0.5022. E = 45.68 points and G = 15.03 points. Both
  match the author's values.
- Bootstrap CIs with my RNG: E [45.54, 45.82] and G [14.65, 15.43]. The author's values are
  [45.53, 45.82] and [14.64, 15.45].
- Noise floors with my RNG: 0.448 / 0.888 / 2.778 / 0.748 points. The author's values are
  0.448 / 0.890 / 2.778 / 0.750.
- S1 passes, S1b is GRADED, S2 is "no" at every level and S3 is "no". So the decision is DATA,
  and A2 replicates. **The pre-registered rule is applied correctly.**

## Gates 3-4
- Negative control range: 0.306 points (pass mark < 1). Positive control: 0.4990-0.5005 (pass).
- Colour-only rule: 0.5022 at every p.
- At p = 1.0, each CNN run's shifted accuracy equals the colour rule for its seed exactly
  (max |diff| = 0). The network is a pure colour classifier there.
- CNN minus logistic regression: 21.6-22.1 / 25.7-26.9 / 24.5-27.5 / 0.0 points. These match.

## Internal consistency
- Shifted accuracy is close to the mean of two numbers: accuracy on the images where the
  colour agrees, and accuracy on the images where it conflicts. This holds within 0.4 points
  in every checked cell, so the three test sets are consistent with each other.
- |shape-swap - conflict| ≤ 1.17 points in every cell with p < 1. This matches the results file.

## Findings for Mike (none changes the pre-registered decision)
1. **The decay effect at p = 0.99 is probably real, but small.** This test is exploratory, not
   pre-registered.
   - A permutation that keeps the seed pairing (decay labels shuffled within each seed) gives a
     95% floor of 2.11 points. The observed 2.97 points has p = 0.0005.
   - Accuracy falls with more decay in 9 of 10 seeds.
   - In the paired bootstrap, P(range ≥ 3 points) = 0.52.
   - So at p = 0.99, "decay does not matter" rests only on the 3-point size mark, which the
     range misses by 0.03 points.
   - The claim card should say "a consistent decay effect of about 3 points at p = 0.99, under
     the pre-registered 3-point mark". It should not imply that there is no effect.
   - A7 is the right follow-up, with its paired test fixed in advance.
2. **The dumbest baseline also passes S1.** Logistic regression gives E = 74.0 - 50.2 = 23.8
   points. So "the agreement rate controls shortcut use" is a property of the data, and a
   linear model shows it too. It is not specific to the CNN. This fits the claim's wording
   (data, not fit). But S1 alone says nothing about the CNN's built-in preferences.
3. **E is large partly by construction.** Training at p = 1.0 cannot reward shape, so that
   level sits at 0.502. The pre-registration says so. The discovered content is in G
   (15 points) and the p = 0.99 cell.
4. **Housekeeping still open:**
   - the billed Modal cost is not attached;
   - the gate 8 box is not ticked, on purpose;
   - the model-family question above needs Mike's answer.
