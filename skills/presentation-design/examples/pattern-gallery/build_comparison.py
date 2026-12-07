"""Generate intentionally defective slides used by the paired visual examples."""

import argparse
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "scripts"))

from build_html import render_deck
from presentation import read_json

EXAMPLE_IDS = ("P-01", "P-02", "P-05", "P-14")
BEFORE_CSS = """
[data-slide-id="P-01"] header { margin-block-start: 0; }
[data-slide-id="P-01"] .lead { max-width: 500px; font-size: 21px; }
[data-slide-id="P-02"] .metric-unit, [data-slide-id="P-02"] .metric .context { display: none; }
[data-slide-id="P-05"] .grid .item { grid-column: auto; border: 4px solid #4133ba;
  border-radius: 27px; box-shadow: 6px 8px 0 #cabbe6; background: #f5ac41; }
[data-slide-id="P-05"] .grid .item:first-child:nth-last-child(3) { grid-row: auto; }
[data-slide-id="P-05"] .grid .item:nth-child(2) { background: #fb91cb; border-color: #bb265d; }
[data-slide-id="P-05"] .grid .item:nth-child(3) { background: #a5f7f3; border-color: #2675b2; }
[data-slide-id="P-14"] .image-frame { max-width: 45%; }
[data-slide-id="P-14"] .pin { left: 48%; top: 41%; }
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    deck = read_json(HERE / "presentation.json")
    deck["title"] = "시각 패턴 교정 전 예시"
    deck["slides"] = [slide for slide in deck["slides"] if slide["id"] in EXAMPLE_IDS]
    first, number, *_ = deck["slides"]
    first["content"] = {
        "headline": "발주 관리 개요",
        "lead": "판매 기록을 기준으로 품목별 발주량을 확인합니다. 정해둔 기간에 판매 기록을 조회해 발주량을 확인하는 업무를 진행합니다. 남은 재고를 확인하는 절차를 두고 확인된 기록을 기반으로 필요한 수량을 확정합니다. 발주 담당자는 정해둔 판매 기록을 다시 확인하고 다음 주 발주 업무에 반영합니다.",
    }
    number["content"] = {"headline": "주요 판매 수치"}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("x", encoding="utf-8") as output:
        output.write(render_deck(deck, HERE).replace("</style>", BEFORE_CSS + "</style>", 1))


if __name__ == "__main__":
    main()
