"""Experiment A2 (AR-016): does the data or the fit regime control shortcut use?

Pre-registration: shortcut_reliance/PREREG_A2_DATA_VS_FIT_*.md (the locked file is the
authority; this script implements it). Claim is EXPLORATORY until all eight gates of
RESEARCH_STANDARD.md pass. Follows Experiment A (a_weight_decay.py, FALSIFIED 2026-12-05).

Data (generated per seed), 20 input dimensions, binary label y in {0, 1}. `make_data` is
copied unchanged from a_weight_decay.py:
  x1  shortcut. sign(x1) agrees with y with probability `agree`. |x1| ~ U[0.1, 1.0].
  x2  true feature. 5-slab coordinate (centres -1, -0.5, 0, 0.5, 1; half-width 0.2).
      y = 1 in slabs {-1, 0, 1}, y = 0 in {-0.5, 0.5}.
  x3..x20  18 dimensions of N(0, 1) noise.
Sweep: training agreement p in AGREES x weight decay in DECAYS x SCORED_SEEDS.
Test sets, drawn in this order after the training set:
  IID (agreement p), shifted (agreement 0.5, primary metric), conflict (agreement 0.0).

Modes:
  --pilot   Feasibility only. Uses pilot seeds that are NOT in the scored set and prints
            only training accuracy and wall time. It never computes a test metric.
  --scored  The pre-registered sweep plus gate 2, 3 and 4 checks. Writes one JSON file.
"""

from __future__ import annotations

import argparse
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
N_NOISE = 18
AGREES = [0.90, 0.95, 0.99, 1.0]
DECAYS = [0.0, 1e-4, 1e-3, 1e-2, 3e-2, 1e-1, 3e-1, 1.0]
SCORED_SEEDS = list(range(100, 110))    # 100..109 (A used 0..9)
PILOT_SEEDS = [1000, 1001]              # never scored
HIDDEN = 256
LR = 1e-3
BATCH = 256
STEPS = 10_000
SLAB_CENTRES = np.array([-1.0, -0.5, 0.0, 0.5, 1.0])
SLAB_HALF_WIDTH = 0.2
SLAB_LABEL = np.array([1, 0, 1, 0, 1])
N_BOOT = 10_000
N_PERM = 10_000
BOOT_SEED = 12345
PERM_SEED = 54321

# Admission: every seed's training accuracy >= (that seed's x1-agreement fraction) - margin.
ADMIT_MARGIN = 0.005

# Pass marks (accuracy as a fraction; 0.10 = 10 points). Set by Mike, 2026-12-11.
S1_MIN = 0.10            # agreement effect E, p = 0.90 minus p = 1.0
S1_CI_LO_MIN = 0.05      # lower end of E's 95% interval
S1B_MIN = 0.03           # graded statistic G, p = 0.90 minus p = 0.99
S1B_CI_LO_MIN = 0.0      # lower end of G's 95% interval must be above this
DECAY_RANGE_MIN = 0.03   # S2 and S3 size floor; must also exceed the noise floor
NEG_RANGE_MAX = 0.01     # gate 3 negative control
POS_LO, POS_HI = 0.45, 0.55
MEMO_TRAIN_ACC = 0.99    # gate 2 memorization flag
MEMO_TOL = 0.02
REPLICATION_TOL = 0.02   # audit trigger against A's shared cells
NONMONO_TOL = 0.01       # gate 6: a level mean that rises by more than this as p rises
A_RESULT_FILE = "A_weight_decay_scored_2026-12-05.json"

CELL_KEYS = ["train_acc", "train_agree_frac", "iid_acc", "shifted_acc", "conflict_acc",
             "iid_acc_x1_permuted", "iid_acc_x2_permuted", "shifted_acc_x1_zeroed",
             "w1_norm_x1", "w1_norm_x2", "w1_norm_noise_mean"]


def make_data(rng: np.random.Generator, n: int, agree: float, drop_x2: bool = False):
    y = rng.integers(0, 2, size=n)
    # x2: pick a slab whose label equals y, then a point inside it.
    slabs_pos = np.flatnonzero(SLAB_LABEL == 1)
    slabs_neg = np.flatnonzero(SLAB_LABEL == 0)
    slab = np.where(y == 1, rng.choice(slabs_pos, size=n), rng.choice(slabs_neg, size=n))
    x2 = SLAB_CENTRES[slab] + rng.uniform(-SLAB_HALF_WIDTH, SLAB_HALF_WIDTH, size=n)
    # x1: sign agrees with y with probability `agree`.
    sign_y = np.where(y == 1, 1.0, -1.0)
    agrees = rng.random(n) < agree
    s = np.where(agrees, sign_y, -sign_y)
    x1 = s * rng.uniform(0.1, 1.0, size=n)
    noise = rng.normal(0.0, 1.0, size=(n, N_NOISE))
    if drop_x2:
        # Positive control: x2 carries no label information (replaced by N(0, 1) noise).
        x2 = rng.normal(0.0, 1.0, size=n)
    X = np.column_stack([x1, x2, noise]).astype(np.float32)
    return X, y.astype(np.float32)


@dataclass
class RunSpec:
    condition: str        # "main" | "neg_control" | "pos_control"
    agree: float          # training agreement p
    decay: float
    seed: int
    drop_x2: bool
    pilot: bool = False


def run_one(spec: RunSpec) -> dict:
    import torch
    from torch import nn

    torch.set_num_threads(1)
    torch.manual_seed(spec.seed)
    rng = np.random.default_rng(spec.seed)

    Xtr, ytr = make_data(rng, N_TRAIN, spec.agree, spec.drop_x2)
    if not spec.pilot:
        Xiid, yiid = make_data(rng, N_TEST, spec.agree, spec.drop_x2)
        Xsh, ysh = make_data(rng, N_TEST, 0.5, spec.drop_x2)
        Xcf, ycf = make_data(rng, N_TEST, 0.0, spec.drop_x2)

    model = nn.Sequential(
        nn.Linear(Xtr.shape[1], HIDDEN), nn.ReLU(),
        nn.Linear(HIDDEN, HIDDEN), nn.ReLU(),
        nn.Linear(HIDDEN, 1),
    )
    # Decoupled weight decay on every parameter (weights and biases).
    opt = torch.optim.AdamW(model.parameters(), lr=LR, weight_decay=spec.decay)
    loss_fn = nn.BCEWithLogitsLoss()
    Xt = torch.from_numpy(Xtr)
    yt = torch.from_numpy(ytr)
    g = torch.Generator().manual_seed(spec.seed)

    t0 = time.time()
    model.train()
    for _ in range(STEPS):
        idx = torch.randint(0, N_TRAIN, (BATCH,), generator=g)
        opt.zero_grad(set_to_none=True)
        loss = loss_fn(model(Xt[idx]).squeeze(1), yt[idx])
        loss.backward()
        opt.step()
    model.eval()

    def acc(X: np.ndarray, y: np.ndarray) -> float:
        with torch.no_grad():
            pred = (model(torch.from_numpy(X)).squeeze(1) > 0).numpy()
        return float((pred == (y > 0.5)).mean())

    out = asdict(spec)
    out["train_acc"] = acc(Xtr, ytr)
    # Fraction of this seed's training examples where the shortcut agrees with the label.
    out["train_agree_frac"] = float(((Xtr[:, 0] > 0) == (ytr > 0.5)).mean())
    out["wall_s"] = round(time.time() - t0, 2)
    if spec.pilot:
        return out

    out["iid_acc"] = acc(Xiid, yiid)
    out["shifted_acc"] = acc(Xsh, ysh)
    out["conflict_acc"] = acc(Xcf, ycf)
    # Gate 2 scrambles.
    prm = np.random.default_rng(spec.seed + 10_000)
    X = Xiid.copy(); X[:, 0] = prm.permutation(X[:, 0])
    out["iid_acc_x1_permuted"] = acc(X, yiid)
    X = Xiid.copy(); X[:, 1] = prm.permutation(X[:, 1])
    out["iid_acc_x2_permuted"] = acc(X, yiid)
    X = Xsh.copy(); X[:, 0] = 0.0
    out["shifted_acc_x1_zeroed"] = acc(X, ysh)
    # Gate 2: the learned first-layer weight norm on each input column.
    w = model[0].weight.detach().numpy()
    out["w1_norm_x1"] = float(np.linalg.norm(w[:, 0]))
    out["w1_norm_x2"] = float(np.linalg.norm(w[:, 1]))
    out["w1_norm_noise_mean"] = float(np.linalg.norm(w[:, 2:], axis=0).mean())
    return out


def logistic_baseline(agree: float, seed: int) -> dict:
    """Gate 4: logistic regression on the raw 20 inputs (sklearn defaults, C = 1)."""
    from sklearn.linear_model import LogisticRegression

    rng = np.random.default_rng(seed)
    Xtr, ytr = make_data(rng, N_TRAIN, agree)
    Xiid, yiid = make_data(rng, N_TEST, agree)
    Xsh, ysh = make_data(rng, N_TEST, 0.5)
    clf = LogisticRegression(max_iter=2000).fit(Xtr, ytr)
    return {
        "agree": agree,
        "seed": seed,
        "train_acc": float(clf.score(Xtr, ytr)),
        "iid_acc": float(clf.score(Xiid, yiid)),
        "shifted_acc": float(clf.score(Xsh, ysh)),
    }


# ---------------------------------------------------------------------------------------
# Scoring
# ---------------------------------------------------------------------------------------
def cell(rows: list[dict], p: float, d: float, key: str) -> np.ndarray:
    """Values of `key` for one (agreement, decay) cell, ordered by seed."""
    rs = sorted((r for r in rows if r["agree"] == p and r["decay"] == d), key=lambda r: r["seed"])
    return np.array([r[key] for r in rs], dtype=float)


def admitted_decays(rows: list[dict], p: float) -> list[float]:
    keep = []
    for d in DECAYS:
        tr = cell(rows, p, d, "train_acc")
        fr = cell(rows, p, d, "train_agree_frac")
        if len(tr) == len(SCORED_SEEDS) and bool(np.all(tr >= fr - ADMIT_MARGIN)):
            keep.append(d)
    return keep


def level_stats(main: list[dict], adm: dict[float, list[float]]) -> dict:
    """Level means, bootstrap level means, decay ranges and permutation noise floors."""
    rng_b = np.random.default_rng(BOOT_SEED)
    rng_p = np.random.default_rng(PERM_SEED)
    n = len(SCORED_SEEDS)
    out = {}
    for p in AGREES:
        ds = adm[p]
        if not ds:
            out[p] = None
            continue
        cells = np.stack([cell(main, p, d, "shifted_acc") for d in ds])      # (n_adm, n)
        cell_means = cells.mean(axis=1)
        # Bootstrap: resample seeds with replacement inside each cell.
        boot_cells = np.empty((N_BOOT, len(ds)))
        for j in range(len(ds)):
            idx = rng_b.integers(0, n, size=(N_BOOT, n))
            boot_cells[:, j] = cells[j][idx].mean(axis=1)
        # Noise floor: permute decay labels across this level's admitted runs.
        pooled = np.tile(cells.reshape(-1), (N_PERM, 1))
        perm = rng_p.permuted(pooled, axis=1).reshape(N_PERM, len(ds), n).mean(axis=2)
        perm_range = perm.max(axis=1) - perm.min(axis=1)
        out[p] = {
            "admitted_decays": ds,
            "cell_mean_shifted": {str(d): float(m) for d, m in zip(ds, cell_means)},
            "level_mean": float(cell_means.mean()),
            "boot_level_mean": boot_cells.mean(axis=1),                       # dropped before JSON
            "decay_range": float(cell_means.max() - cell_means.min()) if len(ds) >= 2 else None,
            "noise_floor_p95": float(np.percentile(perm_range, 95)) if len(ds) >= 2 else None,
        }
    return out


def diff_with_ci(ls: dict, hi_p: float, lo_p: float) -> dict | None:
    """Level mean at hi_p minus level mean at lo_p, with a percentile bootstrap interval."""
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
    y = np.concatenate([by_d[d] for d in sorted(decays)])
    rho = float(spearmanr(x, y).statistic)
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
    return {str(p): {str(d): float(cell(rows, p, d, key).mean()) for d in DECAYS} for p in agrees}


def summarise(rows: list[dict], baseline: list[dict], a_means: dict | None) -> dict:
    main = [r for r in rows if r["condition"] == "main"]
    neg = [r for r in rows if r["condition"] == "neg_control"]
    pos = [r for r in rows if r["condition"] == "pos_control"]

    adm = {p: admitted_decays(main, p) for p in AGREES}
    ls = level_stats(main, adm)
    scorable = all(len(adm[p]) >= 2 for p in AGREES)

    # S1: agreement effect. S1b: graded statistic.
    s1 = diff_with_ci(ls, 0.90, 1.0)
    s1b = diff_with_ci(ls, 0.90, 0.99)
    s1_pass = bool(s1 and s1["estimate"] >= S1_MIN and s1["ci95"][0] >= S1_CI_LO_MIN)
    s1b_pass = bool(s1b and s1b["estimate"] >= S1B_MIN and s1b["ci95"][0] > S1B_CI_LO_MIN)

    # S2 (p <= 0.99) and S3 (p = 1.0): decay range against the size floor and the noise floor.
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

    # Gate 2: memorization flag, for p < 1 only (there are no conflict examples at p = 1).
    memo_flags = []
    for p in AGREES:
        if p >= 1.0:
            continue
        for d in DECAYS:
            tr = float(cell(main, p, d, "train_acc").mean())
            x2p = float(cell(main, p, d, "iid_acc_x2_permuted").mean())
            if tr >= MEMO_TRAIN_ACC and abs(x2p - p) <= MEMO_TOL:
                memo_flags.append({"agree": p, "decay": d, "train_acc": tr,
                                   "iid_acc_x2_permuted": x2p})

    # Gate 3 controls. The admission rule is reported for them, not applied.
    neg_means = [float(cell(neg, 0.5, d, "shifted_acc").mean()) for d in DECAYS]
    neg_range = max(neg_means) - min(neg_means)
    pos_means = cell_means(pos, [0.95, 1.0], "shifted_acc")
    pos_pass = all(POS_LO <= v <= POS_HI for lv in pos_means.values() for v in lv.values())

    # Gate 4: logistic regression baseline, per agreement level.
    bl = {str(p): float(np.mean([b["shifted_acc"] for b in baseline if b["agree"] == p]))
          for p in AGREES}
    mlp_minus_bl = {str(p): {str(d): float(cell(main, p, d, "shifted_acc").mean() - bl[str(p)])
                             for d in DECAYS} for p in AGREES}

    # Gate 6: anomalies.
    lm = [ls[p]["level_mean"] if ls[p] else None for p in AGREES]
    non_monotone = any(a is not None and b is not None and b - a > NONMONO_TOL
                       for a, b in zip(lm, lm[1:]))

    # Replication note: p = 0.95 cells shared with A's decay values.
    replication = None
    if a_means is not None:
        replication = {}
        for d_str, a_val in a_means.items():
            d = float(d_str)
            if d in DECAYS:
                here = float(cell(main, 0.95, d, "shifted_acc").mean())
                replication[d_str] = {"A": a_val, "A2": here, "diff": here - a_val,
                                      "audit_trigger": abs(here - a_val) > REPLICATION_TOL}

    for p in AGREES:                       # bootstrap arrays are not written to JSON
        if ls[p]:
            ls[p].pop("boot_level_mean")

    return {
        "decision": decision,
        "shape_if_S1_passes": shape,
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
        "gate4_logistic_baseline": {"mean_shifted_acc": bl, "mlp_minus_baseline_shifted": mlp_minus_bl},
        "gate6_anomalies": {
            "non_monotone_agreement_curve": non_monotone,
            "memorization_cells_flagged": len(memo_flags),
            "control_failure": (neg_range >= NEG_RANGE_MAX) or (not pos_pass),
        },
        "replication_of_A_at_p_0.95": replication,
    }


def load_a_means(here: str) -> dict | None:
    path = os.path.join(here, "results", A_RESULT_FILE)
    try:
        with open(path) as f:
            return json.load(f)["summary"]["per_decay_means"]["shifted_acc"]
    except (OSError, KeyError, ValueError):
        return None


def env_record() -> dict:
    import scipy
    import sklearn
    import torch

    return {
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "torch": torch.__version__,
        "numpy": np.__version__,
        "scipy": scipy.__version__,
        "sklearn": sklearn.__version__,
        "device": "cpu, 1 thread per run",
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--pilot", action="store_true")
    mode.add_argument("--scored", action="store_true")
    ap.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) - 2))
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    if args.pilot:
        specs = [RunSpec("main", p, d, s, False, pilot=True)
                 for s in PILOT_SEEDS for p in AGREES for d in DECAYS]
    else:
        specs = [RunSpec("main", p, d, s, False)
                 for p in AGREES for d in DECAYS for s in SCORED_SEEDS]
        specs += [RunSpec("neg_control", 0.5, d, s, False) for d in DECAYS for s in SCORED_SEEDS]
        specs += [RunSpec("pos_control", p, d, s, True)
                  for p in (0.95, 1.0) for d in DECAYS for s in SCORED_SEEDS]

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

    here = os.path.dirname(os.path.abspath(__file__))
    baseline = [logistic_baseline(p, s) for p in AGREES for s in SCORED_SEEDS]
    result = {
        "experiment": "AR-016 Experiment A2: data versus fit regime in shortcut use",
        "status": "EXPLORATORY",
        "design": {
            "N_TRAIN": N_TRAIN, "N_TEST": N_TEST, "N_NOISE": N_NOISE, "AGREES": AGREES,
            "DECAYS": DECAYS, "SCORED_SEEDS": SCORED_SEEDS, "HIDDEN": HIDDEN, "LR": LR,
            "BATCH": BATCH, "STEPS": STEPS, "ADMIT_MARGIN": ADMIT_MARGIN,
            "N_BOOT": N_BOOT, "N_PERM": N_PERM, "BOOT_SEED": BOOT_SEED, "PERM_SEED": PERM_SEED,
            "S1_MIN": S1_MIN, "S1_CI_LO_MIN": S1_CI_LO_MIN, "S1B_MIN": S1B_MIN,
            "S1B_CI_LO_MIN": S1B_CI_LO_MIN, "DECAY_RANGE_MIN": DECAY_RANGE_MIN,
            "NEG_RANGE_MAX": NEG_RANGE_MAX, "POS_RANGE": [POS_LO, POS_HI],
            "MEMO_TRAIN_ACC": MEMO_TRAIN_ACC, "MEMO_TOL": MEMO_TOL,
            "REPLICATION_TOL": REPLICATION_TOL, "NONMONO_TOL": NONMONO_TOL,
        },
        "env": env_record(),
        "wall_s": round(time.time() - t0, 1),
        "summary": summarise(rows, baseline, load_a_means(here)),
        "runs": rows,
        "logistic_baseline_runs": baseline,
    }
    out = args.out or os.path.join(here, "results", "A2_data_vs_fit_scored.json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w") as f:
        json.dump(result, f, indent=2)
    print(json.dumps(result["summary"], indent=2))
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
