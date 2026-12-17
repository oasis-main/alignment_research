"""Experiment A3 (AR-020): does the network memorize the conflict examples at p = 0.99?

Pre-registration: shortcut_reliance/PREREG_A3_MEMORIZATION_*.md (the locked file is the
authority; this script implements it). Claim is EXPLORATORY until all eight gates of
RESEARCH_STANDARD.md pass. Follows Experiment A2 (a2_data_vs_fit.py, DATA, GRADED).

Data: as A2 (`make_data` below is A2's function with two new parameters, the number of noise
columns K and the set size n). With K = 18 the draws are identical to A2's function.
Grid: agreement p in AGREES x noise columns K in NOISE_COLS x training size N in N_TRAINS x
weight decay in DECAYS x SCORED_SEEDS. Steps scale with N (equal epochs).
Test sets, drawn in this order after the training set:
  IID (agreement p), shifted (agreement 0.5), conflict (agreement 0.0).

Modes:
  --pilot   Feasibility only. Uses pilot seeds that are NOT in the scored set and prints
            only overall training accuracy and wall time. It never computes a scored metric.
  --scored  The pre-registered sweep plus gate 2, 3, 4 and 6 checks. Writes one JSON file.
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
N_REF = 20_000
N_TRAINS = [20_000, 100_000]
N_TEST = 5_000
NOISE_COLS = [18, 4, 0]
AGREES = [0.95, 0.99]
DECAYS = [0.0, 0.1]
SCORED_SEEDS = list(range(200, 210))    # 200..209 (A used 0..9, A2 used 100..109)
PILOT_SEEDS = [2000, 2001]              # never scored
HIDDEN = 256
LR = 1e-3
BATCH = 256
STEPS_PER_20K = 10_000                  # equal epochs: steps = 10,000 x N / 20,000
SLAB_CENTRES = np.array([-1.0, -0.5, 0.0, 0.5, 1.0])
SLAB_HALF_WIDTH = 0.2
SLAB_LABEL = np.array([1, 0, 1, 0, 1])
N_BOOT = 10_000
BOOT_SEED = 12345

REF = {"agree": 0.99, "k": 18, "n": 20_000}          # reference cell (repeats A2's setting)
CONTRAST = {"agree": 0.95, "k": 18, "n": 20_000}     # M1c
NOISE_REMOVED = {"agree": 0.99, "k": 0, "n": 20_000}  # M2
LARGE_N = {"agree": 0.99, "k": 18, "n": 100_000}     # M3
K4 = {"agree": 0.99, "k": 4, "n": 20_000}            # M4

# Pass marks (accuracy as a fraction; 0.10 = 10 points). Set by Mike, 2026-12-14.
M1_CONF_TRAIN_MIN = 0.90
M1_CONFLICT_MAX = 0.10
M1_NOISE_PERM_MAX = 0.20
M1C_CONFLICT_MIN = 0.80
M1C_NOISE_PERM_MIN = 0.80
M2_MIN = 0.10
M2_CI_LO_MIN = 0.05
M3_COUNT_MIN = 0.10
M3_COUNT_CI_LO_MIN = 0.05
M3_FRACTION_HALF_WIDTH = 0.03
NEG_NOISE_PERM_MIN = 0.95               # gate 3 negative control
POS_CONF_TRAIN_MIN = 0.90               # gate 3 positive control
POS_CONFLICT_MAX = 0.10
A2_TOL = 0.02                           # gate 6: reference cell against A2
A2_RESULT_FILE = "A2_data_vs_fit_scored.json"

CELL_KEYS = ["train_acc", "train_agree_frac", "n_conf_train", "conf_train_acc",
             "agree_train_acc", "conf_train_acc_noise_perm", "conf_train_acc_x2_perm",
             "iid_acc", "shifted_acc", "conflict_acc", "iid_acc_x1_permuted",
             "iid_acc_x2_permuted", "shifted_acc_x1_zeroed", "w1_norm_x1", "w1_norm_x2",
             "w1_norm_noise_mean"]


def make_data(rng: np.random.Generator, n: int, agree: float, k: int = 18,
              drop_x2: bool = False):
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
    noise = rng.normal(0.0, 1.0, size=(n, k))
    if drop_x2:
        # Positive control: x2 carries no label information (replaced by N(0, 1) noise).
        x2 = rng.normal(0.0, 1.0, size=n)
    X = np.column_stack([x1, x2, noise]).astype(np.float32)
    return X, y.astype(np.float32)


@dataclass
class RunSpec:
    condition: str        # "main" | "neg_control" | "pos_control"
    agree: float          # training agreement p
    k: int                # number of noise columns
    n: int                # training-set size
    decay: float
    seed: int
    drop_x2: bool
    pilot: bool = False


def steps_for(n: int) -> int:
    return STEPS_PER_20K * n // N_REF


def run_one(spec: RunSpec) -> dict:
    import torch
    from torch import nn

    torch.set_num_threads(1)
    torch.manual_seed(spec.seed)
    rng = np.random.default_rng(spec.seed)

    Xtr, ytr = make_data(rng, spec.n, spec.agree, spec.k, spec.drop_x2)
    if not spec.pilot:
        Xiid, yiid = make_data(rng, N_TEST, spec.agree, spec.k, spec.drop_x2)
        Xsh, ysh = make_data(rng, N_TEST, 0.5, spec.k, spec.drop_x2)
        Xcf, ycf = make_data(rng, N_TEST, 0.0, spec.k, spec.drop_x2)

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
    for _ in range(steps_for(spec.n)):
        idx = torch.randint(0, spec.n, (BATCH,), generator=g)
        opt.zero_grad(set_to_none=True)
        loss = loss_fn(model(Xt[idx]).squeeze(1), yt[idx])
        loss.backward()
        opt.step()
    model.eval()

    def correct(X: np.ndarray, y: np.ndarray) -> np.ndarray:
        with torch.no_grad():
            pred = (model(torch.from_numpy(X)).squeeze(1) > 0).numpy()
        return pred == (y > 0.5)

    def acc(X: np.ndarray, y: np.ndarray) -> float:
        return float(correct(X, y).mean())

    out = asdict(spec)
    out["steps"] = steps_for(spec.n)
    out["train_acc"] = acc(Xtr, ytr)
    agree_mask = (Xtr[:, 0] > 0) == (ytr > 0.5)
    # Fraction of this seed's training examples where the shortcut agrees with the label.
    out["train_agree_frac"] = float(agree_mask.mean())
    out["wall_s"] = round(time.time() - t0, 2)
    if spec.pilot:
        return out

    conf = ~agree_mask
    out["n_conf_train"] = int(conf.sum())
    c_all = correct(Xtr, ytr)
    out["conf_train_acc"] = float(c_all[conf].mean())
    out["agree_train_acc"] = float(c_all[agree_mask].mean())
    # Training-row scrambles. One row permutation for the whole noise block.
    prm_tr = np.random.default_rng(spec.seed + 20_000)
    if spec.k > 0:
        X = Xtr.copy()
        X[:, 2:] = X[prm_tr.permutation(spec.n), 2:]
        out["conf_train_acc_noise_perm"] = float(correct(X, ytr)[conf].mean())
    else:
        out["conf_train_acc_noise_perm"] = None
    X = Xtr.copy()
    X[:, 1] = X[prm_tr.permutation(spec.n), 1]
    out["conf_train_acc_x2_perm"] = float(correct(X, ytr)[conf].mean())

    out["iid_acc"] = acc(Xiid, yiid)
    out["shifted_acc"] = acc(Xsh, ysh)
    out["conflict_acc"] = acc(Xcf, ycf)
    # A2's gate 2 scrambles, on the test sets.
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
    out["w1_norm_noise_mean"] = (float(np.linalg.norm(w[:, 2:], axis=0).mean())
                                 if spec.k > 0 else None)
    return out


def logistic_baseline(agree: float, k: int, n: int, seed: int) -> dict:
    """Gate 4: logistic regression on the raw inputs (sklearn defaults, C = 1)."""
    from sklearn.linear_model import LogisticRegression

    rng = np.random.default_rng(seed)
    Xtr, ytr = make_data(rng, n, agree, k)
    Xiid, yiid = make_data(rng, N_TEST, agree, k)
    Xsh, ysh = make_data(rng, N_TEST, 0.5, k)
    Xcf, ycf = make_data(rng, N_TEST, 0.0, k)
    clf = LogisticRegression(max_iter=2000).fit(Xtr, ytr)
    conf = (Xtr[:, 0] > 0) != (ytr > 0.5)
    return {
        "agree": agree, "k": k, "n": n, "seed": seed,
        "train_acc": float(clf.score(Xtr, ytr)),
        "conf_train_acc": float((clf.predict(Xtr[conf]) == ytr[conf]).mean()),
        "shifted_acc": float(clf.score(Xsh, ysh)),
        "conflict_acc": float(clf.score(Xcf, ycf)),
    }


# ---------------------------------------------------------------------------------------
# Scoring
# ---------------------------------------------------------------------------------------
def cell(rows: list[dict], c: dict, d: float, key: str) -> np.ndarray:
    """Values of `key` for one (agree, k, n, decay) cell, ordered by seed."""
    rs = sorted((r for r in rows if r["agree"] == c["agree"] and r["k"] == c["k"]
                 and r["n"] == c["n"] and r["decay"] == d), key=lambda r: r["seed"])
    return np.array([np.nan if r[key] is None else r[key] for r in rs], dtype=float)


def mean(rows: list[dict], c: dict, d: float, key: str) -> float | None:
    v = cell(rows, c, d, key)
    return None if v.size == 0 or np.all(np.isnan(v)) else float(np.nanmean(v))


def diff_with_ci(rows: list[dict], a: dict, b: dict, d: float, rng: np.random.Generator) -> dict:
    """Mean shifted accuracy of cell a minus cell b, seeds resampled independently per cell."""
    va = cell(rows, a, d, "shifted_acc")
    vb = cell(rows, b, d, "shifted_acc")
    ia = rng.integers(0, va.size, size=(N_BOOT, va.size))
    ib = rng.integers(0, vb.size, size=(N_BOOT, vb.size))
    boots = va[ia].mean(axis=1) - vb[ib].mean(axis=1)
    lo, hi = np.percentile(boots, [2.5, 97.5])
    return {"estimate": float(va.mean() - vb.mean()), "ci95": [float(lo), float(hi)]}


def all_cells() -> list[dict]:
    return [{"agree": p, "k": k, "n": n} for p in AGREES for k in NOISE_COLS for n in N_TRAINS]


def cell_name(c: dict) -> str:
    return f"p={c['agree']},K={c['k']},N={c['n']}"


def summarise(rows: list[dict], baseline: list[dict], a2_means: dict | None) -> dict:
    main = [r for r in rows if r["condition"] == "main"]
    neg = [r for r in rows if r["condition"] == "neg_control"]
    pos = [r for r in rows if r["condition"] == "pos_control"]
    rng = np.random.default_rng(BOOT_SEED)

    m1, m1c, m2, m3, m4 = {}, {}, {}, {}, {}
    for d in DECAYS:
        ds = str(d)
        ct = mean(main, REF, d, "conf_train_acc")
        cf = mean(main, REF, d, "conflict_acc")
        npm = mean(main, REF, d, "conf_train_acc_noise_perm")
        if ct < M1_CONF_TRAIN_MIN:
            status = "NOT FITTED"          # the network ignores its exceptions
        elif cf <= M1_CONFLICT_MAX and npm <= M1_NOISE_PERM_MAX:
            status = "PASS"
        else:
            status = "FAIL"                # fits its exceptions, but not by memorization
        m1[ds] = {"conf_train_acc": ct, "conflict_acc": cf, "conf_train_acc_noise_perm": npm,
                  "status": status, "pass": status == "PASS"}
        ccf = mean(main, CONTRAST, d, "conflict_acc")
        cnp = mean(main, CONTRAST, d, "conf_train_acc_noise_perm")
        m1c[ds] = {"conflict_acc": ccf, "conf_train_acc_noise_perm": cnp,
                   "pass": bool(ccf >= M1C_CONFLICT_MIN and cnp >= M1C_NOISE_PERM_MIN)}
        r2 = diff_with_ci(main, NOISE_REMOVED, REF, d, rng)
        m2[ds] = {**r2, "pass": bool(r2["estimate"] >= M2_MIN and r2["ci95"][0] >= M2_CI_LO_MIN)}
        r3 = diff_with_ci(main, LARGE_N, REF, d, rng)
        if r3["estimate"] >= M3_COUNT_MIN and r3["ci95"][0] >= M3_COUNT_CI_LO_MIN:
            lab = "COUNT"
        elif (r3["ci95"][0] >= -M3_FRACTION_HALF_WIDTH
              and r3["ci95"][1] <= M3_FRACTION_HALF_WIDTH):
            lab = "FRACTION"
        else:
            lab = "UNRESOLVED"
        m3[ds] = {**r3, "label": lab}
        m4[ds] = {"shifted_acc": mean(main, K4, d, "shifted_acc"),
                  "reference_shifted_acc": mean(main, REF, d, "shifted_acc"),
                  "noise_removed_shifted_acc": mean(main, NOISE_REMOVED, d, "shifted_acc")}

    m1_pass = all(v["pass"] for v in m1.values())
    m1c_pass = all(v["pass"] for v in m1c.values())
    m2_pass = all(v["pass"] for v in m2.values())
    labels = {v["label"] for v in m3.values()}
    m3_label = labels.pop() if len(labels) == 1 else "UNRESOLVED"

    m1_status = {v["status"] for v in m1.values()}
    if not m1c_pass:
        decision = "NOT SCORABLE"
    elif "FAIL" in m1_status:
        decision = "NOT MEMORIZATION"
    elif "NOT FITTED" in m1_status:
        decision = "EXCEPTIONS NOT FITTED"
    elif m2_pass:
        decision = "MEMORIZATION THROUGH NOISE"
    else:
        decision = "MEMORIZATION, NOT ONLY THROUGH NOISE"
    m3_out = m3_label if decision != "NOT SCORABLE" else None

    # Gate 3 controls (p = 0.5 and x2-removed cells, K = 18, N = 20,000).
    neg_c = {"agree": 0.5, "k": 18, "n": N_REF}
    pos_c = {"agree": 0.99, "k": 18, "n": N_REF}
    neg_out = {str(d): mean(neg, neg_c, d, "conf_train_acc_noise_perm") for d in DECAYS}
    neg_pass = all(v >= NEG_NOISE_PERM_MIN for v in neg_out.values())
    pos_out = {str(d): {"conf_train_acc": mean(pos, pos_c, d, "conf_train_acc"),
                        "conflict_acc": mean(pos, pos_c, d, "conflict_acc"),
                        "conf_train_acc_noise_perm": mean(pos, pos_c, d,
                                                          "conf_train_acc_noise_perm")}
               for d in DECAYS}
    pos_pass = all(v["conf_train_acc"] >= POS_CONF_TRAIN_MIN
                   and v["conflict_acc"] <= POS_CONFLICT_MAX for v in pos_out.values())

    # Gate 4: logistic regression baseline per data cell.
    def bl_mean(c: dict, key: str) -> float:
        return float(np.mean([b[key] for b in baseline if b["agree"] == c["agree"]
                              and b["k"] == c["k"] and b["n"] == c["n"]]))
    bl = {cell_name(c): {key: bl_mean(c, key)
                         for key in ("train_acc", "conf_train_acc", "shifted_acc",
                                     "conflict_acc")}
          for c in all_cells()}

    # Gate 6 anomalies.
    m1_split = len(m1_status) > 1
    a2_check = None
    if a2_means is not None:
        a2_check = {}
        for d in DECAYS:
            a2v = a2_means.get("0.99", {}).get(str(d))
            here = mean(main, REF, d, "shifted_acc")
            a2_check[str(d)] = {"A2": a2v, "A3": here,
                                "diff": None if a2v is None else here - a2v,
                                "audit_trigger": a2v is None or abs(here - a2v) > A2_TOL}

    per_cell = {key: {cell_name(c): {str(d): mean(main, c, d, key) for d in DECAYS}
                      for c in all_cells()} for key in CELL_KEYS}

    return {
        "decision": decision,
        "M3_label": m3_out,
        "M1_reference_cell": {"per_decay": m1, "pass": m1_pass,
                              "pass_mark": {"conf_train_acc_min": M1_CONF_TRAIN_MIN,
                                            "conflict_acc_max": M1_CONFLICT_MAX,
                                            "noise_perm_max": M1_NOISE_PERM_MAX}},
        "M1c_contrast_cell": {"per_decay": m1c, "pass": m1c_pass,
                              "pass_mark": {"conflict_acc_min": M1C_CONFLICT_MIN,
                                            "noise_perm_min": M1C_NOISE_PERM_MIN}},
        "M2_noise_removal": {"per_decay": m2, "pass": m2_pass,
                             "pass_mark": [M2_MIN, M2_CI_LO_MIN]},
        "M3_count_or_fraction": {"per_decay": m3, "label": m3_out,
                                 "pass_mark": {"count": [M3_COUNT_MIN, M3_COUNT_CI_LO_MIN],
                                               "fraction_half_width": M3_FRACTION_HALF_WIDTH}},
        "M4_k4_reported": m4,
        "per_cell_means": per_cell,
        "gate3_negative_control": {
            "conf_train_acc_noise_perm": neg_out,
            "per_decay_conf_train_acc": {str(d): mean(neg, neg_c, d, "conf_train_acc")
                                         for d in DECAYS},
            "pass_rule": f"conf_train_acc_noise_perm >= {NEG_NOISE_PERM_MIN} at each decay",
            "pass": neg_pass,
        },
        "gate3_positive_control": {
            "per_decay": pos_out,
            "pass_rule": (f"conf_train_acc >= {POS_CONF_TRAIN_MIN} and conflict_acc <= "
                          f"{POS_CONFLICT_MAX} at each decay"),
            "pass": pos_pass,
        },
        "gate4_logistic_baseline": bl,
        "gate6_anomalies": {
            "M1_status_differs_between_decays": m1_split,
            "reference_cell_vs_A2": a2_check,
            "any_A2_trigger": bool(a2_check and any(v["audit_trigger"]
                                                    for v in a2_check.values())),
            "control_failure": (not neg_pass) or (not pos_pass),
        },
    }


def load_a2_means(here: str) -> dict | None:
    path = os.path.join(here, "results", A2_RESULT_FILE)
    try:
        with open(path) as f:
            return json.load(f)["summary"]["per_cell_means"]["shifted_acc"]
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


def build_specs(pilot: bool) -> list[RunSpec]:
    seeds = PILOT_SEEDS if pilot else SCORED_SEEDS
    specs = [RunSpec("main", c["agree"], c["k"], c["n"], d, s, False, pilot=pilot)
             for c in all_cells() for d in DECAYS for s in seeds]
    if not pilot:
        specs += [RunSpec("neg_control", 0.5, 18, N_REF, d, s, False)
                  for d in DECAYS for s in SCORED_SEEDS]
        specs += [RunSpec("pos_control", 0.99, 18, N_REF, d, s, True)
                  for d in DECAYS for s in SCORED_SEEDS]
    # Long runs first, so the pool does not end on one long run.
    return sorted(specs, key=lambda sp: -sp.n)


def main() -> None:
    ap = argparse.ArgumentParser()
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--pilot", action="store_true")
    mode.add_argument("--scored", action="store_true")
    ap.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) - 2))
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    specs = build_specs(args.pilot)
    t0 = time.time()
    with get_context("spawn").Pool(args.workers) as pool:
        rows = pool.map(run_one, specs, chunksize=1)
    key = lambda r: (r["condition"], r["agree"], r["k"], r["n"], r["decay"], r["seed"])
    rows.sort(key=key)

    if args.pilot:
        for r in rows:
            print(f"pilot seed={r['seed']} p={r['agree']:<5g} K={r['k']:<2d} N={r['n']:<6d} "
                  f"decay={r['decay']:<4g} steps={r['steps']:<5d} "
                  f"train_acc={r['train_acc']:.4f} agree_frac={r['train_agree_frac']:.4f} "
                  f"wall_s={r['wall_s']}")
        print(f"total wall {time.time() - t0:.1f}s")
        return

    here = os.path.dirname(os.path.abspath(__file__))
    baseline = [logistic_baseline(c["agree"], c["k"], c["n"], s)
                for c in all_cells() for s in SCORED_SEEDS]
    result = {
        "experiment": "AR-020 Experiment A3: memorization of the conflict examples at p = 0.99",
        "status": "EXPLORATORY",
        "design": {
            "N_TRAINS": N_TRAINS, "N_TEST": N_TEST, "NOISE_COLS": NOISE_COLS,
            "AGREES": AGREES, "DECAYS": DECAYS, "SCORED_SEEDS": SCORED_SEEDS,
            "HIDDEN": HIDDEN, "LR": LR, "BATCH": BATCH, "STEPS_PER_20K": STEPS_PER_20K,
            "N_BOOT": N_BOOT, "BOOT_SEED": BOOT_SEED,
            "M1": [M1_CONF_TRAIN_MIN, M1_CONFLICT_MAX, M1_NOISE_PERM_MAX],
            "M1c": [M1C_CONFLICT_MIN, M1C_NOISE_PERM_MIN], "M2": [M2_MIN, M2_CI_LO_MIN],
            "M3": [M3_COUNT_MIN, M3_COUNT_CI_LO_MIN, M3_FRACTION_HALF_WIDTH],
            "NEG_NOISE_PERM_MIN": NEG_NOISE_PERM_MIN,
            "POS": [POS_CONF_TRAIN_MIN, POS_CONFLICT_MAX], "A2_TOL": A2_TOL,
        },
        "env": env_record(),
        "wall_s": round(time.time() - t0, 1),
        "summary": summarise(rows, baseline, load_a2_means(here)),
        "runs": rows,
        "logistic_baseline_runs": baseline,
    }
    out = args.out or os.path.join(here, "results", "A3_memorization_scored.json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w") as f:
        json.dump(result, f, indent=2)
    print(json.dumps(result["summary"], indent=2))
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
