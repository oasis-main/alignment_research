"""Dependency-free wrapper safety tests. No Modal calls, MNIST, or training.
Run: python3 -m unittest discover -s shortcut_reliance -p test_a4_modal.py -v
These mocks do NOT validate Modal serialization, CUDA, or package availability.
"""
import ast
from dataclasses import dataclass, asdict
import importlib.util
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent

class FakeImage:
    def __getattr__(self, name):
        return lambda *a, **kw: self

class FakeApp:
    def __init__(self, *a, **kw):
        self.app_id = "test-only"
        self.options = {}
    def function(self, **kw):
        def deco(f):
            self.options[f.__name__] = kw
            return f
        return deco
    def local_entrypoint(self):
        return lambda f: f

fake_modal = types.SimpleNamespace(Image=FakeImage(), App=FakeApp, is_local=lambda: True)
with patch.dict(sys.modules, {"modal": fake_modal}):
    module_spec = importlib.util.spec_from_file_location("a4_modal_under_test", HERE / "a4_modal.py")
    m = importlib.util.module_from_spec(module_spec)
    module_spec.loader.exec_module(m)

# Load only constants + RunSpec/build_specs, so testing the exact author's grid
# needs no numpy/torch and cannot execute training.
tree = ast.parse((HERE / "a4_colored_mnist.py").read_text())
nodes = [n for n in tree.body if isinstance(n, ast.Assign) and any(
    isinstance(t, ast.Name) and t.id in {"AGREES", "DECAYS", "SCORED_SEEDS", "PILOT_SEEDS"}
    for t in n.targets)]
nodes += [n for n in tree.body if isinstance(n, (ast.ClassDef, ast.FunctionDef))
          and n.name in {"RunSpec", "build_specs"}]
grid = {"dataclass": dataclass}
exec(compile(ast.Module(body=nodes, type_ignores=[]), "author_grid", "exec"), grid)


def specs(pilot=True):
    return [asdict(s) for s in grid["build_specs"](pilot, "/a4-data/mnist14.npz", "cuda")]


def row(s):
    return {**{k: v for k, v in s.items() if k != "cache"},
            "train_acc": .99, "train_agree_frac": .95, "wall_s": 10.0}

class SafetyTests(unittest.TestCase):
    def test_pilot_grid(self):
        ss = specs()
        self.assertEqual(len(ss), 64)
        self.assertEqual({s["seed"] for s in ss}, {3000, 3001})
        self.assertTrue(all(s["pilot"] and s["device"] == "cuda" for s in ss))
    def test_scored_grid_unchanged(self):
        ss = specs(False)
        self.assertEqual(len(ss), 560)
        self.assertEqual(sum(s["condition"] == "main" for s in ss), 320)
        self.assertTrue({s["seed"] for s in ss}.isdisjoint({3000, 3001}))
    def test_valid_unordered_rows(self):
        ss = specs()
        m.validate_rows(ss, [row(s) for s in reversed(ss)])
    def test_missing_run(self):
        ss = specs()
        with self.assertRaises(ValueError): m.validate_rows(ss, [row(s) for s in ss[:-1]])
    def test_duplicate_run(self):
        ss = specs()
        with self.assertRaises(ValueError): m.validate_rows(ss, [row(s) for s in ss] + [row(ss[0])])
    def test_duplicate_expected(self):
        ss = specs()[:1] * 2
        with self.assertRaises(ValueError): m.validate_rows(ss, [row(s) for s in ss])
    def test_unexpected_seed(self):
        ss = specs()[:1]
        rr = row(ss[0]); rr["seed"] = 300
        with self.assertRaises(ValueError): m.validate_rows(ss, [rr])
    def test_no_test_metrics_allowed(self):
        ss = specs()[:1]
        rr = row(ss[0]); rr["shifted_acc"] = .5
        with self.assertRaises(ValueError): m.validate_rows(ss, [rr])
    def test_no_nan(self):
        ss = specs()[:1]
        rr = row(ss[0]); rr["train_acc"] = float("nan")
        with self.assertRaises(ValueError): m.validate_rows(ss, [rr])
    def test_no_invalid_accuracy(self):
        ss = specs()[:1]
        rr = row(ss[0]); rr["train_acc"] = 1.01
        with self.assertRaises(ValueError): m.validate_rows(ss, [rr])
    def test_no_negative_runtime(self):
        ss = specs()[:1]
        rr = row(ss[0]); rr["wall_s"] = -1
        with self.assertRaises(ValueError): m.validate_rows(ss, [rr])
    def test_budget(self):
        self.assertAlmostEqual(m.validate_budget(), 9.68)
        with self.assertRaises(ValueError): m.validate_budget(560)
    def test_hard_resource_settings(self):
        opts = m.app.options["gpu_run"]
        self.assertEqual(opts["gpu"], "T4")
        self.assertEqual(opts["max_containers"], 10)
        self.assertEqual(opts["retries"], 0)
        self.assertEqual(opts["timeout"], 600)
        self.assertEqual(opts["cpu"], (1, 1))
        self.assertEqual(opts["memory"], (4096, 4096))
        self.assertNotIn("secrets", opts)
        self.assertNotIn("volumes", opts)
    def test_bad_commit_rejected_before_git(self):
        with patch.object(m.subprocess, "check_output") as git:
            with self.assertRaises(ValueError): m.verify_checkout("HEAD")
            git.assert_not_called()
    def test_wrong_commit_rejected(self):
        with patch.object(m.subprocess, "check_output", return_value="b" * 40):
            with self.assertRaises(ValueError): m.verify_checkout("a" * 40)
    def test_dirty_checkout_rejected(self):
        with patch.object(m.subprocess, "check_output", side_effect=["a" * 40, " M code.py"]):
            with self.assertRaises(ValueError): m.verify_checkout("a" * 40)
    def test_pilot_returns_before_test_metrics(self):
        run = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "run_one")
        pilot_returns = [n.lineno for n in ast.walk(run) if isinstance(n, ast.If)
                         and isinstance(n.test, ast.Attribute) and n.test.attr == "pilot"
                         and any(isinstance(b, ast.Return) for b in n.body)]
        metric_lines = [n.lineno for n in ast.walk(run) if isinstance(n, ast.Constant)
                        and n.value == "shifted_acc"]
        self.assertTrue(pilot_returns and metric_lines)
        self.assertLess(min(pilot_returns), min(metric_lines))

    def test_plain_strips_str_subclasses_and_rejects_objects(self):
        class TorchVersion(str): pass
        out = m.plain({"torch": TorchVersion("2.15.0+cu128"), "n": [1, 2.5, None]})
        self.assertIs(type(out["torch"]), str)
        with self.assertRaises(TypeError): m.plain({"x": object()})
        with self.assertRaises(ValueError): m.plain({"x": float("nan")})

if __name__ == "__main__":
    unittest.main()
