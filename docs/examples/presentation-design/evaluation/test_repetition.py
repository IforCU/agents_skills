"""Regression checks for non-blocking repeated composition findings."""
from copy import deepcopy
import importlib.util
import json
import os
import subprocess
import tempfile
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

EXAMPLES = Path(__file__).resolve().parents[4] / "skills" / "presentation-design" / "examples"
sys.path.insert(0, str(EXAMPLES.parent / "scripts"))
import presentation

ROOT = EXAMPLES / "pattern-gallery"


class RepetitionTest(unittest.TestCase):
    def setUp(self):
        self.deck = presentation.read_json(ROOT / "presentation.json")
        self.samples = {slide["visual_pattern"]: slide for slide in self.deck["slides"]}

    def slides(self, patterns):
        result = []
        for index, pattern in enumerate(patterns, 1):
            slide = deepcopy(self.samples[pattern])
            slide["id"] = f"T-{index:02}"
            slide["content"]["headline"] = f"Distinct headline {index}"
            result.append(slide)
        self.deck["slides"] = result
        return result

    def findings(self):
        report = presentation.validate_deck(self.deck, ROOT)
        return report, [f for f in report["findings"] if f["code"] == "repeated_composition"]

    def test_long_run_is_one_warning_and_nonblocking(self):
        self.slides(["grouped_list"] * 5)
        report, findings = self.findings()
        self.assertEqual(report["status"], "pass")
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0]["severity"], "warning")
        self.assertEqual(findings[0]["at"], "T-01..T-05")
        for text in ("rows", "items"):
            self.assertIn(text, findings[0]["message"])

    def test_section_and_composition_break_runs(self):
        slides = self.slides(["grouped_list"] * 2 + ["split_comparison"] + ["grouped_list"] * 4)
        slides[-1]["section"] = "appendix"
        _, findings = self.findings()
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0]["at"], "T-04..T-06")

    def test_cover_excluded_and_two_slides_below_threshold(self):
        slides = self.slides(["big_statement"] * 3)
        slides[0]["content"].pop("lead", None)
        slides[0]["evidence"] = []
        _, findings = self.findings()
        self.assertEqual(findings, [])

    def test_different_patterns_and_legacy_grid_share_rendered_layout(self):
        slides = self.slides(["grouped_list"] * 3)
        slides[1].update(visual_pattern="bento_grid", layout_pattern="grid")
        report, findings = self.findings()
        self.assertEqual(report["status"], "pass")
        self.assertEqual(len(findings), 1)
        self.assertIn("legacy_card_pattern", {f["code"] for f in report["findings"]})

    def test_threshold_is_loaded_from_rules(self):
        self.slides(["grouped_list"] * 3)
        original = presentation.read_json
        def read(path):
            data = original(path)
            if Path(path).name == "validation-rules.json":
                data["repeated_composition_threshold"] = 4
            return data
        with patch.object(presentation, "read_json", side_effect=read):
            self.assertEqual(self.findings()[1], [])

    def test_threshold_minimum_and_invalid_values(self):
        self.slides(["grouped_list"] * 2)
        original = presentation.read_json
        def configured(value):
            def read(path):
                data = original(path)
                if Path(path).name == "validation-rules.json":
                    data["repeated_composition_threshold"] = value
                return data
            return read
        with patch.object(presentation, "read_json", side_effect=configured(2)):
            self.assertEqual(len(self.findings()[1]), 1)
        for value in (0, 1, -1, True, 2.0, "2", None):
            with self.subTest(value=value), patch.object(presentation, "read_json", side_effect=configured(value)):
                with self.assertRaisesRegex(ValueError, "repeated_composition_threshold"):
                    self.findings()

    def check_builder(self, script, extension):
        self.slides(["grouped_list"] * 3)
        with tempfile.TemporaryDirectory() as temp:
            temp = Path(temp)
            manifest = temp / "presentation.json"
            output = temp / ("output" + extension)
            manifest.write_text(json.dumps(self.deck, ensure_ascii=False), encoding="utf-8")
            command = [sys.executable, "-B", str(EXAMPLES.parent / "scripts" / script),
                       str(manifest), "--out", str(output)]
            env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
            result = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", env=env)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout.strip(), str(output))
            self.assertIn("warning [repeated_composition]", result.stderr)
            self.assertNotIn("repeated_composition", result.stdout)
            self.assertTrue(output.is_file())

            self.deck["slides"][0]["layout_pattern"] = "invalid"
            manifest.write_text(json.dumps(self.deck, ensure_ascii=False), encoding="utf-8")
            failed = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", env=env)
            self.assertEqual(failed.returncode, 1)
            self.assertEqual(failed.stdout, "")
            self.assertEqual(json.loads(failed.stderr)["status"], "fail")

    def test_html_cli_reports_warnings(self):
        self.check_builder("build_html.py", ".html")

    @unittest.skipUnless(importlib.util.find_spec("pptx"), "python-pptx is not installed")
    def test_pptx_cli_reports_warnings(self):
        self.check_builder("build_pptx.py", ".pptx")

    def test_content_cli_cp949_strict_with_repetition(self):
        self.slides(["grouped_list"] * 3)
        with tempfile.TemporaryDirectory() as temp:
            manifest = Path(temp) / "presentation.json"
            manifest.write_text(json.dumps(self.deck, ensure_ascii=False), encoding="utf-8")
            command = [sys.executable, "-B", str(EXAMPLES.parent / "scripts" / "validate_presentation.py"),
                       "content", str(manifest)]
            env = {**os.environ, "PYTHONIOENCODING": "cp949:strict"}
            result = subprocess.run(command, capture_output=True, env=env)
            self.assertEqual(result.returncode, 0, result.stderr.decode("cp949", errors="replace"))
            report = json.loads(result.stdout.decode("cp949"))
            self.assertEqual(report["status"], "pass")
            warning = next(item for item in report["findings"] if item["code"] == "repeated_composition")
            self.assertEqual(warning["at"], "T-01..T-03")

    def test_two_separate_runs_each_warn(self):
        self.slides(["grouped_list"] * 3 + ["split_comparison"] + ["grouped_list"] * 3)
        _, findings = self.findings()
        self.assertEqual([f["at"] for f in findings], ["T-01..T-03", "T-05..T-07"])


if __name__ == "__main__":
    unittest.main()
