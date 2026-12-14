"""Regression checks for Korean line breaking and bar charts in the native PPTX."""

import importlib.util
import json
from pathlib import Path
import sys
import unittest

EXAMPLES = Path(__file__).resolve().parents[4] / "skills" / "presentation-design" / "examples"
sys.path.insert(0, str(EXAMPLES.parent / "scripts"))

HAS_PPTX = importlib.util.find_spec("pptx") is not None
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
C = "{http://schemas.openxmlformats.org/drawingml/2006/chart}"


def build(example):
    from build_pptx import make_pptx

    root = EXAMPLES / example
    deck = json.loads((root / "presentation.json").read_text(encoding="utf-8"))
    return deck, make_pptx(deck, root, "Malgun Gothic")


@unittest.skipUnless(HAS_PPTX, "python-pptx is not installed")
class NativePptxTest(unittest.TestCase):
    def test_cover_uses_only_visible_manifest_cover_text(self):
        deck, result = build("research-presentation")
        cover = result.slides[0]
        self.assertEqual([shape.text for shape in cover.shapes], list(deck["slides"][0]["content"].values()))

    def test_every_run_carries_the_deck_language(self):
        # PowerPoint wraps ko-KR text between words; untagged Hangul breaks between syllables.
        deck, result = build("research-presentation")
        runs = [run for slide in result.slides for run in slide.shapes._spTree.iter(f"{A}r")]
        self.assertTrue(runs)
        for run in runs:
            self.assertEqual(run.find(f"{A}rPr").get("lang"), deck["language"])

    def test_bar_chart_keeps_manifest_order_colors_and_values(self):
        deck, result = build("technical-briefing")
        charts = [shape.chart for slide in result.slides for shape in slide.shapes if shape.has_chart]
        self.assertEqual(len(charts), 1)
        chart = charts[0]
        space = chart._chartSpace
        # Top-to-bottom manifest order.
        self.assertEqual(space.find(f".//{C}catAx/{C}scaling/{C}orientation").get("val"), "maxMin")
        self.assertFalse(chart.has_title)
        self.assertTrue(chart.plots[0].has_data_labels)

        spec = next(slide["visual"]["chart"] for slide in deck["slides"] if slide["visual"]["kind"] == "chart")
        # Values sit on the bars, so the axis is hidden and the longest bar leaves room for its label.
        self.assertFalse(chart.value_axis.visible)
        longest = max(point["value"] for point in spec["points"] if point["value"] is not None)
        self.assertGreater(chart.value_axis.maximum_scale, longest * 1.1)
        self.assertEqual(chart.value_axis.minimum_scale, 0)
        accent = deck.get("accent") or json.loads(
            (EXAMPLES.parent / "assets" / "design-tokens.json").read_text(encoding="utf-8")
        )["presets"][deck["design_preset"]]["accent"]
        for point, source in zip(chart.series[0].points, spec["points"]):
            fill = str(point.format.fill.fore_color.rgb)
            label = str(point.data_label.font.color.rgb)
            if source.get("highlight"):
                self.assertEqual(fill, accent.lstrip("#").upper())
                self.assertEqual(label, accent.lstrip("#").upper())
            else:
                self.assertNotEqual(fill, accent.lstrip("#").upper())


if __name__ == "__main__":
    unittest.main()
