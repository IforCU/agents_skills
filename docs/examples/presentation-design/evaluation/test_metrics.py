"""Regression checks for number and unit typography."""

from html.parser import HTMLParser
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "skills" / "presentation-design" / "scripts"))

from build_html import render_metric
from presentation import metric_parts


class MetricTypographyTest(unittest.TestCase):
    def test_korean_counter_and_number_are_one_visible_phrase(self):
        class TextCollector(HTMLParser):
            def __init__(self):
                super().__init__()
                self.texts = []

            def handle_data(self, data):
                self.texts.append(data)

        parser = TextCollector()
        parser.feed(render_metric({"value": "110", "unit": "명", "context": "공학 전공 학생"}, "ko-KR"))
        self.assertEqual("".join(parser.texts), "110명공학 전공 학생")

    def test_spaced_units_stay_nonbreaking(self):
        self.assertEqual(metric_parts({"value": "260", "unit": "ms"}, "ko-KR"), ("260", "\u00a0ms"))
        self.assertEqual(metric_parts({"value": "한", "unit": "명"}, "ko-KR"), ("한", "\u00a0명"))
        self.assertEqual(metric_parts({"value": "110", "unit": "people"}, "en"), ("110", "\u00a0people"))
        self.assertEqual(metric_parts({"value": "24", "unit": "권"}, "ko-KR"), ("24", "권"))


if __name__ == "__main__":
    unittest.main()
