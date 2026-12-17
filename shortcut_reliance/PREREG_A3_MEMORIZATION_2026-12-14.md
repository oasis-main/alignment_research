# PRE-REGISTRATION — Experiment A3: does the network memorize the conflict examples at p = 0.99?

> **Status: PRE-REGISTERED 2026-12-14 (gate 1).** The claim is EXPLORATORY until all eight gates of
> [`RESEARCH_STANDARD.md`](../RESEARCH_STANDARD.md) pass.
> Queue item: AR-020 in the local `.swarm/queue.md` (not published).
> Follows: [`RESULTS_A2_DATA_VS_FIT_2026-12-13.md`](RESULTS_A2_DATA_VS_FIT_2026-12-13.md)
> (Experiment A2, DATA, GRADED). A3 tests the reading that the A2 gate 6 audit gave from
> indirect evidence. It does not change or re-score A2.
> Design written by Claude Code on 2026-12-14. Mike accepted the proposed pass marks and design
> choices on 2026-12-14 (chat session with Claude).
> This file replaces `PREREG_DRAFT_A3_MEMORIZATION_2026-12-14.md` (never committed). A change to
> a pass mark, the decision rule or a design value below after this commit is a new
> pre-registration, and both get reported.

## Lock checklist

Claude Code (the author) renamed this file and committed it with the script on Mike's
instruction of 2026-12-14, before the scored run.

- [x] Prior-art search done 2026-12-14. Results in "Prior art". Two close papers found.
- [x] Mike sets the final pass marks (2026-12-14: the proposals, unchanged).
- [x] Mike confirms the design choices in "Design choices" (2026-12-14: the proposals, unchanged).
- [x] Seeds fixed and listed: scored 200-209, pilot 2000-2001.
- [x] Code path recorded: `shortcut_reliance/a3_memorization.py`.
- [x] Compute target and environment pin recorded: Mac CPU, `requirements_A.lock`, Python 3.12.
- [x] Author of the run named: Claude Code on Mike's Mac.
- [x] Independent checker for gates 3-5 named: Kolmogorov (GPT-6 Astra, a different model
      family from the author).
- [ ] Decision rule copied into the claim card section of the result file. (Done at result time.)
- [x] This file renamed and committed, with the script, before any scored run (2026-12-14).

## The experiment in plain words

In A2, a network trained on data where the easy clue (x1) was right 99% of the time fitted all
its training examples, but it did not learn the hard clue (x2). The A2 audit concluded that the
network learned the 200 exceptions one by one (memorization) and used the easy clue everywhere
else. That conclusion came from indirect signs: weight sizes and accuracy after shuffling one
input. A3 tests it directly.

A3 asks three questions:

1. **Does the network memorize?** Look at the 200 exception examples in the training set. A
   memorizing network gets them right in training but gets new exceptions wrong. If its
   training answers on the exceptions also collapse when the 18 noise columns are shuffled,
   it used the noise to tell those examples apart.
2. **Does removing the noise columns stop the memorization?** With fewer columns to memorize
   through, the network may have to learn x2 instead.
3. **Does the number of exceptions or their fraction decide?** At 1,000 exceptions (A2's p =
   0.95) the network learned x2. A3 gives the network 1,000 exceptions at p = 0.99 by using a
   training set five times larger.

**Why we are running it.** A2's result says the training data decides whether a network uses a
shortcut. The mechanism decides what that means in practice. If the network memorizes a small
number of counter-examples, adding counter-examples beyond some count fixes the problem and
adding input dimensions makes it worse. If the network does something else, the A2 audit is
wrong and the A2 result file must be corrected.

## Design

As in A2, unless stated here.

**Data.** `make_data` from `a2_data_vs_fit.py`, with two new parameters: the number of noise
columns K and the set size N. With K = 18 the random draws are identical to A2's function.

**Grid.**

| Factor | Values |
|---|---|
| Agreement p | 0.95, 0.99 |
| Noise columns K | 18, 4, 0 |
| Training-set size N | 20,000; 100,000 |
| Weight decay | 0, 0.1 |
| Seeds | 200-209 (scored), 2000-2001 (pilot, never scored) |

2 × 3 × 2 × 2 × 10 = 240 scored runs, plus 40 control runs. The cell (p = 0.99, K = 18,
N = 20,000) repeats A2's setting with new seeds and is the **reference cell**.

**Training length.** Equal epochs, not equal steps: 10,000 steps at N = 20,000 and 50,000 steps
at N = 100,000 (128 passes over the data in both). Equal steps would give the large set fewer
passes, and fewer passes alone can reduce memorization.

**No admission rule.** A2 admitted a cell only if every seed fitted its training set. A3 does
not apply that rule. Whether the network fits its exceptions is a measured outcome in A3
(`conf_train_acc`), not a precondition. Training accuracy is reported for every cell.

**New measurements per run.**

| Name | Definition |
|---|---|
| `conf_train_acc` | Training accuracy on the conflict training examples (x1 disagrees with y) |
| `agree_train_acc` | Training accuracy on the other training examples |
| `conf_train_acc_noise_perm` | `conf_train_acc` after the noise block is shuffled across training rows (one row permutation for all K columns). Not defined at K = 0 |
| `conf_train_acc_x2_perm` | `conf_train_acc` after x2 is shuffled across training rows |
| `conflict_acc` | As A2: a fresh test set where x1 is always wrong |
| `shifted_acc` | As A2: primary metric of shortcut use |

A2's test-set scrambles and first-layer weight norms are also recorded for each run.

**How to read the measurements.** A network that learned x2 gets new exceptions right
(`conflict_acc` high) and keeps its training exceptions after the noise is shuffled. A network
that memorized through the noise gets its training exceptions right, gets new ones wrong, and
loses its training exceptions when the noise is shuffled.

### Statistics and pass marks

Bootstrap intervals use 10,000 seed resamples per cell, drawn independently in each cell,
percentile method, bootstrap seed 12345. "Points" means percentage points of accuracy. Each
statistic is computed per decay value. M1c and M2 must pass at both. M1 gives a status per
decay value, and the decision rule combines the two.

| # | Statistic | Definition | Pass mark |
|---|---|---|---|
| M1 | Memorization signature in the reference cell | Three parts: mean `conf_train_acc` ≥ 0.90; mean `conflict_acc` ≤ 0.10; mean `conf_train_acc_noise_perm` ≤ 0.20 | Status per decay value. **PASS**: all three parts hold. **NOT FITTED**: mean `conf_train_acc` < 0.90 (the network does not fit its exceptions). **FAIL**: mean `conf_train_acc` ≥ 0.90, but the second or third part does not hold |
| M1c | Contrast cell (p = 0.95, K = 18, N = 20,000) | Mean `conflict_acc` ≥ 0.80 and mean `conf_train_acc_noise_perm` ≥ 0.80 | Both hold. If this fails, the measurements do not separate the two mechanisms and the run is NOT SCORABLE |
| M2 | Noise removal | Mean `shifted_acc` at (p = 0.99, K = 0, N = 20,000) minus the reference cell | ≥ 10 points, and the lower end of the 95% interval ≥ 5 points |
| M3 | Count or fraction | Mean `shifted_acc` at (p = 0.99, K = 18, N = 100,000) minus the reference cell | COUNT if ≥ 10 points and the lower end ≥ 5 points. FRACTION if the whole interval lies within ±3 points. Otherwise UNRESOLVED. The final label is COUNT or FRACTION only if both decay values give that label; otherwise UNRESOLVED |
| M4 | K = 4 (reported only) | Mean `shifted_acc` at (p = 0.99, K = 4, N = 20,000) | Reported. No pass mark. Shows whether the change with K is graded |

### Decision rule

Apply the rows in order. The first row that matches gives the outcome.

| M1c | M1 status (decay 0, decay 0.1) | M2 | Outcome |
|---|---|---|---|
| Fails | any | any | **NOT SCORABLE**: the measurements cannot separate memorization from learning x2 |
| Passes | FAIL at one or both | any | **NOT MEMORIZATION**: the network fits its exceptions without memorization. The A2 audit reading is wrong. Correct the gate 6 section of the A2 result file |
| Passes | NOT FITTED at one or both, FAIL at neither | any | **EXCEPTIONS NOT FITTED**: at each NOT FITTED decay value, the network ignores its exceptions. It neither memorizes them nor learns x2. The A2 audit reading is wrong for those cells only. Correct the gate 6 section of the A2 result file for those cells. The M1 status at the other decay value is reported |
| Passes | PASS at both | Passes | **MEMORIZATION THROUGH NOISE**: the A2 audit reading is confirmed |
| Passes | PASS at both | Fails | **MEMORIZATION, NOT ONLY THROUGH NOISE**: the network memorizes, and it can do so through x1 and x2 values alone |

M3 adds the label COUNT, FRACTION or UNRESOLVED to every scorable outcome.

The EXCEPTIONS NOT FITTED row was added before the lock, on Mike's instruction of 2026-12-14.
The pilot showed that a run at decay 0.1 can ignore most of its exceptions (see "Pilot and code
check"). Without this row, that result would get the label NOT MEMORIZATION, which means "learned
x2". No pass mark changed.

### Gates

| Gate | Check | Pass rule |
|---|---|---|
| 2, score dependence | Report per cell: all new measurements, A2's scramble metrics, first-layer weight norms | Reported |
| 3, negative control | p = 0.5 in training (no shortcut), K = 18, N = 20,000, both decay values | `conf_train_acc_noise_perm` ≥ 0.95 at each decay (the network learns x2, so the noise does not carry the fit) |
| 3, positive control | x2 replaced by noise, p = 0.99, K = 18, N = 20,000, both decay values | `conf_train_acc` ≥ 0.90 and `conflict_acc` ≤ 0.10 at each decay (memorization is the only way to fit; the measurement must show it) |
| 4, dumbest baseline | Logistic regression on the raw inputs (sklearn defaults), per data cell, seeds 200-209 | Report `conf_train_acc` of the baseline. It cannot memorize, so its value should be near 0 |
| 5, clean copy | Re-run from a fresh checkout of the pre-registration commit | Tolerance 0 |
| 6, anomaly | The M1 status differs between the two decay values; reference cell differs from A2's (p = 0.99, decay 0 and 0.1) by more than 2 points of shifted accuracy; a control fails | Audit before interpretation |

**By construction.** With K = 0 and N = 20,000 the network has 2 inputs and 200 exceptions. It
can still separate the exceptions by their exact x1 and x2 values, so K = 0 does not make
memorization impossible. M2 tests whether it makes memorization costly enough to change the
outcome. The positive control can fit its exceptions only by memorization, so it calibrates M1.

**What A3 cannot show.** One synthetic task, one architecture, one optimizer. A3 tests the
mechanism behind A2's step at p = 0.99. It does not locate the step between p = 0.95 and 0.99.

## Design choices

Mike accepted all four on 2026-12-14.

1. Equal epochs (50,000 steps at N = 100,000), not equal steps.
2. Two decay values (0 and 0.1) instead of eight. A2 showed that decay moves shifted accuracy by
   less than 3 points, so A3 spends its runs on K and N.
3. The noise permutation shuffles whole rows of the noise block, which keeps the joint
   distribution of the noise and breaks only its link to each example.
4. Pass marks M1 to M3 as proposed.

Two clarifications were added by the author at lock time, because the draft did not state them:
the A2 admission rule does not apply (see "No admission rule"), and the M3 label must agree at
both decay values. One change was made on Mike's instruction after the pilot: the M1 status
NOT FITTED and the outcome EXCEPTIONS NOT FITTED (see "Decision rule").

## Prior art

Search done 2026-12-14 (web search). Two close papers found. A3's main question is not new.
A3 is a direct test of an existing account in A2's setting, plus the count-or-fraction test.

- **Bayat, Pezeshki, Dohmatob, Lopez-Paz & Vincent 2025**, *The Pitfalls of Memorization: When
  Memorization Hurts Generalization*, ICLR 2025, arXiv 2412.07684. **Closest.** The paper shows
  that a network trained by plain empirical risk minimization uses the spurious feature for the
  majority and memorizes the minority through example-specific noise. That is the outcome
  MEMORIZATION THROUGH NOISE. A3 adds: a test in A2's exact setting, a noise-column sweep (K),
  and the count-or-fraction test (M3).
- **Sagawa, Raghunathan, Koh & Liang 2020**, *An Investigation of Why Overparameterization
  Exacerbates Spurious Correlations*, ICML 2020, arXiv 2005.04345. A linear-model argument: the
  minimum-norm bias prefers to memorize a few minority examples over learning the core feature.
  The paper names the majority-to-minority proportion as a driver. That predicts FRACTION for M3.
- *Uncovering memorization effect in the presence of spurious correlations*, Nature
  Communications 2025, arXiv 2501.00961: minority examples are memorized by a small set of
  neurons. A3 does not test the neuron-level claim.
- Bombari & Mondelli 2024, *How spurious features are memorized*, ICML 2024: precise analysis for
  random-feature and NTK models.
- Background: Zhang et al. 2017 (networks fit random labels); Feldman 2020 and Feldman & Zhang
  2020 (memorization of rare examples); Arpit et al. 2017 (patterns first, noise later).

## Pilot and code check

- Pilot: `--pilot`, seeds 2000-2001, all 24 main cells, training accuracy and wall time only. No
  scored metric is computed. Result (2026-12-14): all 48 runs finished in
  88.6 s on 10 workers. 45 of 48 runs fitted the training set fully or within 0.2 points. One
  run in the reference cell at decay 0.1 (seed 2001) reached training accuracy 0.9900 with an
  x1-agreement fraction of 0.9889: the run fitted only about 22 of its 222 exceptions. In A2 at
  p = 0.99 and decay 0.1, 2 of 10 seeds also fitted only part of their exceptions (98 of 174 and
  188 of 212). So M1 at decay 0.1 can fail because the network ignores exceptions, not because it
  learns x2.
- Code check: the scoring path ran on seeds 9000-9001 with 20 training steps, to find crashes
  only. Those seeds are outside the scored and pilot sets, and the models were not trained.

## Run record

- Author: Claude Code on Mike's Mac
- Independent checker: Kolmogorov (GPT-6 Astra)
- Code path: `shortcut_reliance/a3_memorization.py`
- Command: `.venv/bin/python shortcut_reliance/a3_memorization.py --scored`
- Output: `shortcut_reliance/results/A3_memorization_scored.json`
- Seeds: scored 200-209; pilot 2000, 2001; bootstrap seed 12345; training-row scramble seed =
  run seed + 20,000; test-set scramble seed = run seed + 10,000
- Compute: Mac CPU, one thread per run, `requirements_A.lock`, Python 3.12. Pilot timing: about 6.5 s per
  run at N = 20,000 and about 32 s per run at N = 100,000. Estimate for the scored run: about 5 to
  6 minutes on 10 workers, plus the logistic baseline.
