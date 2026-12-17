"""Unit tests for the A7 run list and scorer. No MNIST, GPU or Modal needed.

Run: python -m unittest discover -s shortcut_reliance -p test_a7_decay_at_99.py
"""

import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import a7_decay_at_99 as a7  # noqa: E402


def synthetic(effect99: float = 0.0, effect95: float = 0.0, noise: float = 0.02,
              fail_admit: tuple | None = None, seed: int = 0):
    """Rows with shifted_acc(decay d) = base - effect * (d / 1.0) + seed noise shared by cells.

    The noise term per seed is shared across decay values (paired, as in the real design) plus
    a small independent part per cell.
    """
    rng = np.random.default_rng(seed)
    seed_term = {s: rng.normal(0, noise) for s in a7.SCORED_SEEDS}
    rows = []
    for spec in a7.build_specs("", "cpu"):
        r = {"condition": spec.condition, "agree": spec.agree, "decay": spec.decay,
             "seed": spec.seed, "train_agree_frac": spec.agree, "train_acc": 1.0}
        if spec.condition == "main":
            base = 0.81 if spec.agree == 0.99 else 0.935
            eff = effect99 if spec.agree == 0.99 else effect95
            v = base - eff * spec.decay + seed_term[spec.seed] + rng.normal(0, 0.003)
            r.update(shifted_acc=v, conflict_acc=v - 0.18, conf_train_acc=1.0,
                     conf_train_acc_shape_swap=v - 0.19)
            if fail_admit and (spec.agree, spec.decay) == fail_admit:
                r["train_acc"] = spec.agree - 0.05
        elif spec.condition == "neg_control":
            r.update(shifted_acc=0.978 + rng.normal(0, 0.001), train_agree_frac=0.5)
        else:
            r.update(shifted_acc=0.5 + rng.normal(0, 0.003))
        rows.append(r)
    base = [{"agree": p, "seed": s, "colour_only_shifted_acc": 0.502,
             "logreg_shifted_acc": 0.6, "colour_only_conflict_acc": 0.0,
             "logreg_conflict_acc": 0.3} for p, s in a7.baseline_pairs()]
    return rows, base


class RunList(unittest.TestCase):
    def test_counts(self):
        specs = a7.build_specs("", "cpu")
        cond = [s.condition for s in specs]
        self.assertEqual(cond.count("main"), 320)
        self.assertEqual(cond.count("neg_control"), 20)
        self.assertEqual(cond.count("pos_control"), 20)
        self.assertEqual(len(a7.baseline_pairs()), 80)

    def test_seeds_new(self):
        self.assertEqual(len(a7.SCORED_SEEDS), 40)
        self.assertFalse(set(a7.SCORED_SEEDS) & set(range(300, 310)))
        self.assertFalse(set(a7.SCORED_SEEDS) & set(range(0, 310)))

    def test_controls(self):
        specs = a7.build_specs("", "cpu")
        self.assertTrue(all(s.shape_free for s in specs if s.condition == "pos_control"))
        self.assertTrue(all(s.agree == 0.5 for s in specs if s.condition == "neg_control"))

    def test_science_hash(self):
        self.assertEqual(a7.check_science_hash(), a7.A4_SCIENCE_SHA256)


class Completeness(unittest.TestCase):
    def test_missing_row(self):
        rows, base = synthetic()
        with self.assertRaises(ValueError):
            a7.summarise(rows[1:], base)

    def test_duplicate_row(self):
        rows, base = synthetic()
        with self.assertRaises(ValueError):
            a7.summarise(rows + rows[:1], base)

    def test_missing_baseline(self):
        rows, base = synthetic()
        with self.assertRaises(ValueError):
            a7.summarise(rows, base[1:])


class Decide(unittest.TestCase):
    def test_table(self):
        self.assertEqual(a7.decide(0.04, [0.03, 0.05]), "DECAY MATTERS AT 0.99")
        self.assertEqual(a7.decide(-0.04, [-0.05, -0.03]), "DECAY MATTERS AT 0.99")
        self.assertEqual(a7.decide(0.03, [0.02, 0.04]), "DECAY MATTERS AT 0.99")
        self.assertEqual(a7.decide(0.02, [0.01, 0.03]), "SMALL DECAY EFFECT")
        self.assertEqual(a7.decide(-0.01, [-0.02, -0.001]), "SMALL DECAY EFFECT")
        self.assertEqual(a7.decide(0.005, [-0.01, 0.02]), "NO DETECTED DECAY EFFECT")
        self.assertEqual(a7.decide(0.01, [-0.01, 0.04]), "UNRESOLVED")
        self.assertEqual(a7.decide(-0.01, [-0.04, 0.01]), "UNRESOLVED")

    def test_zero_on_boundary_counts_as_included(self):
        self.assertEqual(a7.decide(0.01, [0.0, 0.02]), "NO DETECTED DECAY EFFECT")


class Summarise(unittest.TestCase):
    def test_large_effect(self):
        s = a7.summarise(*synthetic(effect99=0.05))
        self.assertEqual(s["outcome"], "DECAY MATTERS AT 0.99")
        self.assertEqual(s["sign"], "more decay, more shortcut use")
        self.assertAlmostEqual(s["T1_delta99"]["mean"], 0.05, delta=0.003)
        self.assertLess(s["T2_sign_flip_p_two_sided"], 0.001)

    def test_small_effect(self):
        s = a7.summarise(*synthetic(effect99=0.02))
        self.assertEqual(s["outcome"], "SMALL DECAY EFFECT")
        self.assertTrue(s["prediction_claude_code_held"])

    def test_no_effect(self):
        s = a7.summarise(*synthetic(effect99=0.0))
        self.assertEqual(s["outcome"], "NO DETECTED DECAY EFFECT")

    def test_paired_seed_term_cancels(self):
        # A large per-seed term shared across decay values must not widen the paired interval.
        s = a7.summarise(*synthetic(effect99=0.0, noise=0.2))
        lo, hi = s["T1_delta99"]["ci"]
        self.assertLess(hi - lo, 0.01)

    def test_not_scorable(self):
        s = a7.summarise(*synthetic(effect99=0.05, fail_admit=(0.99, 1.0)))
        self.assertEqual(s["outcome"], "NOT SCORABLE")

    def test_admission_elsewhere_does_not_block(self):
        s = a7.summarise(*synthetic(effect99=0.05, fail_admit=(0.99, 0.3)))
        self.assertEqual(s["outcome"], "DECAY MATTERS AT 0.99")
        self.assertFalse(s["admitted"]["0.99/0.3"])

    def test_controls_and_anchor(self):
        s = a7.summarise(*synthetic())
        self.assertTrue(s["gate3_controls"]["neg_pass"])
        self.assertTrue(s["gate3_controls"]["pos_pass"])
        self.assertFalse(s["gate6_anomalies"]["control_failure"])
        self.assertEqual(s["gate6_anomalies"]["a4_anchor_flags"], [])

    def test_anchor_flag(self):
        rows, base = synthetic()
        for r in rows:
            if r["condition"] == "main" and r["agree"] == 0.95 and r["decay"] == 0.0:
                r["shifted_acc"] -= 0.05
        s = a7.summarise(rows, base)
        self.assertIn("0.95/0.0", s["gate6_anomalies"]["a4_anchor_flags"])

    def test_deterministic(self):
        a = a7.summarise(*synthetic(effect99=0.02))
        b = a7.summarise(*synthetic(effect99=0.02))
        self.assertEqual(a, b)


if __name__ == "__main__":
    unittest.main()
