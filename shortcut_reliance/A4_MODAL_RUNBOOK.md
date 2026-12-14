# A4 Modal pilot handoff — 2026-12-14

Status: runner prepared, **not yet executed**. Author of science code: Claude Code.
Runner/reviewer: Kolmogorov. Infrastructure operator: Yes Man.

## Scope and approval

This commit preserves the author's `a4_colored_mnist.py` byte-for-byte and keeps the
pre-registration as DRAFT. The wrapper exposes only the 64 training-only pilot runs
(seeds 3000–3001). It deliberately has **no scored entrypoint**. `summarise()` must
not be called on a pilot: it computes held-out outcomes and requires scored controls.
After Mike's lock, a separate reviewed runner change can expose the 560-run sweep and
clean-copy repeat, preserving the author's primary scorer and adding coverage checks.

Before launch, Yes Man verifies active INFRA-0012 and its exact scope. GRANT-0025 is
coordination permission, not an authorization to spend or change infrastructure.

## Existing solution check

Reviewed `ai_research/shared_modal/{images,modal_experiment}.py`. That abstraction
requires a named volume and uses older/broad package ranges. A4 instead needs an
exact environment, no data upload, and a simple map over the already-written runner.
Use Modal's maintained native Image/App/function/map primitives, not a new framework.

## Invocation (Yes Man only)

From a **clean checkout** at the handoff's full SHA:

```
modal run shortcut_reliance/a4_modal.py --expected-sha <FULL_SHA>
```

No deployment, cron, external secrets, named volumes, or automatic retries. Inputs
are the pinned source/lock files only. MNIST is fetched from the public torchvision
mirror inside the remote image, checked using the author's MD5 gate, and SHA-256
values returned in `manifest.json` and final JSON. No dataset crosses the relay.

- GPU: T4 only; max 10 containers; one run at a time per container.
- GPU task timeout: 600 s (tighter than the proposed 2 h ceiling).
- Resources: CPU request/limit 1; memory request/limit 4096 MiB.
- Automatic application retries: zero. Platform-level failure behaviour still
  needs operator review.
- 64 complete pilot specs unchanged. First spec is timed alone, retained in the
  result, then remaining 63 mapped. No extra seeds or shortened scientific runs.
- Package pins: requirements_A.lock, including torch 2.15.0, numpy 2.5.5,
  scipy 1.18.1, scikit-learn 1.9.1. Python 3.12; base image tag
  nvidia/cuda:12.8.1-runtime-ubuntu24.04. This tag and wheel availability/CUDA
  compatibility are **not remotely validated yet**. Record resolved image ID,
  SDK version, driver, GPU, CUDA/cuDNN and package list before any scored lock.
  Do not silently substitute versions or an unsupported GPU if build fails.

## Cost and failure handling

The author's 15–40 seconds per GPU run is unmeasured. Do not quote it as a benchmark.
The wrapper uses a conservative planning rate of $0.00020/container-second plus a
$2 reserve. Its 64 × 600s timeout envelope is **$9.68 estimated**, not actual usage
and not a provider-enforced budget. Image build, startup, platform retries and idle
billing can differ. Yes Man must confirm rates and maintain the **$15/invocation
operational ceiling**. If this cannot be bounded under the active ledger, stop and
ask; do not launch assuming a projection is a hard cap.

Results are streamed and fsynced per completed run into a new local `/tmp/a4-pilot-*`
directory, outside the clean checkout. Archive this directory and Modal logs into
an approved persistent result store promptly, including on failure. Partial rows
are not a completed pilot; the wrapper rejects duplicates, missing IDs, nonfinite
metrics and test-metric leakage. Failed runs are not silently retried. Return the
failure and cost before deciding whether to rerun.

Required handback: app ID, pinned commit/source hashes, exact command, GPU type,
per-run/total wall time, actual billed Modal cost (or explicitly unavailable, not
an estimate labelled actual), all four MNIST SHA-256s, pilot JSON and logs, image ID,
package/driver/CUDA info, and any failures. GPUs should scale to zero at completion;
stop the app if anything remains active. Do not delete volumes or data.

## Review findings before scored lock

1. A2 primary bootstrap and pooled-label permutation ignore shared-seed dependence.
   Retain the unchanged primary result for replication; propose a paired-seed
   sensitivity analysis before lock rather than silently replacing the scorer.
2. Colour removal duplicates the image in both channels, changing total intensity
   and creating out-of-distribution inputs. It is a diagnostic, not isolated proof
   that colour is the causal mechanism.
3. The same-digit shape swap is suggestive of exemplar dependence, not uniquely
   diagnostic of memorization: differing handwriting difficulty can matter.
4. The nominal positive control is a chance-performance check on independent test
   labels, not a planted successful recovery of the full S1/S2 mechanism. Describe
   its limited scope; do not overclaim that gate 3 alone validates the mechanism.
5. Scored wrapper must run cheap baselines first and validate full expected rows and
   baselines before calling summarise. Current author's local CLI runs baselines
   after CNN and does not independently validate full control coverage.
6. Confirm N=20,000, 14×14/CNN, pass marks/decision table/replication rule,
   reported-only memorization predictions, compute environment, checker and 0.5pp
   GPU cell-mean reproduction tolerance. Pilot feasibility is not a scored lock.
7. GPU pilot is the first real CUDA/package test. Deterministic convolution support,
   the pinned CUDA wheel and memory use cannot be established by static tests.

## Local verification

`python3 -m unittest discover -s shortcut_reliance -p test_a4_modal.py -v`

17 dependency-free tests passed initially: author grid sizes/seeds, pilot early
return, row integrity, training-only outputs, numeric validity, resource settings,
budget arithmetic and clean pinned checkout rejection. These use a Modal mock and
AST-extract only the author's run-grid definitions. They do **not** verify Modal
serialization, image construction, dependency availability, CUDA or real training.
Author script SHA-256: `74a927d99a9537db190ce2cab81c389a0b9878f4353a90be2095ee30e8cc6471`.

## Pilot decision policy and second review

Before any pilot observation: this pilot checks package/CUDA execution, runtime,
cost, finite training metrics, complete grid coverage and training admission
feasibility only. It cannot authorize a scored run. No automatic changes to N,
architecture, steps, learning rate, decays, seeds or pass marks are permitted.
Any failed runtime/budget/integrity check stops execution. Low training accuracy
is reported per cell; it does not cause retuning or seed selection. All 64 rows,
including failures/poor fits, must be retained. Any proposed design amendment
requires Mike's decision and a new explicit draft before the scored lock.

Second read-only review found no additional pilot-blocking science defect. The
wrapper already addresses warm-container cuBLAS config, single-GPU mapping,
checkpointing and grid validation. T4 has no TF32 support; no science-script
change is needed for the T4-only pilot. Do not add p=0.5 pilot specs silently.
Added an explicit CUDA device note and prepared-cache hash to avoid misleading
CPU metadata. The NPZ hash is provenance of that artifact, not necessarily a
cross-build canonical content hash (ZIP timestamps can differ).

Before scored launch: enforce the downloaded SHA-256 pins; distinguish the
primary decision-based replicates_A2 flag from completed research gates; treat
negative-control failure as an audit rather than retuning the threshold. Keep
GPU tolerance exactly as Mike locks it; do not assume determinism guarantees
cross-driver bit identity. Paired-data resampling concerns are real, but the
direction/size of bias is not established merely by static code inspection.
Overlapping dataset subsets make intervals conditional on the fixed MNIST pool;
this alone does not establish that independently seeded draws are dependent.
