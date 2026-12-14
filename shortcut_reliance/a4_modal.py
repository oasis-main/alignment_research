"""A4 training-only Modal pilot. Infrastructure execution belongs to Yes Man.

From a clean, pinned checkout, with INFRA-0012 verified by the operator:
    modal run shortcut_reliance/a4_modal.py --expected-sha <full-sha>

No scored entrypoint is exposed while the A4 pre-registration is a draft. This
wrapper preserves build_specs(True, ..., 'cuda') and run_one unchanged. All data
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
MAX_GPUS = 10
GPU_TIMEOUT_S = 600
N_PILOT = 64
# Conservative planning rates, NOT a bill or a platform-enforced spending cap.
# Yes Man must verify current rates and account usage before launching.
GPU_CONTAINER_USD_S = 0.00020
OTHER_COST_RESERVE_USD = 2.0
INVOCATION_CEILING_USD = 15.0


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
             "PREREG_DRAFT_A4_COLORED_MNIST_2026-12-14.md"]
    hashes = {}
    for name in names:
        git("ls-files", "--error-unmatch", f"shortcut_reliance/{name}")
        hashes[name] = hashlib.sha256((HERE / name).read_bytes()).hexdigest()
    return {"commit": expected_sha, "source_sha256": hashes}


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
        .run_function(fetch_and_prepare, timeout=600)
    )
app = modal.App("ar021-a4-pilot")


@app.function(image=image, cpu=(1, 1), memory=(4096, 4096), timeout=120,
              retries=0, max_containers=1, scaledown_window=2)
def manifest() -> dict:
    from dataclasses import asdict
    import importlib.metadata
    import a4_colored_mnist as a4
    env = a4.env_record(DATA)
    expected = {"torch": "2.15.0", "numpy": "2.5.5", "scipy": "1.18.1", "sklearn": "1.9.1"}
    for key, version in expected.items():
        if str(env[key]).split("+")[0] != version:
            raise ValueError(f"Wrong {key}: {env[key]}")
    specs = [asdict(s) for s in a4.build_specs(True, f"{DATA}/{a4.CACHE_NAME}", "cuda")]
    if len(specs) != N_PILOT or {s["seed"] for s in specs} != {3000, 3001}:
        raise ValueError("Unexpected pilot grid")
    return plain({"env": env, "specs": specs,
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
    if spec not in [vars(s) for s in a4.build_specs(True, f"{DATA}/{a4.CACHE_NAME}", "cuda")]:
        raise ValueError("Not an exact pilot spec; scored runs are disabled")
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
              "status": "EXPLORATORY; scored run disabled pending lock", **provenance,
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
