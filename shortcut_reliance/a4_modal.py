"""A4 locked pilot, scored and clean-copy Modal runner. Infrastructure execution belongs to Yes Man.

From a clean, pinned checkout, with the applicable active infrastructure approval verified by the operator:
    modal run shortcut_reliance/a4_modal.py --expected-sha <full-sha>

Scored and clean_copy entrypoints require lock 644f368 ancestry and unchanged science.
This wrapper preserves build_specs(), run_one() and summarise() unchanged. All data
are downloaded inside the remote image, never uploaded through the relay. No
secrets, named volumes, deployment, schedule, or automatic retries are used.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import time

import modal

HERE = Path(__file__).resolve().parent
DATA = "/a4-data"
SOURCE = "/root/a4_colored_mnist.py"
GPU = "T4"
MAX_GPUS = 5
GPU_TIMEOUT_S = 600
N_PILOT = 64
# Conservative planning rates, NOT a bill or a platform-enforced spending cap.
# Yes Man must verify current rates and account usage before launching.
GPU_CONTAINER_USD_S = 0.00020
OTHER_COST_RESERVE_USD = 2.0
INVOCATION_CEILING_USD = 15.0

LOCK_COMMIT = "644f368d6e171c3b048661bdefdad2c4834601e9"
PREREG_NAME = "PREREG_A4_COLORED_MNIST_2026-12-14.md"
SCIENCE_SHA256 = "74a927d99a9537db190ce2cab81c389a0b9878f4353a90be2095ee30e8cc6471"
PREREG_SHA256 = "472a8a3fc457f0d86cb03c6d89ac6634b7e09357c76b2d0e0eabc7bd247c48d0"
REQUIREMENTS_SHA256 = "eedf5a30b75b7e89271db3dae94219c04ef489a495cbe1c0a9e14926da84fb8b"
MNIST_SHA256 = {
    "train-images-idx3-ubyte.gz": "440fcabf73cc546fa21475e81ea370265605f56be210a4024d2ca8f203523609",
    "train-labels-idx1-ubyte.gz": "3552534a0a558bbed6aed32b30c495cca23d567ec52cac8be1a0730e8010255c",
    "t10k-images-idx3-ubyte.gz": "8d422c7b0a1c1c79245a5bcf07fe86e33eeafee792b84584aec276f5a2dbc4e6",
    "t10k-labels-idx1-ubyte.gz": "f7ae60f92e00ec6debd23a6088c31dbd2371eca3ffa0defaefb259924204aec6",
}
PILOT_MAX_SECONDS = 29.9
N_SCORED = 560
ALLOWED_RUN_PATHS = {"shortcut_reliance/" + name for name in
                     ("a4_modal.py", "test_a4_modal.py", "A4_MODAL_RUNBOOK.md")}
ACCURACY_KEYS = ("train_acc", "train_agree_frac", "conf_train_acc",
                 "conf_train_acc_shape_swap", "iid_acc", "shifted_acc", "conflict_acc",
                 "iid_acc_shapes_shuffled", "shifted_acc_colour_removed")
BASE_KEYS = tuple(f"{b}_{split}_acc" for b in ("colour_only", "logreg")
                  for split in ("iid", "shifted", "conflict"))


def scored_budget(completed_seconds=(), total=N_SCORED):
    """Measured-pilot projection with 50% timing headroom, checked between batches.
    Not a billing API or platform-enforced cap. No future batch after projection >$15.
    """
    values = list(completed_seconds)
    if len(values) > total or any(not math.isfinite(v) or v < 0 for v in values):
        raise ValueError("Invalid timing record")
    per_run = max([PILOT_MAX_SECONDS] + values) * 1.5
    estimate = (sum(values) + (total - len(values)) * per_run) * GPU_CONTAINER_USD_S
    estimate += OTHER_COST_RESERVE_USD
    if estimate > INVOCATION_CEILING_USD:
        raise ValueError(f"Projected invocation cost ${estimate:.2f} exceeds $15; stop")
    return estimate


def validate_hashes(actual, expected):
    if actual != expected:
        raise ValueError("Pinned file hash mismatch")


def verify_remote_files():
    expected = {SOURCE: SCIENCE_SHA256, "/root/" + PREREG_NAME: PREREG_SHA256,
                "/root/requirements_A.lock": REQUIREMENTS_SHA256}
    expected.update({f"{DATA}/{k}": v for k, v in MNIST_SHA256.items()})
    actual = {k: hashlib.sha256(Path(k).read_bytes()).hexdigest() for k in expected}
    validate_hashes(actual, expected)
    return actual


def validate_scored_rows(specs, rows):
    expected = [run_key(s) for s in specs]
    actual = [run_key(r) for r in rows]
    if len(set(expected)) != len(expected) or len(set(actual)) != len(actual) or set(actual) != set(expected):
        raise ValueError("Scored row coverage mismatch/duplicate")
    for r in rows:
        if r["pilot"]:
            raise ValueError("Pilot row in scored output")
        n = r["n_conf_train"]
        if type(n) is not int or not 0 <= n <= 20000:
            raise ValueError("Invalid conflict count")
        for k in ACCURACY_KEYS:
            value = r[k]
            if value is None and k in ("conf_train_acc", "conf_train_acc_shape_swap") and n == 0:
                continue
            if not isinstance(value, (int, float)) or not math.isfinite(value) or not 0 <= value <= 1:
                raise ValueError(f"Invalid scored metric {k}")
        if not math.isfinite(r["wall_s"]) or r["wall_s"] < 0:
            raise ValueError("Invalid scored runtime")


def validate_baselines(rows):
    expected = {(p, seed) for p in (.90, .95, .99, 1.0) for seed in range(300, 310)}
    actual = [(r["agree"], r["seed"]) for r in rows]
    if len(actual) != len(set(actual)) or set(actual) != expected:
        raise ValueError("Baseline coverage mismatch/duplicate")
    for r in rows:
        for k in BASE_KEYS:
            if not math.isfinite(r[k]) or not 0 <= r[k] <= 1:
                raise ValueError(f"Invalid baseline {k}")


def validate_budget(n_runs: int = N_PILOT) -> float:
    ceiling = n_runs * GPU_TIMEOUT_S * GPU_CONTAINER_USD_S + OTHER_COST_RESERVE_USD
    if ceiling > INVOCATION_CEILING_USD:
        raise ValueError(f"Timeout-envelope estimate ${ceiling:.2f} exceeds $15; stop")
    return ceiling


def run_key(row: dict) -> tuple:
    return tuple(row[k] for k in ("condition", "agree", "decay", "seed", "shape_free", "pilot", "device"))


def validate_rows(specs: list[dict], rows: list[dict]) -> None:
    expected = [run_key(s) for s in specs]
    actual = [run_key(r) for r in rows]
    if len(set(expected)) != len(expected) or len(actual) != len(set(actual)):
        raise ValueError("Duplicate run IDs")
    if set(actual) != set(expected):
        raise ValueError("Missing or unexpected pilot run IDs")
    allowed = set(specs[0]) - {"cache"}
    allowed |= {"train_acc", "train_agree_frac", "wall_s"}
    for row in rows:
        if not row["pilot"] or not set(row).issubset(allowed):
            raise ValueError("Pilot returned a non-training field")
        for k in ("train_acc", "train_agree_frac"):
            if not math.isfinite(row[k]) or not 0 <= row[k] <= 1:
                raise ValueError(f"Invalid {k}")
        if not math.isfinite(row["wall_s"]) or row["wall_s"] < 0:
            raise ValueError("Invalid runtime")


def verify_checkout(expected_sha: str) -> dict:
    root = HERE.parent
    def git(*args):
        return subprocess.check_output(["git", "-C", str(root), *args], text=True).strip()
    if len(expected_sha) != 40 or any(c not in "0123456789abcdef" for c in expected_sha):
        raise ValueError("Pass the full lowercase pinned commit SHA")
    if git("rev-parse", "HEAD") != expected_sha:
        raise ValueError("Checkout does not match the pinned SHA")
    if git("status", "--porcelain", "--untracked-files=normal"):
        raise ValueError("Use a clean checkout; refuse modified or untracked inputs")
    names = ["a4_colored_mnist.py", "a4_modal.py", "requirements_A.lock",
             "PREREG_A4_COLORED_MNIST_2026-12-14.md"]
    hashes = {}
    for name in names:
        git("ls-files", "--error-unmatch", f"shortcut_reliance/{name}")
        hashes[name] = hashlib.sha256((HERE / name).read_bytes()).hexdigest()
    subprocess.check_call(["git", "-C", str(root), "merge-base", "--is-ancestor", LOCK_COMMIT, expected_sha])
    changed = set(git("diff", "--name-only", LOCK_COMMIT, expected_sha).splitlines())
    if not changed.issubset(ALLOWED_RUN_PATHS):
        raise ValueError("Run commit changes files outside the locked allowlist")
    locked = subprocess.check_output(["git", "-C", str(root), "show", f"{LOCK_COMMIT}:shortcut_reliance/{PREREG_NAME}"])
    if locked != (HERE / PREREG_NAME).read_bytes():
        raise ValueError("Preregistration differs from lock commit")
    validate_hashes({k: hashes[k] for k in ("a4_colored_mnist.py", PREREG_NAME, "requirements_A.lock")},
                    {"a4_colored_mnist.py": SCIENCE_SHA256, PREREG_NAME: PREREG_SHA256,
                     "requirements_A.lock": REQUIREMENTS_SHA256})
    return {"commit": expected_sha, "lock_commit": LOCK_COMMIT, "source_sha256": hashes}


def fetch_and_prepare():
    """Image-build CPU step, using the author's exact hash verification/cache builder."""
    import sys
    import urllib.request
    sys.path.insert(0, "/root")
    import a4_colored_mnist as a4
    Path(DATA).mkdir(parents=True, exist_ok=True)
    for name, _ in a4.MNIST_FILES.values():
        url = "https://ossci-datasets.s3.amazonaws.com/mnist/" + name
        with urllib.request.urlopen(url, timeout=120) as response:
            raw = response.read(16 * 1024 * 1024 + 1)
        if len(raw) > 16 * 1024 * 1024:
            raise ValueError("Unexpected MNIST download size")
        if hashlib.sha256(raw).hexdigest() != MNIST_SHA256[name]:
            raise ValueError(f"Downloaded {name} fails locked SHA-256")
        (Path(DATA) / name).write_bytes(raw)
    a4.prepare(DATA)


def plain(obj):
    """Return only JSON-native types so the local client (no torch/numpy) can unpickle results.
    Version strings such as torch.__version__ are str subclasses (TorchVersion) and would
    otherwise pickle as torch objects. NaN/inf are rejected."""
    def default(o):
        if hasattr(o, "item"):
            return o.item()
        raise TypeError(f"Non-plain type in remote result: {type(o).__name__}")
    return json.loads(json.dumps(obj, default=default, allow_nan=False))


image = None
if modal.is_local():
    image = (
        modal.Image.from_registry("nvidia/cuda:12.8.1-runtime-ubuntu24.04", add_python="3.12")
        .pip_install_from_requirements(str(HERE / "requirements_A.lock"))
        .env({"CUBLAS_WORKSPACE_CONFIG": ":4096:8", "OMP_NUM_THREADS": "1",
              "MKL_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1",
              "A4_DEVICE_NOTE": "T4 CUDA, one run per GPU container"})
        .add_local_file(str(HERE / "a4_colored_mnist.py"), SOURCE, copy=True)
        .add_local_file(str(HERE / PREREG_NAME), "/root/" + PREREG_NAME, copy=True)
        .add_local_file(str(HERE / "requirements_A.lock"), "/root/requirements_A.lock", copy=True)
        .run_function(fetch_and_prepare, timeout=600)
    )
app = modal.App("ar021-a4")


@app.function(image=image, cpu=(1, 1), memory=(4096, 4096), timeout=120,
              retries=0, max_containers=1, scaledown_window=2)
def manifest(pilot: bool = True) -> dict:
    from dataclasses import asdict
    import importlib.metadata
    import a4_colored_mnist as a4
    file_hashes = verify_remote_files()
    env = a4.env_record(DATA)
    expected = {"torch": "2.15.0", "numpy": "2.5.5", "scipy": "1.18.1", "sklearn": "1.9.1"}
    for key, version in expected.items():
        if str(env[key]).split("+")[0] != version:
            raise ValueError(f"Wrong {key}: {env[key]}")
    specs = [asdict(s) for s in a4.build_specs(pilot, f"{DATA}/{a4.CACHE_NAME}", "cuda")]
    if len(specs) != (N_PILOT if pilot else N_SCORED) or {s["seed"] for s in specs} != ({3000, 3001} if pilot else set(range(300, 310))):
        raise ValueError("Unexpected run grid")
    return plain({"env": env, "specs": specs, "verified_file_hashes": file_hashes,
            "resolved_packages": sorted(f"{d.metadata['Name']}=={d.version}" for d in importlib.metadata.distributions()),
            "script_sha256": hashlib.sha256(Path(SOURCE).read_bytes()).hexdigest(),
            "cache_sha256": hashlib.sha256(Path(f"{DATA}/{a4.CACHE_NAME}").read_bytes()).hexdigest()})


@app.function(image=image, gpu=GPU, cpu=(1, 1), memory=(4096, 4096),
              timeout=GPU_TIMEOUT_S, retries=0, max_containers=MAX_GPUS,
              buffer_containers=0, scaledown_window=2)
def gpu_run(spec: dict) -> dict:
    import torch
    import a4_colored_mnist as a4
    start = time.monotonic()
    verify_remote_files()
    pilot = spec["pilot"]
    if type(pilot) is not bool:
        raise ValueError("Invalid pilot flag")
    if spec not in [vars(s) for s in a4.build_specs(pilot, f"{DATA}/{a4.CACHE_NAME}", "cuda")]:
        raise ValueError("Not an exact locked spec")
    if not torch.cuda.is_available():
        raise RuntimeError("Pinned wheel has no usable CUDA; do not substitute package versions")
    gpu_name = torch.cuda.get_device_name(0)
    if "T4" not in gpu_name:
        raise RuntimeError(f"Unexpected GPU: {gpu_name}")
    row = a4.run_one(a4.RunSpec(**spec))
    torch.cuda.synchronize()
    return plain({"row": row, "function_wall_s": time.monotonic() - start,
            "gpu": gpu_name, "cuda": torch.version.cuda,
            "cudnn": torch.backends.cudnn.version(), "torch": str(torch.__version__),
            "script_sha256": hashlib.sha256(Path(SOURCE).read_bytes()).hexdigest()})


@app.local_entrypoint()
def main(expected_sha: str):
    provenance = verify_checkout(expected_sha)
    worst = validate_budget()
    # Deliberately outside the repo: keep the checkout clean and never overwrite a run.
    import tempfile
    out_dir = Path(tempfile.mkdtemp(prefix="a4-pilot-"))
    output = out_dir / "pilot.json"
    progress = out_dir / "completed.jsonl"
    started = time.monotonic()
    meta = manifest.remote()
    if meta["script_sha256"] != provenance["source_sha256"]["a4_colored_mnist.py"]:
        raise ValueError("Remote source hash differs from pinned checkout")
    specs = meta.pop("specs")
    (out_dir / "manifest.json").write_text(json.dumps({**provenance, **meta, "specs": specs}, indent=2) + "\n")
    completed = []
    def record(result):
        if result["script_sha256"] != meta["script_sha256"]:
            raise ValueError("Worker source drift")
        validate_rows([next(s for s in specs if run_key(s) == run_key(result["row"]))], [result["row"]])
        with progress.open("a") as f:
            f.write(json.dumps(result, allow_nan=False) + "\n")
            f.flush()
            os.fsync(f.fileno())
        completed.append(result)
        print(json.dumps(result, allow_nan=False), flush=True)
    print(f"Checkpoint directory: {out_dir}; timeout-envelope estimate ${worst:.2f}", flush=True)
    # The first pilot seed/cell is INCLUDED in the 64, not an extra experiment.
    record(gpu_run.remote(specs[0]))
    projected = completed[0]["function_wall_s"] * N_PILOT * GPU_CONTAINER_USD_S + OTHER_COST_RESERVE_USD
    if projected > INVOCATION_CEILING_USD:
        raise RuntimeError(f"First pilot projects ${projected:.2f}; stopped, no grid launched")
    for result in gpu_run.map(specs[1:], order_outputs=False):
        record(result)
    rows = [r["row"] for r in completed]
    validate_rows(specs, rows)
    order = {run_key(s): i for i, s in enumerate(specs)}
    rows.sort(key=lambda r: order[run_key(r)])
    result = {"experiment": "AR-021 A4", "mode": "pilot-training-only",
              "status": "EXPLORATORY; training-only pilot", **provenance,
              **meta, "modal_app_id": app.app_id,
              "gpu": GPU, "max_gpus": MAX_GPUS, "timeout_s": GPU_TIMEOUT_S,
              "wall_s": time.monotonic() - started, "runs": rows,
              "gpu_execution": [{k: v for k, v in r.items() if k != "row"} for r in completed],
              "timeout_envelope_estimate_usd": worst,
              "function_time_estimate_usd": sum(r["function_wall_s"] for r in completed) * GPU_CONTAINER_USD_S,
              "actual_modal_cost_usd": None,
              "cost_note": "Estimates exclude unmeasured cold starts/image builds/idle billing. Operator must attach actual Modal usage; $15 is an operational limit, not an API cap."}
    output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    print(f"Wrote {output}. Operator: archive JSON + logs and attach actual Modal cost.", flush=True)


@app.function(image=image, cpu=(1, 1), memory=(4096, 4096), timeout=600,
              retries=0, max_containers=4, scaledown_window=2)
def baseline_run(pair: tuple) -> dict:
    import a4_colored_mnist as a4
    verify_remote_files()
    p, seed = pair
    if p not in a4.AGREES or seed not in a4.SCORED_SEEDS:
        raise ValueError("Not a locked baseline spec")
    return plain(a4.baselines(p, seed, f"{DATA}/{a4.CACHE_NAME}"))


def paired_sensitivity(rows, primary):
    """Shared seed-index bootstrap, reported separately; primary scorer untouched.
    Lock defines no paired permutation noise floor, so no invented paired S2 verdict.
    Report range CIs, paired S1, and flag this S2 ambiguity explicitly for audit.
    """
    import numpy as np
    import a4_colored_mnist as a4
    main_rows = [r for r in rows if r["condition"] == "main"]
    indices = np.random.default_rng(a4.BOOT_SEED).integers(
        0, len(a4.SCORED_SEEDS), size=(a4.N_BOOT, len(a4.SCORED_SEEDS)))
    means, boot_means, ranges = {}, {}, {}
    for p in a4.AGREES:
        ds = primary["admitted_decays"][str(p)]
        if not ds:
            means[p] = boot_means[p] = None
            ranges[str(p)] = None
            continue
        cells = np.stack([a4.cell(main_rows, p, d, "shifted_acc") for d in ds])
        boots = cells[:, indices].mean(axis=2)
        means[p] = float(cells.mean())
        boot_means[p] = boots.mean(axis=0)
        if len(ds) < 2:
            ranges[str(p)] = None
        else:
            observed = float(np.ptp(cells.mean(axis=1)))
            ranges[str(p)] = {"estimate": observed,
                "ci95": np.percentile(np.ptp(boots, axis=0), [2.5, 97.5]).tolist(),
                "primary_noise_floor_p95": primary["levels"][str(p)]["noise_floor_p95"],
                "primary_S2_or_S3": (primary["S3_decay_matters_p_1.0"] if p == 1.0
                                      else primary["S2_decay_matters_p_le_0.99"]["levels"][str(p)])}
    def difference(a, b):
        if means[a] is None or means[b] is None:
            return None
        return {"estimate": means[a] - means[b],
                "ci95": np.percentile(boot_means[a] - boot_means[b], [2.5, 97.5]).tolist()}
    e, g = difference(.90, 1.), difference(.90, .99)
    s1 = bool(e and e["estimate"] >= a4.S1_MIN and e["ci95"][0] >= a4.S1_CI_LO_MIN)
    s1b = bool(g and g["estimate"] >= a4.S1B_MIN and g["ci95"][0] > a4.S1B_CI_LO_MIN)
    return plain({"reported_only": True, "seed": a4.BOOT_SEED, "n_boot": a4.N_BOOT,
        "E": e, "G": g, "ranges": ranges, "S1_pass": s1, "S1b_pass": s1b,
        "S1_differs_from_primary": s1 != primary["S1_agreement_effect"]["pass"],
        "S1b_differs_from_primary": s1b != primary["S1b_graded"]["pass"],
        "paired_S2_outcome": None,
        "S2_note": "Lock specifies paired-bootstrap range CIs but no paired permutation/null cutoff. Range point estimates and primary S2 are unchanged. No new S2 test invented; inspect CIs as sensitivity, resolve interpretation in audit."})


@app.function(image=image, cpu=(1, 1), memory=(4096, 4096), timeout=1200,
              retries=0, max_containers=1, scaledown_window=2)
def score_remote(rows: list, base: list) -> dict:
    import a4_colored_mnist as a4
    verify_remote_files()
    specs = [vars(s) for s in a4.build_specs(False, f"{DATA}/{a4.CACHE_NAME}", "cuda")]
    validate_scored_rows(specs, rows)
    validate_baselines(base)
    summary = a4.summarise(rows, base)
    return plain({"summary": summary, "paired_seed_sensitivity": paired_sensitivity(rows, summary),
                  "design": {k: getattr(a4, k) for k in (
                      "N_TRAIN", "N_TEST", "AGREES", "DECAYS", "SCORED_SEEDS", "LR", "BATCH",
                      "STEPS", "ADMIT_MARGIN", "N_BOOT", "N_PERM", "BOOT_SEED", "PERM_SEED")}})


def execute_scored(expected_sha, mode):
    """Same computation in both modes; operator uses a fresh clone for clean_copy."""
    import tempfile
    provenance = verify_checkout(expected_sha)
    estimate = scored_budget()
    if mode not in ("scored", "clean_copy"):
        raise ValueError("Unknown execution mode")
    output = HERE / "results" / ("A4_colored_mnist_" + mode + ".json")
    if output.exists():
        raise ValueError("Refuse to overwrite previous scored artifacts")
    out_dir = Path(tempfile.mkdtemp(prefix=f"a4-{mode}-"))
    print(f"Checkpoint directory: {out_dir}; initial projected cost ${estimate:.2f}", flush=True)
    start = time.monotonic()
    meta = manifest.remote(False)
    specs = meta.pop("specs")
    if meta["script_sha256"] != SCIENCE_SHA256:
        raise ValueError("Remote source mismatch")
    (out_dir / "manifest.json").write_text(json.dumps({**provenance, **meta, "specs": specs}, indent=2))
    def checkpoint(name, obj):
        with (out_dir / name).open("a") as f:
            f.write(json.dumps(obj, allow_nan=False) + "\n")
            f.flush()
            os.fsync(f.fileno())
    base = []
    pairs = [(p, s) for p in (.90, .95, .99, 1.) for s in range(300, 310)]
    for r in baseline_run.map(pairs, order_outputs=False):
        checkpoint("baselines.jsonl", r)
        base.append(r)
    validate_baselines(base)
    base.sort(key=lambda r: (r["agree"], r["seed"]))
    baseline_wall = time.monotonic() - start
    print("All 40 baselines complete; starting locked CNN grid", flush=True)
    completed, costs = [], []
    # At most one batch of MAX_GPUS (5) can be in flight. No full-grid queue runs past a budget stop.
    for offset in range(0, len(specs), MAX_GPUS):
        projection = scored_budget([r["function_wall_s"] for r in completed])
        costs.append({"completed": len(completed), "projected_usd": projection})
        batch = specs[offset:offset + MAX_GPUS]
        got = []
        for result in gpu_run.map(batch, order_outputs=False):
            if result["script_sha256"] != SCIENCE_SHA256 or "T4" not in result["gpu"]:
                raise ValueError("Worker provenance mismatch")
            row = result["row"]
            match = [s for s in batch if run_key(s) == run_key(row)]
            validate_scored_rows(match, [row])
            checkpoint("completed.jsonl", result)
            completed.append(result)
            got.append(row)
            print(json.dumps({"completed": len(completed), "spec": run_key(row),
                              "function_wall_s": result["function_wall_s"]}), flush=True)
        validate_scored_rows(batch, got)
    scored_budget([r["function_wall_s"] for r in completed])
    order = {run_key(s): i for i, s in enumerate(specs)}
    rows = sorted([r["row"] for r in completed], key=lambda r: order[run_key(r)])
    validate_scored_rows(specs, rows)
    scored_output = score_remote.remote(rows, base)
    result = {"experiment": "AR-021 A4", "mode": mode, "status": "EXPLORATORY",
              **provenance, **meta, **scored_output, "modal_app_id": app.app_id,
              "image_id": image.object_id, "gpu": GPU, "max_gpus": MAX_GPUS,
              "timeout_s": GPU_TIMEOUT_S, "wall_s": time.monotonic() - start,
              "baseline_phase_wall_s": baseline_wall, "runs": rows, "baseline_runs": base,
              "gpu_execution": [{k: v for k, v in r.items() if k != "row"} for r in completed],
              "budget_projections": costs,
              "function_time_estimate_usd": sum(r["function_wall_s"] for r in completed) * GPU_CONTAINER_USD_S,
              "actual_modal_cost_usd": None,
              "cost_note": "Function-time estimate is not billed cost; operator must attach Modal usage. $15 operational ceiling per invocation; no automatic retry."}
    text = json.dumps(result, indent=2, allow_nan=False) + "\n"
    (out_dir / output.name).write_text(text)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x") as f:
        f.write(text)
    print(json.dumps(result["summary"], indent=2), flush=True)
    print(f"Wrote {output}; checkpoints {out_dir}; image {image.object_id}", flush=True)


@app.local_entrypoint()
def scored(expected_sha: str):
    execute_scored(expected_sha, "scored")


@app.local_entrypoint()
def clean_copy(expected_sha: str):
    execute_scored(expected_sha, "clean_copy")
