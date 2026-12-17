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
        self.assertEqual(opts["max_containers"], 5)
        self.assertEqual(m.MAX_GPUS, 5)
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

def scored_row(spec):
    r = row(spec)
    r.update({k: .6 for k in m.ACCURACY_KEYS})
    r["n_conf_train"] = 0 if spec["agree"] == 1. else 200
    if r["n_conf_train"] == 0:
        r["conf_train_acc"] = r["conf_train_acc_shape_swap"] = None
    return r


def all_baselines():
    return [{"agree": p, "seed": s, **{k: .5 for k in m.BASE_KEYS}}
            for p in (.90, .95, .99, 1.) for s in range(300, 310)]


class ScoredTests(unittest.TestCase):
    def test_full_grid(self):
        ss = specs(False)
        m.validate_scored_rows(ss, [scored_row(s) for s in reversed(ss)])
    def test_missing_control(self):
        ss = specs(False)
        with self.assertRaises(ValueError):
            m.validate_scored_rows(ss, [scored_row(s) for s in ss[:-1]])
    def test_duplicate_control(self):
        ss = specs(False)
        with self.assertRaises(ValueError):
            m.validate_scored_rows(ss, [scored_row(s) for s in ss] + [scored_row(ss[-1])])
    def test_pilot_rejected(self):
        ss = specs()[:1]
        with self.assertRaises(ValueError): m.validate_scored_rows(ss, [scored_row(ss[0])])
    def test_scored_nan(self):
        ss = specs(False)[:1]; r = scored_row(ss[0]); r["shifted_acc"] = float("nan")
        with self.assertRaises(ValueError): m.validate_scored_rows(ss, [r])
    def test_null_conflict_only_without_conflicts(self):
        ss = specs(False)[:1]; r = scored_row(ss[0]); r["conf_train_acc"] = None
        with self.assertRaises(ValueError): m.validate_scored_rows(ss, [r])
    def test_baselines(self): m.validate_baselines(all_baselines())
    def test_baseline_missing(self):
        with self.assertRaises(ValueError): m.validate_baselines(all_baselines()[:-1])
    def test_baseline_duplicate(self):
        rows = all_baselines()
        with self.assertRaises(ValueError): m.validate_baselines(rows + [rows[0]])
    def test_baseline_nan(self):
        rows = all_baselines(); rows[0][m.BASE_KEYS[0]] = float("nan")
        with self.assertRaises(ValueError): m.validate_baselines(rows)
    def test_measured_budget(self):
        self.assertAlmostEqual(m.scored_budget(), 7.0232)
        self.assertAlmostEqual(m.scored_budget([30.] * 560), 5.36)
        with self.assertRaises(ValueError): m.scored_budget([120.])
        with self.assertRaises(ValueError): m.scored_budget([float("nan")])
    def test_hashes(self):
        m.validate_hashes({"a": "abc"}, {"a": "abc"})
        with self.assertRaises(ValueError): m.validate_hashes({"a": "abc"}, {"a": "def"})
        with self.assertRaises(ValueError): m.validate_hashes({}, {"a": "abc"})
    def test_source_pins(self):
        import hashlib
        self.assertEqual(hashlib.sha256((HERE / "a4_colored_mnist.py").read_bytes()).hexdigest(), m.SCIENCE_SHA256)
        self.assertEqual(hashlib.sha256((HERE / m.PREREG_NAME).read_bytes()).hexdigest(), m.PREREG_SHA256)
    def test_all_functions_bounded(self):
        for name, opts in m.app.options.items():
            self.assertLessEqual(opts["timeout"], 7200)
            self.assertEqual(opts["retries"], 0)
            self.assertNotIn("secrets", opts)
            self.assertNotIn("volumes", opts)
        self.assertEqual(m.app.options["baseline_run"]["max_containers"], 4)
    def test_score_uses_author_summary(self):
        source = ast.parse((HERE / "a4_modal.py").read_text())
        f = next(n for n in source.body if isinstance(n, ast.FunctionDef) and n.name == "score_remote")
        calls = [n.func.attr for n in ast.walk(f) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)]
        self.assertIn("summarise", calls)
    def test_allowed_run_files(self):
        self.assertEqual(len(m.ALLOWED_RUN_PATHS), 3)
        self.assertNotIn("shortcut_reliance/a4_colored_mnist.py", m.ALLOWED_RUN_PATHS)
    def test_orchestration_baselines_before_gpu_and_score(self):
        ss = specs(False)
        events = []
        class Remote:
            def __init__(self, name): self.name = name
            def remote(self, *args):
                events.append(self.name)
                if self.name == "manifest":
                    return {"specs": ss, "script_sha256": m.SCIENCE_SHA256}
                return {"summary": {"decision": "TEST_ONLY"}}
            def map(self, values, **kwargs):
                events.append(self.name)
                if self.name == "baseline": return iter(all_baselines())
                return iter({"row": scored_row(s), "function_wall_s": 30.,
                             "script_sha256": m.SCIENCE_SHA256, "gpu": "Tesla T4"} for s in values)
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            with patch.object(m, "HERE", Path(td)), patch.object(m, "verify_checkout", return_value={}), \
                 patch.object(m, "manifest", Remote("manifest")), patch.object(m, "baseline_run", Remote("baseline")), \
                 patch.object(m, "gpu_run", Remote("gpu")), patch.object(m, "score_remote", Remote("score")), \
                 patch.object(m, "image", types.SimpleNamespace(object_id="mock-image")), patch("builtins.print"):
                m.execute_scored("a" * 40, "scored")
                import json
                result = json.loads((Path(td) / "results/A4_colored_mnist_scored.json").read_text())
                self.assertEqual(len(result["runs"]), 560)
                self.assertEqual(len(result["baseline_runs"]), 40)
                self.assertEqual(events[:2], ["manifest", "baseline"])
                self.assertEqual(events[-1], "score")
                self.assertEqual(events.count("gpu"), 560 // m.MAX_GPUS)
                with self.assertRaises(ValueError): m.execute_scored("a" * 40, "scored")


if __name__ == "__main__":
    unittest.main()
