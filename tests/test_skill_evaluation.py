import copy
import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "agent-routing" / "experimental" / "evaluate.py"
spec = importlib.util.spec_from_file_location("skill_evaluation", SCRIPT)
evaluation = importlib.util.module_from_spec(spec)
spec.loader.exec_module(evaluation)


class EvaluationTests(unittest.TestCase):
    def setUp(self):
        self.cases = {"cases": [
            {"id": "a", "request": "요청", "required": ["one", "two"], "optional": ["extra"], "checks": ["check"]},
            {"id": "b", "request": "단순", "required": [], "optional": [], "checks": []}]}
        self.runs = {"runs": [
            {"case_id": "a", "run_id": "1", "loaded": ["one", "extra", "wrong"], "checks": {"check": False}, "success": True, "rework": False, "input_tokens": 10, "output_tokens": 4, "cache_read_tokens": 3, "cache_write_tokens": 2, "seconds": 1.5, "cost": 0.2},
            {"case_id": "b", "run_id": "1", "loaded": [], "checks": {}, "success": False, "rework": True, "input_tokens": 20, "output_tokens": 6, "cache_read_tokens": 0, "cache_write_tokens": 0, "seconds": 2.5, "cost": 0.1}]}

    def test_metrics_and_failed_compliance(self):
        result = evaluation.evaluate(self.cases, self.runs, self.runs)["before"]
        self.assertEqual(result["recall"], 0.5)
        self.assertAlmostEqual(result["precision"], 2 / 3)
        self.assertEqual(result["compliance"], 0)
        self.assertEqual(result["success_rate"], 0.5)
        self.assertEqual(result["rework_rate"], 0.5)
        self.assertEqual(result["input_tokens_total"], 30)
        self.assertEqual(result["seconds_mean"], 2)
        self.assertAlmostEqual(result["cost_per_success"], 0.3)

    def test_missing_and_zero_denominators_are_null(self):
        runs = copy.deepcopy(self.runs)
        del runs["runs"][0]["cost"]
        runs["runs"][0]["checks"]["check"] = None
        for r in runs["runs"]:
            r["loaded"] = []
            r["success"] = False
        result = evaluation.evaluate(self.cases, runs, runs)["before"]
        for key in ("precision", "compliance", "cost_total", "cost_per_success"):
            self.assertIsNone(result[key])
        self.assertEqual(result["checks_observed"], 0)

    def test_incomparable_and_invalid_records_rejected(self):
        bad = copy.deepcopy(self.runs)
        bad["runs"].append(dict(bad["runs"][0], run_id="2"))
        with self.assertRaises(ValueError):
            evaluation.evaluate(self.cases, self.runs, bad)
        for field, value in (("input_tokens", -1), ("seconds", float("inf")), ("success", 1), ("loaded", ["one", "one"]), ("checks", {})):
            bad = copy.deepcopy(self.runs)
            bad["runs"][0][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                evaluation.evaluate(self.cases, bad, self.runs)

    def test_cli_utf8_and_invalid_json(self):
        with tempfile.TemporaryDirectory() as temp:
            paths = [Path(temp) / name for name in ("cases.json", "before.json", "after.json")]
            for path, obj in zip(paths, (self.cases, self.runs, self.runs)):
                path.write_text(json.dumps(obj, ensure_ascii=False), encoding="utf-8")
            proc = subprocess.run([sys.executable, str(SCRIPT), *map(str, paths)], capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(json.loads(proc.stdout)["runs_per_case"], {"a": 1, "b": 1})
            paths[1].write_text('{"runs": NaN}', encoding="utf-8")
            proc = subprocess.run([sys.executable, str(SCRIPT), *map(str, paths)], capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(proc.returncode, 2)

    def test_fixed_cases_validate(self):
        cases = evaluation.validate_cases(evaluation.read(ROOT / "agent-routing" / "experimental" / "cases.json"))
        self.assertGreaterEqual(len(cases), 6)


class StatisticsTests(unittest.TestCase):
    def setUp(self):
        self.cases = {"cases": [{"id": "a", "request": "x", "required": ["one"], "optional": [], "checks": ["c"]}]}
        run = {"case_id": "a", "run_id": "1", "loaded": ["one"], "checks": {"c": True}, "success": True, "rework": False,
               "input_tokens": 1, "output_tokens": 1, "cache_read_tokens": 0, "cache_write_tokens": 0, "seconds": 1, "cost": 0.5}
        self.runs = {"runs": [run]}

    def test_mcnemar_exact(self):
        m = evaluation.mcnemar_exact
        for (b, c), p in (((15, 8), 0.210), ((8, 15), 0.210), ((9, 2), 0.065), ((7, 1), 0.070)):
            self.assertAlmostEqual(m(b, c), p, places=3)
        self.assertEqual(m(0, 6), 0.03125)
        self.assertEqual(m(0, 5), 0.0625)
        self.assertEqual(m(0, 0), 1.0)
        for bad in ((-1, 2), (1.0, 2), (True, 1), ("1", 1)):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                m(*bad)

    def test_wilson(self):
        self.assertIsNone(evaluation.wilson(0, 0))
        low, high = evaluation.wilson(0, 10)
        self.assertEqual(low, 0.0)
        self.assertAlmostEqual(high, 0.2775, places=4)
        low, high = evaluation.wilson(10, 10)
        self.assertAlmostEqual(low, 0.7225, places=4)
        self.assertEqual(high, 1.0)
        low, high = evaluation.wilson(5, 10)
        self.assertAlmostEqual(low, 0.2366, places=4)
        self.assertAlmostEqual(high, 0.7634, places=4)
        for bad in ((11, 10), (-1, 10), (1, 10, 0.0), (1.5, 10)):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                evaluation.wilson(*bad)

    def test_paired_bootstrap(self):
        before, after = [1.0, 2.0, 3.0, 4.0], [0.5, 2.5, 1.0, 3.0]
        r = evaluation.paired_bootstrap(before, after, iters=2000, seed=3)
        self.assertEqual(r, evaluation.paired_bootstrap(before, after, iters=2000, seed=3))
        self.assertEqual((r["n"], r["iters"], r["seed"], r["alpha"]), (4, 2000, 3, 0.05))
        self.assertLessEqual(r["low"], r["mean_diff"])
        self.assertLessEqual(r["mean_diff"], r["high"])
        const = evaluation.paired_bootstrap([1, 2, 3], [3, 4, 5], iters=100)
        self.assertEqual((const["low"], const["high"], const["mean_diff"]), (2, 2, 2))
        for bad in (([1, 2], [1]), ([], []), ([1], [float("inf")]), ([1], [float("nan")])):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                evaluation.paired_bootstrap(*bad)

    def test_power_and_sample_size(self):
        power, n_for = evaluation.mcnemar_power, evaluation.paired_n_for_mcnemar
        self.assertEqual(power(5, 1.0, 0.0), 0.0)
        self.assertEqual(power(6, 1.0, 0.0), 1.0)
        self.assertEqual(n_for(1.0, 0.0), 6)
        n = n_for(0.3, 0.05)
        self.assertGreaterEqual(power(n, 0.3, 0.05), 0.8)
        for m in range(1, n):
            self.assertLess(power(m, 0.3, 0.05), 0.8)
        self.assertLessEqual(n_for(0.4, 0.05), n)
        self.assertIsNone(n_for(0.2, 0.2))
        self.assertIsNone(n_for(0.3, 0.05, max_n=5))
        for bad in ((10, 0.0, 0.0), (10, 0.8, 0.5), (10, -0.1, 0.2)):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                power(*bad)

    def test_power_matches_monte_carlo(self):
        import random
        rng = random.Random(12345)
        n, p_b, p_c, trials, hits = 30, 0.3, 0.05, 20000, 0
        for _ in range(trials):
            b = c = 0
            for _ in range(n):
                u = rng.random()
                b += u < p_b
                c += p_b <= u < p_b + p_c
            hits += evaluation.mcnemar_exact(b, c) <= 0.05
        self.assertAlmostEqual(hits / trials, evaluation.mcnemar_power(n, p_b, p_c), delta=0.02)

    def test_evaluate_adds_intervals_and_paired(self):
        result = evaluation.evaluate(self.cases, self.runs, self.runs)
        self.assertEqual(result["before"]["checks_passed"], 1)
        self.assertEqual(set(result["intervals"]), {"before", "after"})
        self.assertEqual(set(result["intervals"]["before"]), {"recall", "precision", "compliance"})
        self.assertEqual(len(result["intervals"]["before"]["recall"]), 2)
        cost = result["paired"]["cost"]
        self.assertEqual((cost["mean_diff"], cost["low"], cost["high"]), (0, 0, 0))
        self.assertEqual(set(result["paired"]), set(evaluation.METRICS))
        runs = copy.deepcopy(self.runs)
        runs["runs"][0]["cost"] = None
        self.assertIsNone(evaluation.evaluate(self.cases, runs, runs)["paired"]["cost"])
        json.dumps(result, allow_nan=False)


if __name__ == "__main__":
    unittest.main()
