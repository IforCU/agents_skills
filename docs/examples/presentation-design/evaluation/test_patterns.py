"""Behavior checks for the pattern lookup CLI; run with python -B."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[4] / "skills" / "presentation-design"
SCRIPT = ROOT / "scripts/patterns.py"
RULES = json.loads((ROOT / "rules/visual-selection-rules.json").read_text(encoding="utf-8"))


class PatternLookupTests(unittest.TestCase):
    def run_cli(self, *args, script=SCRIPT):
        return subprocess.run([sys.executable, "-B", str(script), *args], cwd=tempfile.gettempdir(),
                              capture_output=True, encoding="utf-8")

    def test_index(self):
        result = self.run_cli()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines(), [
            f'{rule["info"]} -> {", ".join(rule["prefer"])}' for rule in RULES["selection"]
        ])

    def test_all_active_ids_and_isolation(self):
        active = [key for key, value in RULES["patterns"].items() if not value.get("deprecated")]
        for pattern_id in active:
            with self.subTest(pattern_id=pattern_id):
                result = self.run_cli(pattern_id)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn(json.dumps({pattern_id: RULES["patterns"][pattern_id]}, ensure_ascii=False, indent=2), result.stdout)
                self.assertIn(f'`{pattern_id}`', result.stdout)
                self.assertEqual(sum(line.startswith('## ') for line in result.stdout.splitlines()), 1)
                for other in active:
                    if other != pattern_id:
                        self.assertNotIn(f'\n`{other}`\n', result.stdout)
        result = self.run_cli("architecture_diagram", "timeline")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("### Data pipelines", result.stdout)
        self.assertEqual(sum(line.startswith('## ') for line in result.stdout.splitlines()), 2)
        self.assertNotIn("gallery", result.stdout.lower())

    def test_invalid_and_legacy(self):
        for pattern_id in ("does_not_exist", "bento_grid", ""):
            result = self.run_cli(pattern_id)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("unknown or legacy", result.stderr)
            self.assertEqual(result.stdout, "")

    def test_missing_section_fails_without_partial_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for directory in ("scripts", "rules", "references"):
                (root / directory).mkdir()
            shutil.copy(SCRIPT, root / "scripts/patterns.py")
            shutil.copy(ROOT / "rules/visual-selection-rules.json", root / "rules/visual-selection-rules.json")
            (root / "references/patterns.md").write_text("## Big Statement\n\n`big_statement`\n", encoding="utf-8")
            result = self.run_cli("big_statement", "timeline", script=root / "scripts/patterns.py")
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("missing reference section for pattern ID: timeline", result.stderr)
            self.assertEqual(result.stdout, "")


if __name__ == "__main__":
    unittest.main()
