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


if __name__ == "__main__":
    unittest.main()
