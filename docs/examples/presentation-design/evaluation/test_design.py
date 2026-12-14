"""Check cover restrictions and backward-compatible rendering of grouped items."""

from copy import deepcopy
from pathlib import Path
import sys
import unittest

EXAMPLES = Path(__file__).resolve().parents[4] / "skills" / "presentation-design" / "examples"
sys.path.insert(0, str(EXAMPLES.parent / "scripts"))

from build_html import render_deck
from presentation import read_json, validate_deck


class EditorialDesignTest(unittest.TestCase):
    def test_cover_keeps_only_title_subtitle_and_identification(self):
        root = EXAMPLES / "research-presentation"
        deck = read_json(root / "presentation.json")
        cover = deck["slides"][0]
        cover["content"]["identification"] = "기술 발표 연구팀"
        self.assertEqual(validate_deck(deck, root)["status"], "pass")
        markup = render_deck(deck, root).split('<section class="slide layout-cover"', 1)[1].split("</section>", 1)[0]
        for text in cover["content"].values():
            self.assertIn(text, markup)
        self.assertNotIn("<footer", markup)
        self.assertNotIn('class="stage"', markup)

        cover["content"]["lead"] = "실험 범위"
        cover["evidence"] = deepcopy(deck["slides"][1]["evidence"])
        findings = validate_deck(deck, root)["findings"]
        self.assertIn("cover_content", {item["code"] for item in findings})

    def test_legacy_grid_has_the_same_output_as_grouped_list(self):
        root = EXAMPLES / "pattern-gallery"
        deck = read_json(root / "presentation.json")
        deck["slides"] = [next(slide for slide in deck["slides"] if slide["visual_pattern"] == "grouped_list")]
        expected = render_deck(deck, root)
        self.assertIn('class="item-list rows"', expected)

        deck["slides"][0].update(visual_pattern="bento_grid", layout_pattern="grid")
        result = validate_deck(deck, root)
        self.assertEqual(result["status"], "pass")
        self.assertIn("legacy_card_pattern", {item["code"] for item in result["findings"]})
        self.assertEqual(render_deck(deck, root), expected)


if __name__ == "__main__":
    unittest.main()
