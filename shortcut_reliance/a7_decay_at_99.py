"""Experiment A7 (AR-025): does weight decay move shortcut use at 99% agreement?

Pre-registration: shortcut_reliance/PREREG_A7_DECAY_AT_99_*.md (the locked file is the
authority; this script implements it). Follows A4 audit item 1: at p = 0.99 the A4 decay range
was 2.97 points against a 3-point mark. A7 does not re-score A4.

A7 runs A4's run_one() and baselines() unchanged (same data, CNN, optimizer and steps, same
random colour draw), with 40 new seeds and four decay values. This file holds only the run list
and the scorer.

Decision statistic (T1): for each seed s, d_s = shifted_acc(p 0.99, decay 0) minus
shifted_acc(p 0.99, decay 1). Delta99 = mean of d_s over the 40 seeds. Interval: paired
bootstrap (10,000 resamples of the seed list, percentile method, seed 12345).

Modes:
  --scored   The pre-registered run list on local CPU or CUDA, then the scorer. Writes one JSON
             file. The intended runner is a Modal wrapper that calls build_specs(), maps
             a4.run_one over the list, calls baseline_pairs() / a4.baselines(), then calls
             summarise(rows, base) unchanged.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from multiprocessing import get_context

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import a4_colored_mnist as a4  # noqa: E402

# ---------------------------------------------------------------------------------------
# Fixed design values. Changing any of these after the lock is a new pre-registration.
# ---------------------------------------------------------------------------------------
A4_SCIENCE_SHA256 = "74a927d99a9537db190ce2cab81c389a0b9878f4353a90be2095ee30e8cc6471"
AGREES = [0.95, 0.99]
DECAYS = [0.0, 0.1, 0.3, 1.0]
SCORED_SEEDS = list(range(700, 740))      # 700..739 (A4 used 300..309; not reused)
CONTROL_SEEDS = list(range(700, 710))     # 700..709
CONTROL_DECAYS = [0.0, 1.0]
DECISION_P = 0.99
DECISION_DECAYS = (0.0, 1.0)              # d_s = decay 0 minus decay 1
COMPARE_P = 0.95
N_BOOT = 10_000
BOOT_SEED = 12345
N_FLIP = 10_000
FLIP_SEED = 54321
EFFECT_MIN = 0.03                          # 3 points
ADMIT_MARGIN = a4.ADMIT_MARGIN             # 0.005, as A4
NEG_RANGE_MAX = 0.01
POS_LO, POS_HI = 0.45, 0.55
A4_ANCHOR_TOL = 0.03
PRED_LO, PRED_HI = 0.015, 0.045            # Claude Code's prediction, reported only

# A4 cell means of shifted accuracy (seeds 300-309), from results/A4_colored_mnist_scored.json.
A4_CELL_MEANS = {
    (0.95, 0.0): 0.93648, (0.95, 0.1): 0.93638, (0.95, 0.3): 0.93972, (0.95, 1.0): 0.92718,
    (0.99, 0.0): 0.81742, (0.99, 0.1): 0.80582, (0.99, 0.3): 0.79784, (0.99, 1.0): 0.78776,
}

OUTCOMES = ("NOT SCORABLE", "DECAY MATTERS AT 0.99", "SMALL DECAY EFFECT",
            "NO DETECTED DECAY EFFECT", "UNRESOLVED")


def check_science_hash(path: str | None = None) -> str:
    """Stop if a4_colored_mnist.py is not the locked A4 file."""
    path = path or os.path.join(HERE, "a4_colored_mnist.py")
    with open(path, "rb") as f:
        h = hashlib.sha256(f.read()).hexdigest()
    if h != A4_SCIENCE_SHA256:
        raise SystemExit(f"a4_colored_mnist.py SHA-256 {h} is not the locked {A4_SCIENCE_SHA256}")
    return h


# ---------------------------------------------------------------------------------------
# Run list
# ---------------------------------------------------------------------------------------
def build_specs(cache: str, device: str = "cpu") -> list[a4.RunSpec]:
    """320 main runs, 20 negative-control runs, 20 positive-control runs."""
    specs = [a4.RunSpec("main", p, d, s, False, cache, device=device)
             for p in AGREES for d in DECAYS for s in SCORED_SEEDS]
    specs += [a4.RunSpec("neg_control", 0.5, d, s, False, cache, device=device)
              for d in CONTROL_DECAYS for s in CONTROL_SEEDS]
    specs += [a4.RunSpec("pos_control", DECISION_P, d, s, True, cache, device=device)
              for d in CONTROL_DECAYS for s in CONTROL_SEEDS]
    return specs


def baseline_pairs() -> list[tuple[float, int]]:
    """80 baseline runs: a4.baselines(agree, seed, cache) for each pair."""
    return [(p, s) for p in AGREES for s in SCORED_SEEDS]


def expected_keys() -> list[tuple]:
    return [(s.condition, s.agree, s.decay, s.seed) for s in build_specs("", "cpu")]


def check_complete(rows: list[dict], base: list[dict]) -> None:
    """Every expected row present exactly once, and no extra row."""
    got = [(r["condition"], r["agree"], r["decay"], r["seed"]) for r in rows]
    exp = expected_keys()
    if sorted(got) != sorted(exp):
        missing = set(exp) - set(got)
        extra = set(got) - set(exp)
        dup = len(got) - len(set(got))
        raise ValueError(f"run rows incomplete: {len(missing)} missing, {len(extra)} extra, "
                         f"{dup} duplicated")
    gotb = sorted((b["agree"], b["seed"]) for b in base)
    if gotb != sorted(baseline_pairs()):
        raise ValueError("baseline rows incomplete or duplicated")


# ---------------------------------------------------------------------------------------
# Scoring
# ---------------------------------------------------------------------------------------
def by_seed(rows: list[dict], cond: str, p: float, d: float, key: str,
            seeds: list[int]) -> np.ndarray:
    m = {r["seed"]: r.get(key) for r in rows
         if r["condition"] == cond and r["agree"] == p and r["decay"] == d}
    return np.array([np.nan if m.get(s) is None else m[s] for s in seeds], dtype=float)


def admitted(rows: list[dict], p: float, d: float) -> bool:
    tr = by_seed(rows, "main", p, d, "train_acc", SCORED_SEEDS)
    fr = by_seed(rows, "main", p, d, "train_agree_frac", SCORED_SEEDS)
    return bool(np.all(np.isfinite(tr)) and np.all(tr >= fr - ADMIT_MARGIN))


def boot_index(n: int) -> np.ndarray:
    """One paired resampling of the seed list per draw, shared by every statistic."""
    return np.random.default_rng(BOOT_SEED).integers(0, n, size=(N_BOOT, n))


def paired(rows: list[dict], p: float, d_lo: float, d_hi: float, key: str,
           idx: np.ndarray) -> dict:
    a = by_seed(rows, "main", p, d_lo, key, SCORED_SEEDS)
    b = by_seed(rows, "main", p, d_hi, key, SCORED_SEEDS)
    d = a - b
    if not np.all(np.isfinite(d)):
        return {"mean": None, "ci": None, "per_seed": None}
    draws = d[idx].mean(axis=1)
    lo, hi = np.percentile(draws, [2.5, 97.5])
    return {"mean": float(d.mean()), "ci": [float(lo), float(hi)], "sd": float(d.std(ddof=1)),
            "n_positive": int((d > 0).sum()), "n_negative": int((d < 0).sum()),
            "per_seed": [float(x) for x in d]}


def sign_flip_p(d: list[float]) -> float:
    """Two-sided sign-flip test of mean(d) = 0."""
    x = np.asarray(d, dtype=float)
    rng = np.random.default_rng(FLIP_SEED)
    signs = rng.choice(np.array([-1.0, 1.0]), size=(N_FLIP, x.size))
    null = np.abs((signs * x).mean(axis=1))
    return float((1 + np.sum(null >= abs(x.mean()))) / (N_FLIP + 1))


def decide(delta: float, ci: list[float]) -> str:
    """The pre-registered T1 decision. The interval excludes 0 only if lo > 0 or hi < 0."""
    lo, hi = ci
    if lo > 0 or hi < 0:
        return "DECAY MATTERS AT 0.99" if abs(delta) >= EFFECT_MIN else "SMALL DECAY EFFECT"
    if lo > -EFFECT_MIN and hi < EFFECT_MIN:
        return "NO DETECTED DECAY EFFECT"
    return "UNRESOLVED"


def summarise(rows: list[dict], base: list[dict]) -> dict:
    check_complete(rows, base)
    idx = boot_index(len(SCORED_SEEDS))
    adm = {f"{p}/{d}": admitted(rows, p, d) for p in AGREES for d in DECAYS}
    cell_means = {f"{p}/{d}": float(np.mean(by_seed(rows, "main", p, d, "shifted_acc",
                                                   SCORED_SEEDS)))
                  for p in AGREES for d in DECAYS}

    lo_d, hi_d = DECISION_DECAYS
    scorable = adm[f"{DECISION_P}/{lo_d}"] and adm[f"{DECISION_P}/{hi_d}"]
    t1 = paired(rows, DECISION_P, lo_d, hi_d, "shifted_acc", idx)
    outcome = decide(t1["mean"], t1["ci"]) if scorable else "NOT SCORABLE"

    t2 = sign_flip_p(t1["per_seed"])
    t3 = {str(d): paired(rows, DECISION_P, 0.0, d, "shifted_acc", idx) for d in (0.1, 0.3)}
    t4_95 = paired(rows, COMPARE_P, lo_d, hi_d, "shifted_acc", idx)
    inter = np.asarray(t1["per_seed"]) - np.asarray(t4_95["per_seed"])
    inter_draws = inter[idx].mean(axis=1)
    t4 = {"delta95": t4_95,
          "delta99_minus_delta95": {"mean": float(inter.mean()),
                                    "ci": [float(x) for x in
                                           np.percentile(inter_draws, [2.5, 97.5])]}}

    # Gate 2: the same paired difference in conflict accuracy and in the shape swap.
    g2 = {k: paired(rows, DECISION_P, lo_d, hi_d, k, idx)
          for k in ("conflict_acc", "conf_train_acc_shape_swap", "conf_train_acc")}
    c_ci = g2["conflict_acc"]["ci"]
    g2_audit = (outcome in ("DECAY MATTERS AT 0.99", "SMALL DECAY EFFECT")
                and c_ci is not None and c_ci[0] <= 0 <= c_ci[1])

    # Gate 3: controls.
    neg = {d: float(np.mean(by_seed(rows, "neg_control", 0.5, d, "shifted_acc",
                                     CONTROL_SEEDS))) for d in CONTROL_DECAYS}
    neg_range = max(neg.values()) - min(neg.values())
    pos = {d: float(np.mean(by_seed(rows, "pos_control", DECISION_P, d, "shifted_acc",
                                     CONTROL_SEEDS))) for d in CONTROL_DECAYS}
    pos_pass = all(POS_LO <= v <= POS_HI for v in pos.values())

    # Gate 4: baselines.
    bl = {}
    for p in AGREES:
        bs = [b for b in base if b["agree"] == p]
        bl[str(p)] = {k: float(np.mean([b[k] for b in bs]))
                      for k in ("colour_only_shifted_acc", "logreg_shifted_acc",
                                "colour_only_conflict_acc", "logreg_conflict_acc")}
    cnn_minus = {f"{p}/{d}": {"minus_colour_only": cell_means[f"{p}/{d}"]
                              - bl[str(p)]["colour_only_shifted_acc"],
                              "minus_logreg": cell_means[f"{p}/{d}"]
                              - bl[str(p)]["logreg_shifted_acc"]}
                 for p in AGREES for d in DECAYS}

    # Gate 6: anomalies.
    anchor = {f"{p}/{d}": cell_means[f"{p}/{d}"] - A4_CELL_MEANS[(p, d)]
              for p in AGREES for d in DECAYS}
    anchor_flags = [k for k, v in anchor.items() if abs(v) > A4_ANCHOR_TOL]
    control_failure = (neg_range >= NEG_RANGE_MAX) or (not pos_pass)

    pred = (t1["mean"] is not None and PRED_LO <= t1["mean"] <= PRED_HI
            and outcome in ("DECAY MATTERS AT 0.99", "SMALL DECAY EFFECT"))

    return {
        "outcome": outcome,
        "sign": None if t1["mean"] is None else ("more decay, more shortcut use"
                                                 if t1["mean"] > 0 else
                                                 "more decay, less shortcut use"
                                                 if t1["mean"] < 0 else "zero"),
        "admitted": adm,
        "cell_mean_shifted_acc": cell_means,
        "T1_delta99": t1,
        "T2_sign_flip_p_two_sided": t2,
        "T3_dose_vs_decay0": t3,
        "T4_comparison_level": t4,
        "gate2_score_dependence": {"paired_decay0_minus_decay1": g2,
                                   "audit_shifted_effect_not_in_conflict": g2_audit},
        "gate3_controls": {"neg_control_means": neg, "neg_range": neg_range,
                           "neg_pass": neg_range < NEG_RANGE_MAX,
                           "pos_control_means": pos, "pos_pass": pos_pass},
        "gate4_baselines": {"means": bl, "cnn_minus_baseline_shifted": cnn_minus},
        "gate6_anomalies": {"a4_anchor_difference": anchor,
                            "a4_anchor_flags": anchor_flags,
                            "control_failure": control_failure},
        "prediction_claude_code_held": pred,
    }


# ---------------------------------------------------------------------------------------
# Local run (CPU or CUDA). The Modal wrapper is the intended runner.
# ---------------------------------------------------------------------------------------
def _baseline(args: tuple) -> dict:
    p, s, cache = args
    return a4.baselines(p, s, cache)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--scored", action="store_true", required=True)
    ap.add_argument("--data-dir", default=os.path.join(HERE, "data", "mnist"))
    ap.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) - 2))
    ap.add_argument("--device", choices=["cpu", "cuda"], default="cpu")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    science = check_science_hash()
    cache = os.path.join(args.data_dir, a4.CACHE_NAME)
    if not os.path.exists(cache):
        raise SystemExit(f"{cache} not found. Run a4_colored_mnist.py --prepare first.")
    t0 = time.time()
    with get_context("spawn").Pool(args.workers) as pool:
        base = pool.map(_baseline, [(p, s, cache) for p, s in baseline_pairs()], chunksize=1)
        rows = pool.map(a4.run_one, build_specs(cache, args.device), chunksize=1)
    result = {
        "experiment": "AR-025 Experiment A7: weight decay at 99% agreement",
        "status": "EXPLORATORY",
        "a4_science_sha256": science,
        "design": {"AGREES": AGREES, "DECAYS": DECAYS, "SCORED_SEEDS": SCORED_SEEDS,
                   "CONTROL_SEEDS": CONTROL_SEEDS, "CONTROL_DECAYS": CONTROL_DECAYS,
                   "DECISION": [DECISION_P, list(DECISION_DECAYS)], "N_BOOT": N_BOOT,
                   "BOOT_SEED": BOOT_SEED, "N_FLIP": N_FLIP, "FLIP_SEED": FLIP_SEED,
                   "EFFECT_MIN": EFFECT_MIN, "ADMIT_MARGIN": ADMIT_MARGIN,
                   "NEG_RANGE_MAX": NEG_RANGE_MAX, "POS_RANGE": [POS_LO, POS_HI],
                   "A4_ANCHOR_TOL": A4_ANCHOR_TOL},
        "env": a4.env_record(args.data_dir),
        "wall_s": round(time.time() - t0, 1),
        "summary": summarise(rows, base),
        "runs": rows,
        "baseline_runs": base,
    }
    out = args.out or os.path.join(HERE, "results", "A7_decay_at_99_scored.json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w") as f:
        json.dump(result, f, indent=2)
    print(json.dumps({k: result["summary"][k] for k in ("outcome", "sign", "T1_delta99")},
                     indent=2, default=str))
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
