"""Build the technical visual storytelling example and its derived SVGs."""

import argparse
from base64 import b64encode
import json
from pathlib import Path
import sys


EXAMPLE = Path(__file__).resolve().parent
EXAMPLES = EXAMPLE.parent
FONT = "Pretendard, Noto Sans KR, Malgun Gothic, sans-serif"

sys.path.insert(0, str(EXAMPLES.parent / "scripts"))

from build_html import render_deck
from presentation import validate_deck


def comparison_svg(before, after):
    step = 200
    upper = ((max(before, after) + step - 1) // step) * step
    start, end = 218, 824

    def position(value):
        return start + (end - start) * value / upper

    ticks = []
    for value in range(0, upper + 1, step):
        x = position(value)
        color = "#43575b" if value == 0 else "#dce4e0"
        ticks.append(f'    <path d="M{x:.2f} 49V260" stroke="{color}"/>')
        ticks.append(f'    <text x="{x:.2f}" y="293" text-anchor="middle">{value}</text>')
    bars = "\n".join(
        f'    <text x="24" y="{y + 33}" font-size="22">{label}</text>\n'
        f'    <rect x="{start}" y="{y}" width="{position(value) - start:.2f}" height="48" fill="{fill}"/>\n'
        f'    <text x="{position(value) - 15:.2f}" y="{y + 32}" text-anchor="end" '
        f'font-size="22" font-weight="700" fill="{ink}">{value}</text>'
        for label, value, y, fill, ink in (
            ("화면 검수 전", before, 77, "#cbd8d3", "#17262a"),
            ("수정 후", after, 174, "#146555", "#fff"),
        )
    )
    axis = "\n".join(ticks)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1040 320" width="1040" height="320" role="img" aria-labelledby="title">
  <title id="title">화면 검수 전후 문자 수</title>
  <g font-family="{FONT}" font-size="18" fill="#43575b">
    <text x="{start}" y="33">화면 문자 수 (자)</text>
{axis}
{bars}
    <path d="M{position(after):.2f} 198H850" stroke="#146555" stroke-width="2"/>
    <text x="866" y="206" fill="#146555" font-size="23" font-weight="700">{before - after}자 감소</text>
  </g>
</svg>
'''


def zoom_svg(capture):
    encoded = b64encode(capture).decode("ascii")
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1040 322" width="1040" height="322" role="img" aria-labelledby="title">
  <title id="title">실제 HTML 뷰어의 다음 장표 버튼 확대</title>
  <defs>
    <image id="capture" width="1280" height="520" href="data:image/png;base64,{encoded}"/>
  </defs>
  <svg x="20" y="30" width="640" height="260" viewBox="0 0 1280 520">
    <use href="#capture"/>
    <rect x="1170" y="6" width="98" height="44" fill="none" stroke="#146555" stroke-width="4"/>
  </svg>
  <rect x="20" y="30" width="640" height="260" fill="none" stroke="#cbd8d3"/>
  <path d="M654 44H715V151H766" fill="none" stroke="#146555" stroke-width="2"/>
  <svg x="766" y="96" width="245" height="110" viewBox="1170 6 98 44">
    <use href="#capture"/>
  </svg>
  <rect x="766" y="96" width="245" height="110" fill="none" stroke="#146555" stroke-width="2"/>
</svg>
'''


def tour_svg(capture):
    encoded = b64encode(capture).decode("ascii")
    left, top, scale = 14, 28, 620 / 1280
    outlines, badges = [], []

    def badge(number, x, y):
        badges.append(
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="13" fill="#146555" stroke="#fff" stroke-width="1.5"/>'
            f'<text x="{x:.1f}" y="{y + 6:.1f}" text-anchor="middle" font-size="17" font-weight="700" fill="#fff">{number}</text>'
        )

    # Regions use the pixel coordinates of the 1280x520 capture.
    for number, (x, y, width, height), corner in (
        (1, (3, 3, 1274, 51), 0), (2, (40, 282, 684, 172), 0), (3, (40, 460, 616, 44), 1),
    ):
        x, y, width, height = left + x * scale, top + y * scale, width * scale, height * scale
        outlines.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{width:.1f}" height="{height:.1f}"/>')
        badge(number, x + width * corner, y + height / 2 * corner)
    badge(4, 932, 22)
    legend = []
    for number, (label, detail) in enumerate((
        ("이동 막대", "장표 이동, 발표 제목"),
        ("장표 제목", "발표의 결론"),
        ("부제", "시범 대상과 제안"),
        ("다음 장표 버튼", "→ 키로도 이동"),
    ), 1):
        y = 166 + 42 * (number - 1)
        badge(number, 725, y - 6)
        legend.append(
            f'    <text x="750" y="{y}" font-size="19" font-weight="700" fill="#17262a">{label}'
            f'<tspan dx="12" font-size="17" font-weight="400" fill="#43575b">{detail}</tspan></text>'
        )
    rows = "\n".join(legend)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1040 320" width="1152" height="354" role="img" aria-labelledby="title">
  <title id="title">HTML 뷰어 화면의 세 영역과 다음 장표 버튼</title>
  <defs>
    <image id="capture" width="1280" height="520" href="data:image/png;base64,{encoded}"/>
  </defs>
  <svg x="{left}" y="{top}" width="620" height="{520 * scale:.1f}" viewBox="0 0 1280 520">
    <use href="#capture"/>
  </svg>
  <rect x="{left}" y="{top}" width="620" height="{520 * scale:.1f}" fill="none" stroke="#cbd8d3"/>
  <svg x="712" y="22" width="220" height="98.8" viewBox="1170 6 98 44">
    <use href="#capture"/>
  </svg>
  <g fill="none" stroke="#146555" stroke-width="2">
    {"".join(outlines)}
    <rect x="712" y="22" width="220" height="98.8"/>
    <path d="M{left + 1257 * scale:.1f} {top + 28 * scale:.1f}H712"/>
  </g>
  <g font-family="{FONT}">
    {"".join(badges)}
{rows}
  </g>
</svg>
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    record = EXAMPLES.parents[2] / "docs" / "examples" / "presentation-design" / "evaluation" / "pilot-results.json"
    groups = json.loads(record.read_text(encoding="utf-8"))["groups"]
    before, after = (
        sum(groups[stage][deck]["visible_characters"] for deck in ("technical", "business"))
        for stage in ("E-initial", "E")
    )
    capture = (EXAMPLES / "pattern-gallery" / "html-viewer-capture.png").read_bytes()
    (EXAMPLE / "review-comparison.svg").write_text(comparison_svg(before, after), encoding="utf-8", newline="\n")
    (EXAMPLE / "viewer-zoom.svg").write_text(zoom_svg(capture), encoding="utf-8", newline="\n")
    (EXAMPLE / "viewer-tour.svg").write_text(tour_svg(capture), encoding="utf-8", newline="\n")

    deck = json.loads((EXAMPLE / "presentation.json").read_text(encoding="utf-8"))
    report = validate_deck(deck, EXAMPLE)
    if report["status"] != "pass":
        parser.exit(1, json.dumps(report, ensure_ascii=False, indent=2) + "\n")

    page = render_deck(deck, EXAMPLE)
    # The sourced diagrams already carry context and sources on their slides.
    # Keep the actual UI caption and its numbered annotation visible.
    page = page.replace('<figcaption><strong data-qa-text>개념 예시</strong></figcaption>', '')
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("x", encoding="utf-8", newline="\n") as output:
        output.write(page)


if __name__ == "__main__":
    main()
