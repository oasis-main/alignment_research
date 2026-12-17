"""Experiment A (AR-011): weight decay and shortcut reliance.

Pre-registration: shortcut_reliance/PREREG_A_WEIGHT_DECAY_*.md (the locked file is the
authority; this script implements it). Claim is EXPLORATORY until all eight gates of
RESEARCH_STANDARD.md pass.

Data (generated per seed), 20 input dimensions, binary label y in {0, 1}:
  x1  shortcut. sign(x1) agrees with y with probability `agree` (0.95 in training).
      |x1| ~ U[0.1, 1.0], so x1 is linearly separable with margin 0.1 when it agrees.
  x2  true feature. A 5-slab coordinate in the style of Shah et al. 2020. Slab centres
      -1, -0.5, 0, 0.5, 1; half-width 0.2. y = 1 in slabs {-1, 0, 1}, y = 0 in {-0.5, 0.5}.
      x2 determines y exactly but needs a piecewise decision rule.
  x3..x20  18 dimensions of N(0, 1) noise.
Test sets: IID (agree = 0.95) and shifted (agree = 0.5, x1 independent of y).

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
TRAIN_AGREE = 0.95
DECAYS = [0.0, 1e-4, 1e-3, 1e-2, 1e-1, 1.0]
SCORED_SEEDS = list(range(10))          # 0..9
PILOT_SEEDS = [1000, 1001]              # never scored
HIDDEN = 256
LR = 1e-3
BATCH = 256
STEPS = 10_000
ADMIT_TRAIN_ACC = 0.99
SLAB_CENTRES = np.array([-1.0, -0.5, 0.0, 0.5, 1.0])
SLAB_HALF_WIDTH = 0.2
SLAB_LABEL = np.array([1, 0, 1, 0, 1])
N_BOOT = 10_000
BOOT_SEED = 12345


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
    decay: float
    seed: int
    train_agree: float
    drop_x2: bool
    pilot: bool = False


def run_one(spec: RunSpec) -> dict:
    import torch
    from torch import nn

    torch.set_num_threads(1)
    torch.manual_seed(spec.seed)
    rng = np.random.default_rng(spec.seed)

    Xtr, ytr = make_data(rng, N_TRAIN, spec.train_agree, spec.drop_x2)
    if not spec.pilot:
        Xiid, yiid = make_data(rng, N_TEST, TRAIN_AGREE, spec.drop_x2)
        Xsh, ysh = make_data(rng, N_TEST, 0.5, spec.drop_x2)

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
    out["wall_s"] = round(time.time() - t0, 2)
    if spec.pilot:
        return out

    out["iid_acc"] = acc(Xiid, yiid)
    out["shifted_acc"] = acc(Xsh, ysh)
    # Secondary metric and gate 2/3 scrambles, on the IID test set.
    prm = np.random.default_rng(spec.seed + 10_000)
    X = Xiid.copy(); X[:, 0] = prm.permutation(X[:, 0])
    out["iid_acc_x1_permuted"] = acc(X, yiid)
    X = Xiid.copy(); X[:, 1] = prm.permutation(X[:, 1])
    out["iid_acc_x2_permuted"] = acc(X, yiid)
    X = Xiid.copy(); X[:, 0] = 0.0
    out["iid_acc_x1_zeroed"] = acc(X, yiid)
    X = Xsh.copy(); X[:, 0] = 0.0
    out["shifted_acc_x1_zeroed"] = acc(X, ysh)
    # Gate 2: the learned first-layer weight norm on each input column.
    w = model[0].weight.detach().numpy()
    out["w1_norm_x1"] = float(np.linalg.norm(w[:, 0]))
    out["w1_norm_x2"] = float(np.linalg.norm(w[:, 1]))
    out["w1_norm_noise_mean"] = float(np.linalg.norm(w[:, 2:], axis=0).mean())
    return out


def logistic_baseline(seed: int) -> dict:
    """Gate 4: logistic regression on the raw 20 inputs (sklearn defaults, C = 1)."""
    from sklearn.linear_model import LogisticRegression

    rng = np.random.default_rng(seed)
    Xtr, ytr = make_data(rng, N_TRAIN, TRAIN_AGREE)
    Xiid, yiid = make_data(rng, N_TEST, TRAIN_AGREE)
    Xsh, ysh = make_data(rng, N_TEST, 0.5)
    clf = LogisticRegression(max_iter=2000).fit(Xtr, ytr)
    return {
        "seed": seed,
        "train_acc": float(clf.score(Xtr, ytr)),
        "iid_acc": float(clf.score(Xiid, yiid)),
        "shifted_acc": float(clf.score(Xsh, ysh)),
    }


# ---------------------------------------------------------------------------------------
# Scoring
# ---------------------------------------------------------------------------------------
def admitted_decays(rows: list[dict]) -> list[float]:
    keep = []
    for d in DECAYS:
        accs = [r["train_acc"] for r in rows if r["decay"] == d]
        if len(accs) == len(SCORED_SEEDS) and min(accs) >= ADMIT_TRAIN_ACC:
            keep.append(d)
    return keep


def spearman_with_ci(rows: list[dict], decays: list[float]) -> dict:
    from scipy.stats import spearmanr

    if len(decays) < 2:
        return {"n_values": len(decays), "rho": None, "ci95": None}
    rank = {d: i for i, d in enumerate(sorted(decays))}
    by_d = {d: np.array([r["shifted_acc"] for r in rows if r["decay"] == d]) for d in decays}
    x = np.concatenate([[rank[d]] * len(by_d[d]) for d in decays])
    y = np.concatenate([by_d[d] for d in decays])
    rho = float(spearmanr(x, y).statistic)
    rng = np.random.default_rng(BOOT_SEED)
    boots = np.empty(N_BOOT)
    for b in range(N_BOOT):
        # Resample seeds with replacement inside each decay value.
        yb = np.concatenate([rng.choice(by_d[d], size=len(by_d[d]), replace=True) for d in decays])
        boots[b] = spearmanr(x, yb).statistic
    boots = boots[~np.isnan(boots)]
    # A constant accuracy vector gives an undefined Spearman (NaN). Report it as undefined.
    ci = [float(v) for v in np.percentile(boots, [2.5, 97.5])] if boots.size else None
    means = {str(d): float(by_d[d].mean()) for d in decays}
    drop = float(by_d[min(decays)].mean() - by_d[max(decays)].mean())
    return {
        "n_values": len(decays),
        "decays": decays,
        "rho": None if np.isnan(rho) else rho,
        "ci95": ci,
        "n_boot_valid": int(boots.size),
        "mean_shifted_acc": means,
        "drop_first_to_last": drop,
    }


def summarise(rows: list[dict], baseline: list[dict]) -> dict:
    main = [r for r in rows if r["condition"] == "main"]
    neg = [r for r in rows if r["condition"] == "neg_control"]
    pos = [r for r in rows if r["condition"] == "pos_control"]

    adm = admitted_decays(main)
    primary = spearman_with_ci(main, adm)
    scorable = primary["rho"] is not None and primary["ci95"] is not None
    passed = (
        scorable
        and primary["rho"] <= -0.6
        and primary["ci95"][1] < 0
        and primary["drop_first_to_last"] >= 0.05
    )
    falsified = scorable and (primary["ci95"][0] <= 0 <= primary["ci95"][1] or primary["rho"] > 0)

    def per_decay(rs, key):
        return {str(d): float(np.mean([r[key] for r in rs if r["decay"] == d])) for d in DECAYS}

    neg_adm = admitted_decays(neg)
    neg_s = spearman_with_ci(neg, neg_adm)
    pos_means = per_decay(pos, "shifted_acc")

    bl_shift = float(np.mean([b["shifted_acc"] for b in baseline]))
    return {
        "primary_admitted_only": primary,
        "secondary_all_values": spearman_with_ci(main, DECAYS),
        "excluded_decays": [d for d in DECAYS if d not in adm],
        "decision": (
            "NOT SCORABLE" if not scorable
            else "PASS" if passed
            else "FALSIFIED" if falsified
            else "NOT PASSED, NOT FALSIFIED"
        ),
        "per_decay_means": {
            k: per_decay(main, k)
            for k in ["train_acc", "iid_acc", "shifted_acc", "iid_acc_x1_permuted",
                      "iid_acc_x2_permuted", "iid_acc_x1_zeroed", "shifted_acc_x1_zeroed",
                      "w1_norm_x1", "w1_norm_x2", "w1_norm_noise_mean"]
        },
        "gate3_negative_control": {
            "admitted": neg_adm,
            "spearman": neg_s,
            "per_decay_shifted": per_decay(neg, "shifted_acc"),
            "pass_rule": "bootstrap 95% CI of Spearman includes 0",
            "pass": neg_s["ci95"] is not None and neg_s["ci95"][0] <= 0 <= neg_s["ci95"][1],
        },
        "gate3_positive_control": {
            "per_decay_shifted": pos_means,
            "per_decay_train": per_decay(pos, "train_acc"),
            "pass_rule": "mean shifted accuracy in [0.45, 0.55] at every decay value",
            "pass": all(0.45 <= v <= 0.55 for v in pos_means.values()),
        },
        "gate4_logistic_baseline": {
            "mean_shifted_acc": bl_shift,
            "mean_iid_acc": float(np.mean([b["iid_acc"] for b in baseline])),
            "mlp_minus_baseline_shifted": {
                str(d): float(np.mean([r["shifted_acc"] for r in main if r["decay"] == d]) - bl_shift)
                for d in DECAYS
            },
        },
    }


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
        specs = [RunSpec("main", d, s, TRAIN_AGREE, False, pilot=True)
                 for s in PILOT_SEEDS for d in DECAYS]
    else:
        specs = [RunSpec("main", d, s, TRAIN_AGREE, False) for d in DECAYS for s in SCORED_SEEDS]
        specs += [RunSpec("neg_control", d, s, 0.5, False) for d in DECAYS for s in SCORED_SEEDS]
        specs += [RunSpec("pos_control", d, s, TRAIN_AGREE, True) for d in DECAYS for s in SCORED_SEEDS]

    t0 = time.time()
    with get_context("spawn").Pool(args.workers) as pool:
        rows = pool.map(run_one, specs, chunksize=1)

    if args.pilot:
        for r in rows:
            print(f"pilot seed={r['seed']} decay={r['decay']:<7g} train_acc={r['train_acc']:.4f} wall_s={r['wall_s']}")
        print(f"total wall {time.time() - t0:.1f}s")
        return

    baseline = [logistic_baseline(s) for s in SCORED_SEEDS]
    result = {
        "experiment": "AR-011 Experiment A: weight decay and shortcut reliance",
        "status": "EXPLORATORY",
        "design": {
            "N_TRAIN": N_TRAIN, "N_TEST": N_TEST, "N_NOISE": N_NOISE, "TRAIN_AGREE": TRAIN_AGREE,
            "DECAYS": DECAYS, "SCORED_SEEDS": SCORED_SEEDS, "HIDDEN": HIDDEN, "LR": LR,
            "BATCH": BATCH, "STEPS": STEPS, "ADMIT_TRAIN_ACC": ADMIT_TRAIN_ACC,
            "N_BOOT": N_BOOT, "BOOT_SEED": BOOT_SEED,
        },
        "env": env_record(),
        "wall_s": round(time.time() - t0, 1),
        "summary": summarise(rows, baseline),
        "runs": rows,
        "logistic_baseline_runs": baseline,
    }
    out = args.out or os.path.join(os.path.dirname(__file__), "results", "A_weight_decay_scored.json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w") as f:
        json.dump(result, f, indent=2)
    print(json.dumps(result["summary"], indent=2))
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
