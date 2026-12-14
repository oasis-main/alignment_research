"""Experiment A4 (AR-021): does the A2 result hold on Colored MNIST?

Pre-registration: shortcut_reliance/PREREG_A4_COLORED_MNIST_*.md (the locked file is the
authority; this script implements it). Claim is EXPLORATORY until all eight gates of
RESEARCH_STANDARD.md pass. Follows Experiment A2 (a2_data_vs_fit.py, DATA, GRADED) and
Experiment A3 (a3_memorization.py, MEMORIZATION THROUGH NOISE, COUNT).

Data: MNIST, read from the four original IDX files (no torchvision). Each image is averaged
down to 14 x 14. Label y = 1 for digits 0-4, y = 0 for digits 5-9. Colour: the digit goes in
the red channel (colour says y = 1) or the green channel (colour says y = 0); the colour agrees
with y with probability `agree`. Input shape 2 x 14 x 14, values in [0, 1].
Per seed: N_TRAIN images drawn without replacement from the 60,000 training images. Three test
sets of N_TEST images, each drawn without replacement from the 10,000 test images, in this
order: IID (agreement p), shifted (agreement 0.5, primary metric), conflict (agreement 0.0).

Modes:
  --prepare  Check the four MNIST files against the pinned hashes and write the 14 x 14 cache.
  --pilot    Feasibility only. Pilot seeds, NOT in the scored set. Prints only overall training
             accuracy and wall time. It never computes a test metric.
  --scored   The pre-registered sweep plus gate 2, 3, 4 and 6 checks. Writes one JSON file.
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import os
import platform
import sys
import time
from dataclasses import asdict, dataclass
from multiprocessing import get_context

import numpy as np

# ---------------------------------------------------------------------------------------
# Fixed design values. Changing any of these after the lock is a new pre-registration.
# ---------------------------------------------------------------------------------------
N_TRAIN = 20_000
N_TEST = 5_000
AGREES = [0.90, 0.95, 0.99, 1.0]
DECAYS = [0.0, 1e-4, 1e-3, 1e-2, 3e-2, 1e-1, 3e-1, 1.0]
SCORED_SEEDS = list(range(300, 310))    # 300..309 (A 0..9, A2 100..109, A3 200..209)
PILOT_SEEDS = [3000, 3001]              # never scored
LR = 1e-3
BATCH = 256
STEPS = 10_000
N_BOOT = 10_000
N_PERM = 10_000
BOOT_SEED = 12345
PERM_SEED = 54321

# Admission (as A2): every seed's training accuracy >= its colour-agreement fraction - margin.
ADMIT_MARGIN = 0.005

# Pass marks (accuracy as a fraction; 0.10 = 10 points). A2's marks, unchanged.
S1_MIN = 0.10
S1_CI_LO_MIN = 0.05
S1B_MIN = 0.03
S1B_CI_LO_MIN = 0.0
DECAY_RANGE_MIN = 0.03
NEG_RANGE_MAX = 0.01
POS_LO, POS_HI = 0.45, 0.55
NONMONO_TOL = 0.01
# Gate 2 memorization flag (audit trigger) and the A3-based prediction (reported only).
MEMO_CONF_TRAIN_MIN = 0.90
MEMO_CONFLICT_MAX = 0.10
PRED_SWAP_MAX = 0.20
PRED_LEARN_CONFLICT_MIN = 0.80

# MNIST source files. MD5 values are the ones published with torchvision's MNIST loader.
# SHA-256 values are recorded in the JSON output and pinned in the pre-registration.
MNIST_FILES = {
    "train_images": ("train-images-idx3-ubyte.gz", "f68b3c2dcbeaaa9fbdd348bbdeb94873"),
    "train_labels": ("train-labels-idx1-ubyte.gz", "d53e105ee54ea40749a09fcbcd1e9432"),
    "test_images": ("t10k-images-idx3-ubyte.gz", "9fb629c4189551a2d022fa330f9573f3"),
    "test_labels": ("t10k-labels-idx1-ubyte.gz", "ec29112dd5afa0611ce80d1b7f02629c"),
}
CACHE_NAME = "mnist14.npz"

CELL_KEYS = ["train_acc", "train_agree_frac", "conf_train_acc", "conf_train_acc_shape_swap",
             "iid_acc", "shifted_acc", "conflict_acc", "iid_acc_shapes_shuffled",
             "shifted_acc_colour_removed"]


# ---------------------------------------------------------------------------------------
# Data
# ---------------------------------------------------------------------------------------
def file_hashes(path: str) -> tuple[str, str]:
    with open(path, "rb") as f:
        raw = f.read()
    return hashlib.md5(raw).hexdigest(), hashlib.sha256(raw).hexdigest()


def read_idx(path: str) -> np.ndarray:
    with gzip.open(path, "rb") as f:
        raw = f.read()
    ndim = raw[3]
    dims = [int.from_bytes(raw[4 + 4 * i: 8 + 4 * i], "big") for i in range(ndim)]
    return np.frombuffer(raw, dtype=np.uint8, offset=4 + 4 * ndim).reshape(dims)


def downsample(imgs: np.ndarray) -> np.ndarray:
    """28 x 28 uint8 -> 14 x 14 float32 in [0, 1], by 2 x 2 averaging."""
    x = imgs.astype(np.float32) / 255.0
    return x.reshape(-1, 14, 2, 14, 2).mean(axis=(2, 4))


def prepare(data_dir: str) -> dict:
    record = {}
    for key, (name, md5) in MNIST_FILES.items():
        path = os.path.join(data_dir, name)
        got_md5, got_sha = file_hashes(path)
        if got_md5 != md5:
            raise SystemExit(f"{name}: MD5 {got_md5} does not match the pinned {md5}")
        record[name] = {"md5": got_md5, "sha256": got_sha}
    arrays = {
        "xtr": downsample(read_idx(os.path.join(data_dir, MNIST_FILES["train_images"][0]))),
        "dtr": read_idx(os.path.join(data_dir, MNIST_FILES["train_labels"][0])).astype(np.int64),
        "xte": downsample(read_idx(os.path.join(data_dir, MNIST_FILES["test_images"][0]))),
        "dte": read_idx(os.path.join(data_dir, MNIST_FILES["test_labels"][0])).astype(np.int64),
    }
    assert arrays["xtr"].shape == (60_000, 14, 14) and arrays["xte"].shape == (10_000, 14, 14)
    np.savez(os.path.join(data_dir, CACHE_NAME), **arrays)
    with open(os.path.join(data_dir, "hashes.json"), "w") as f:
        json.dump(record, f, indent=2)
    return record


_CACHE: dict = {}


def load_cache(path: str) -> dict:
    if path not in _CACHE:
        with np.load(path) as z:
            _CACHE[path] = {k: z[k] for k in z.files}
    return _CACHE[path]


def colourize(imgs: np.ndarray, colour: np.ndarray) -> np.ndarray:
    """colour 1 -> red channel (index 0), colour 0 -> green channel (index 1)."""
    X = np.zeros((imgs.shape[0], 2, 14, 14), dtype=np.float32)
    red = colour == 1
    X[red, 0] = imgs[red]
    X[~red, 1] = imgs[~red]
    return X


def make_split(rng: np.random.Generator, imgs: np.ndarray, digits: np.ndarray, n: int,
               agree: float, shape_free: bool):
    """Draw n images without replacement, build labels and colours.

    shape_free (positive control): the label is drawn independently of the digit, so the shape
    carries no label information.
    """
    idx = rng.choice(imgs.shape[0], size=n, replace=False)
    d = digits[idx]
    y = rng.integers(0, 2, size=n) if shape_free else (d <= 4).astype(np.int64)
    agrees = rng.random(n) < agree
    colour = np.where(agrees, y, 1 - y)
    return imgs[idx], d, y, colour


@dataclass
class RunSpec:
    condition: str        # "main" | "neg_control" | "pos_control"
    agree: float
    decay: float
    seed: int
    shape_free: bool
    cache: str
    pilot: bool = False
    device: str = "cpu"     # "cpu" or "cuda"


def build_model():
    from torch import nn

    return nn.Sequential(
        nn.Conv2d(2, 32, 3, padding=1), nn.ReLU(), nn.MaxPool2d(2),     # 32 x 7 x 7
        nn.Conv2d(32, 64, 3, padding=1), nn.ReLU(), nn.MaxPool2d(2),    # 64 x 3 x 3
        nn.Flatten(), nn.Linear(64 * 3 * 3, 128), nn.ReLU(), nn.Linear(128, 1),
    )


def run_one(spec: RunSpec) -> dict:
    import torch
    from torch import nn

    torch.set_num_threads(1)
    torch.manual_seed(spec.seed)
    if spec.device == "cuda":
        # Deterministic kernels; gate 5 tolerance on a GPU is still stated separately.
        os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG", ":4096:8")
        torch.backends.cudnn.deterministic = True
        torch.backends.cudnn.benchmark = False
        torch.use_deterministic_algorithms(True)
    dev = torch.device(spec.device)
    rng = np.random.default_rng(spec.seed)
    D = load_cache(spec.cache)

    imgs, dig, y, col = make_split(rng, D["xtr"], D["dtr"], N_TRAIN, spec.agree, spec.shape_free)
    Xtr = colourize(imgs, col)
    ytr = y.astype(np.float32)
    if not spec.pilot:
        tests = [make_split(rng, D["xte"], D["dte"], N_TEST, a, spec.shape_free)
                 for a in (spec.agree, 0.5, 0.0)]

    model = build_model().to(dev)
    opt = torch.optim.AdamW(model.parameters(), lr=LR, weight_decay=spec.decay)
    loss_fn = nn.BCEWithLogitsLoss()
    Xt = torch.from_numpy(Xtr).to(dev)
    yt = torch.from_numpy(ytr).to(dev)
    g = torch.Generator().manual_seed(spec.seed)

    t0 = time.time()
    model.train()
    for _ in range(STEPS):
        idx = torch.randint(0, N_TRAIN, (BATCH,), generator=g).to(dev)
        opt.zero_grad(set_to_none=True)
        loss = loss_fn(model(Xt[idx]).squeeze(1), yt[idx])
        loss.backward()
        opt.step()
    model.eval()

    def correct(X: np.ndarray, yy: np.ndarray) -> np.ndarray:
        out = []
        with torch.no_grad():
            for i in range(0, X.shape[0], 4096):
                xb = torch.from_numpy(X[i:i + 4096]).to(dev)
                out.append((model(xb).squeeze(1) > 0).cpu().numpy())
        return np.concatenate(out) == (yy > 0.5)

    out = asdict(spec)
    out.pop("cache")
    c_tr = correct(Xtr, ytr)
    agree_mask = col == y
    out["train_acc"] = float(c_tr.mean())
    out["train_agree_frac"] = float(agree_mask.mean())
    out["wall_s"] = round(time.time() - t0, 2)
    if spec.pilot:
        return out

    conf = ~agree_mask
    out["n_conf_train"] = int(conf.sum())
    if conf.any():
        out["conf_train_acc"] = float(c_tr[conf].mean())
        # Shape swap: each conflict example gets the image of a different agreeing training
        # example with the same digit and the same label, and keeps its own (conflict) colour.
        prm = np.random.default_rng(spec.seed + 20_000)
        conf_idx = np.flatnonzero(conf)
        swap = np.empty(conf_idx.size, dtype=np.int64)
        for j, i in enumerate(conf_idx):
            pool = np.flatnonzero(agree_mask & (dig == dig[i]) & (y == y[i]))
            swap[j] = prm.choice(pool)
        Xs = colourize(imgs[swap], col[conf_idx])
        out["conf_train_acc_shape_swap"] = float(correct(Xs, ytr[conf_idx]).mean())
    else:
        out["conf_train_acc"] = None
        out["conf_train_acc_shape_swap"] = None

    (i_img, _, i_y, i_col), (s_img, _, s_y, s_col), (c_img, _, c_y, c_col) = tests
    out["iid_acc"] = float(correct(colourize(i_img, i_col), i_y).mean())
    out["shifted_acc"] = float(correct(colourize(s_img, s_col), s_y).mean())
    out["conflict_acc"] = float(correct(colourize(c_img, c_col), c_y).mean())
    # Gate 2 scrambles. Shapes shuffled across IID rows (colour and label kept).
    prm2 = np.random.default_rng(spec.seed + 10_000)
    out["iid_acc_shapes_shuffled"] = float(
        correct(colourize(i_img[prm2.permutation(N_TEST)], i_col), i_y).mean())
    # Colour removed: the image in both channels.
    Xn = np.repeat(s_img[:, None], 2, axis=1).astype(np.float32)
    out["shifted_acc_colour_removed"] = float(correct(Xn, s_y).mean())
    return out


def baselines(agree: float, seed: int, cache: str) -> dict:
    """Gate 4: (a) colour only; (b) logistic regression on the 392 raw inputs (C = 1)."""
    from sklearn.linear_model import LogisticRegression

    rng = np.random.default_rng(seed)
    D = load_cache(cache)
    imgs, _, y, col = make_split(rng, D["xtr"], D["dtr"], N_TRAIN, agree, False)
    tests = [make_split(rng, D["xte"], D["dte"], N_TEST, a, False) for a in (agree, 0.5, 0.0)]
    clf = LogisticRegression(max_iter=2000).fit(colourize(imgs, col).reshape(N_TRAIN, -1), y)
    out = {"agree": agree, "seed": seed}
    for name, (t_img, _, t_y, t_col) in zip(("iid", "shifted", "conflict"), tests):
        out[f"colour_only_{name}_acc"] = float((t_col == t_y).mean())
        out[f"logreg_{name}_acc"] = float(clf.score(colourize(t_img, t_col).reshape(N_TEST, -1),
                                                    t_y))
    return out


# ---------------------------------------------------------------------------------------
# Scoring (A2's statistics, unchanged)
# ---------------------------------------------------------------------------------------
def cell(rows: list[dict], p: float, d: float, key: str) -> np.ndarray:
    rs = sorted((r for r in rows if r["agree"] == p and r["decay"] == d), key=lambda r: r["seed"])
    return np.array([np.nan if r.get(key) is None else r[key] for r in rs], dtype=float)


def cmean(rows: list[dict], p: float, d: float, key: str) -> float | None:
    v = cell(rows, p, d, key)
    return None if v.size == 0 or np.all(np.isnan(v)) else float(np.nanmean(v))


def admitted_decays(rows: list[dict], p: float) -> list[float]:
    keep = []
    for d in DECAYS:
        tr = cell(rows, p, d, "train_acc")
        fr = cell(rows, p, d, "train_agree_frac")
        if len(tr) == len(SCORED_SEEDS) and bool(np.all(tr >= fr - ADMIT_MARGIN)):
            keep.append(d)
    return keep


def level_stats(main: list[dict], adm: dict[float, list[float]]) -> dict:
    rng_b = np.random.default_rng(BOOT_SEED)
    rng_p = np.random.default_rng(PERM_SEED)
    n = len(SCORED_SEEDS)
    out = {}
    for p in AGREES:
        ds = adm[p]
        if not ds:
            out[p] = None
            continue
        cells = np.stack([cell(main, p, d, "shifted_acc") for d in ds])
        cell_means = cells.mean(axis=1)
        boot_cells = np.empty((N_BOOT, len(ds)))
        for j in range(len(ds)):
            idx = rng_b.integers(0, n, size=(N_BOOT, n))
            boot_cells[:, j] = cells[j][idx].mean(axis=1)
        pooled = np.tile(cells.reshape(-1), (N_PERM, 1))
        perm = rng_p.permuted(pooled, axis=1).reshape(N_PERM, len(ds), n).mean(axis=2)
        perm_range = perm.max(axis=1) - perm.min(axis=1)
        out[p] = {
            "admitted_decays": ds,
            "cell_mean_shifted": {str(d): float(m) for d, m in zip(ds, cell_means)},
            "level_mean": float(cell_means.mean()),
            "boot_level_mean": boot_cells.mean(axis=1),
            "decay_range": float(cell_means.max() - cell_means.min()) if len(ds) >= 2 else None,
            "noise_floor_p95": float(np.percentile(perm_range, 95)) if len(ds) >= 2 else None,
        }
    return out


def diff_with_ci(ls: dict, hi_p: float, lo_p: float) -> dict | None:
    if ls[hi_p] is None or ls[lo_p] is None:
        return None
    est = ls[hi_p]["level_mean"] - ls[lo_p]["level_mean"]
    boots = ls[hi_p]["boot_level_mean"] - ls[lo_p]["boot_level_mean"]
    lo, hi = np.percentile(boots, [2.5, 97.5])
    return {"estimate": float(est), "ci95": [float(lo), float(hi)]}


def spearman_at(main: list[dict], p: float, decays: list[float]) -> dict:
    from scipy.stats import spearmanr

    if len(decays) < 2:
        return {"n_values": len(decays), "rho": None, "ci95": None}
    by_d = {d: cell(main, p, d, "shifted_acc") for d in decays}
    x = np.concatenate([[i] * len(by_d[d]) for i, d in enumerate(sorted(decays))])
    yv = np.concatenate([by_d[d] for d in sorted(decays)])
    rho = float(spearmanr(x, yv).statistic)
    rng = np.random.default_rng(BOOT_SEED + 1)
    boots = np.empty(N_BOOT)
    for b in range(N_BOOT):
        yb = np.concatenate([rng.choice(by_d[d], size=len(by_d[d]), replace=True)
                             for d in sorted(decays)])
        boots[b] = spearmanr(x, yb).statistic
    boots = boots[~np.isnan(boots)]
    ci = [float(v) for v in np.percentile(boots, [2.5, 97.5])] if boots.size else None
    return {"n_values": len(decays), "rho": None if np.isnan(rho) else rho, "ci95": ci,
            "n_boot_valid": int(boots.size)}


def cell_means(rows: list[dict], agrees: list[float], key: str) -> dict:
    return {str(p): {str(d): cmean(rows, p, d, key) for d in DECAYS} for p in agrees}


def summarise(rows: list[dict], base: list[dict]) -> dict:
    main = [r for r in rows if r["condition"] == "main"]
    neg = [r for r in rows if r["condition"] == "neg_control"]
    pos = [r for r in rows if r["condition"] == "pos_control"]

    adm = {p: admitted_decays(main, p) for p in AGREES}
    ls = level_stats(main, adm)
    scorable = all(len(adm[p]) >= 2 for p in AGREES)

    s1 = diff_with_ci(ls, 0.90, 1.0)
    s1b = diff_with_ci(ls, 0.90, 0.99)
    s1_pass = bool(s1 and s1["estimate"] >= S1_MIN and s1["ci95"][0] >= S1_CI_LO_MIN)
    s1b_pass = bool(s1b and s1b["estimate"] >= S1B_MIN and s1b["ci95"][0] > S1B_CI_LO_MIN)

    def decay_matters(p: float) -> bool:
        s = ls[p]
        return bool(s and s["decay_range"] is not None
                    and s["decay_range"] >= DECAY_RANGE_MIN
                    and s["decay_range"] > s["noise_floor_p95"])

    s2_levels = {str(p): decay_matters(p) for p in AGREES if p <= 0.99}
    s2_any = any(s2_levels.values())
    s3 = decay_matters(1.0)
    s4 = spearman_at(main, 1.0, adm[1.0])

    if not scorable:
        decision = "NOT SCORABLE"
    elif s2_any:
        decision = "FIT MATTERS"
    elif s1_pass and s3:
        decision = "DATA + TIE-BREAKER"
    elif s1_pass:
        decision = "DATA"
    else:
        decision = "NO SIMPLICITY BIAS HERE"
    shape = None
    if scorable and s1_pass:
        shape = "GRADED" if s1b_pass else "CLIFF"

    # Gate 2 memorization flag (p < 1.0).
    memo_flags = []
    for p in AGREES:
        if p >= 1.0:
            continue
        for d in DECAYS:
            ct = cmean(main, p, d, "conf_train_acc")
            cf = cmean(main, p, d, "conflict_acc")
            if ct is not None and ct >= MEMO_CONF_TRAIN_MIN and cf <= MEMO_CONFLICT_MAX:
                memo_flags.append({"agree": p, "decay": d, "conf_train_acc": ct,
                                   "conflict_acc": cf,
                                   "conf_train_acc_shape_swap":
                                       cmean(main, p, d, "conf_train_acc_shape_swap")})

    # A3-based prediction (reported only; no effect on the decision).
    def memorizes(p: float, d: float) -> bool:
        ct = cmean(main, p, d, "conf_train_acc")
        return bool(ct is not None and ct >= MEMO_CONF_TRAIN_MIN
                    and cmean(main, p, d, "conflict_acc") <= MEMO_CONFLICT_MAX
                    and cmean(main, p, d, "conf_train_acc_shape_swap") <= PRED_SWAP_MAX)

    prediction = {
        "P1_memorization_at_p_0.99_decay_0": memorizes(0.99, 0.0),
        "P2_learns_shape_at_p_0.90_decay_0":
            bool(cmean(main, 0.90, 0.0, "conflict_acc") >= PRED_LEARN_CONFLICT_MIN),
        "memorization_signature_per_cell": {str(p): {str(d): memorizes(p, d) for d in DECAYS}
                                            for p in AGREES if p < 1.0},
    }

    neg_means = [cmean(neg, 0.5, d, "shifted_acc") for d in DECAYS]
    neg_range = max(neg_means) - min(neg_means)
    pos_means = cell_means(pos, [0.95, 1.0], "shifted_acc")
    pos_pass = all(POS_LO <= v <= POS_HI for lv in pos_means.values() for v in lv.values())

    bl = {}
    for p in AGREES:
        bs = [b for b in base if b["agree"] == p]
        bl[str(p)] = {k: float(np.mean([b[k] for b in bs])) for k in bs[0] if k not in
                      ("agree", "seed")}
    cnn_minus = {str(p): {str(d): {
        "minus_colour_only": cmean(main, p, d, "shifted_acc") - bl[str(p)]["colour_only_shifted_acc"],
        "minus_logreg": cmean(main, p, d, "shifted_acc") - bl[str(p)]["logreg_shifted_acc"]}
        for d in DECAYS} for p in AGREES}

    lm = [ls[p]["level_mean"] if ls[p] else None for p in AGREES]
    non_monotone = any(a is not None and b is not None and b - a > NONMONO_TOL
                       for a, b in zip(lm, lm[1:]))

    for p in AGREES:
        if ls[p]:
            ls[p].pop("boot_level_mean")

    return {
        "decision": decision,
        "shape_if_S1_passes": shape,
        "replicates_A2": decision == "DATA",
        "scorable": scorable,
        "admitted_decays": {str(p): adm[p] for p in AGREES},
        "excluded_cells": [{"agree": p, "decay": d} for p in AGREES for d in DECAYS
                           if d not in adm[p]],
        "S1_agreement_effect": {**(s1 or {}), "pass_mark": [S1_MIN, S1_CI_LO_MIN], "pass": s1_pass},
        "S1b_graded": {**(s1b or {}), "pass_mark": [S1B_MIN, S1B_CI_LO_MIN], "pass": s1b_pass},
        "S2_decay_matters_p_le_0.99": {"levels": s2_levels, "any": s2_any},
        "S3_decay_matters_p_1.0": s3,
        "S4_spearman_p_1.0": s4,
        "levels": {str(p): ls[p] for p in AGREES},
        "per_cell_means": {k: cell_means(main, AGREES, k) for k in CELL_KEYS},
        "gate2_memorization_flags": memo_flags,
        "A3_prediction_reported_only": prediction,
        "gate3_negative_control": {
            "per_decay_shifted": {str(d): m for d, m in zip(DECAYS, neg_means)},
            "range": neg_range,
            "pass_rule": f"range of cell-mean shifted accuracy < {NEG_RANGE_MAX}",
            "pass": neg_range < NEG_RANGE_MAX,
        },
        "gate3_positive_control": {
            "per_cell_shifted": pos_means,
            "per_cell_train": cell_means(pos, [0.95, 1.0], "train_acc"),
            "pass_rule": f"mean shifted accuracy in [{POS_LO}, {POS_HI}] in every cell",
            "pass": pos_pass,
        },
        "gate4_baselines": {"means": bl, "cnn_minus_baseline_shifted": cnn_minus},
        "gate6_anomalies": {
            "non_monotone_agreement_curve": non_monotone,
            "memorization_cells_flagged": len(memo_flags),
            "control_failure": (neg_range >= NEG_RANGE_MAX) or (not pos_pass),
        },
    }


def env_record(data_dir: str) -> dict:
    import scipy
    import sklearn
    import torch

    hashes = None
    hp = os.path.join(data_dir, "hashes.json")
    if os.path.exists(hp):
        with open(hp) as f:
            hashes = json.load(f)
    return {
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "torch": torch.__version__,
        "numpy": np.__version__,
        "scipy": scipy.__version__,
        "sklearn": sklearn.__version__,
        "device": os.environ.get("A4_DEVICE_NOTE", "cpu, 1 thread per run"),
        "mnist_files": hashes,
    }


def build_specs(pilot: bool, cache: str, device: str = "cpu") -> list[RunSpec]:
    """The run list. A GPU wrapper (for example a Modal app) maps run_one over this list
    and passes the rows to summarise(); it must not change the list."""
    if pilot:
        return [RunSpec("main", p, d, s, False, cache, pilot=True, device=device)
                for s in PILOT_SEEDS for p in AGREES for d in DECAYS]
    specs = [RunSpec("main", p, d, s, False, cache, device=device)
             for p in AGREES for d in DECAYS for s in SCORED_SEEDS]
    specs += [RunSpec("neg_control", 0.5, d, s, False, cache, device=device)
              for d in DECAYS for s in SCORED_SEEDS]
    specs += [RunSpec("pos_control", p, d, s, True, cache, device=device)
              for p in (0.95, 1.0) for d in DECAYS for s in SCORED_SEEDS]
    return specs


def main() -> None:
    here = os.path.dirname(os.path.abspath(__file__))
    ap = argparse.ArgumentParser()
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--prepare", action="store_true")
    mode.add_argument("--pilot", action="store_true")
    mode.add_argument("--scored", action="store_true")
    ap.add_argument("--data-dir", default=os.path.join(here, "data", "mnist"))
    ap.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) - 2))
    ap.add_argument("--device", choices=["cpu", "cuda"], default="cpu")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    if args.prepare:
        print(json.dumps(prepare(args.data_dir), indent=2))
        return

    cache = os.path.join(args.data_dir, CACHE_NAME)
    if not os.path.exists(cache):
        raise SystemExit(f"{cache} not found. Run --prepare first.")
    specs = build_specs(args.pilot, cache, args.device)
    t0 = time.time()
    with get_context("spawn").Pool(args.workers) as pool:
        rows = pool.map(run_one, specs, chunksize=1)

    if args.pilot:
        for r in rows:
            print(f"pilot seed={r['seed']} agree={r['agree']:<5g} decay={r['decay']:<7g} "
                  f"train_acc={r['train_acc']:.4f} agree_frac={r['train_agree_frac']:.4f} "
                  f"wall_s={r['wall_s']}")
        print(f"total wall {time.time() - t0:.1f}s")
        return

    base = [baselines(p, s, cache) for p in AGREES for s in SCORED_SEEDS]
    result = {
        "experiment": "AR-021 Experiment A4: the A2 question on Colored MNIST",
        "status": "EXPLORATORY",
        "design": {
            "N_TRAIN": N_TRAIN, "N_TEST": N_TEST, "AGREES": AGREES, "DECAYS": DECAYS,
            "SCORED_SEEDS": SCORED_SEEDS, "LR": LR, "BATCH": BATCH, "STEPS": STEPS,
            "ADMIT_MARGIN": ADMIT_MARGIN, "N_BOOT": N_BOOT, "N_PERM": N_PERM,
            "BOOT_SEED": BOOT_SEED, "PERM_SEED": PERM_SEED,
            "S1": [S1_MIN, S1_CI_LO_MIN], "S1b": [S1B_MIN, S1B_CI_LO_MIN],
            "DECAY_RANGE_MIN": DECAY_RANGE_MIN, "NEG_RANGE_MAX": NEG_RANGE_MAX,
            "POS_RANGE": [POS_LO, POS_HI], "NONMONO_TOL": NONMONO_TOL,
            "MEMO": [MEMO_CONF_TRAIN_MIN, MEMO_CONFLICT_MAX],
            "PRED": [PRED_SWAP_MAX, PRED_LEARN_CONFLICT_MIN],
        },
        "env": env_record(args.data_dir),
        "wall_s": round(time.time() - t0, 1),
        "summary": summarise(rows, base),
        "runs": rows,
        "baseline_runs": base,
    }
    out = args.out or os.path.join(here, "results", "A4_colored_mnist_scored.json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w") as f:
        json.dump(result, f, indent=2)
    print(json.dumps(result["summary"], indent=2))
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
