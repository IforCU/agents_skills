"""Run a paired generation pilot using two synthetic sources and isolated Codex sessions."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import shutil
import subprocess
import sys

SKILL = Path(__file__).resolve().parents[4] / "skills" / "presentation-design"
SCRIPTS = SKILL / "scripts"
sys.path.insert(0, str(SCRIPTS))

from build_html import render_deck
from presentation import read_json, validate_deck, write_json

CASES = {"technical": "technical-briefing", "business": "business-presentation"}
BASE = "각 가상 원자료로 한국어 발표를 4장 작성하라. 실제 성과로 표현하지 마라."
STRUCTURE = (
    "한 장에 메시지 하나를 두고 결론형 제목과 근거를 연결하라. 숫자 하나는 metric, "
    "같은 조건의 크기 비교는 bar, 두 방식 비교는 split, 짧은 독립 근거는 items를 검토하라. "
    "긴 글, 반복 카드, 임의 통계, 중요 조건이나 한계의 생략을 피하라. 근거에 SRC-01을 연결하라."
)
METHODS = {
    "A": "원자료를 제공된 순서대로 직접 슬라이드로 옮기고 단순 목록 items만 사용하라.",
    "B": "현대적이고 간결하게 구성하고 중요한 내용을 강조하라.",
    "C": STRUCTURE,
    "D": STRUCTURE + " 첨부 사례의 정보 위계, 여백, 결과와 근거의 관계를 참고하라.",
}
CONTRACT = """
도구를 호출하지 말고 JSON 객체만 반환하라. technical과 business 각각 정확히 4장이다.
각 장표는 headline과 kind를 갖고 lead와 source_ids는 선택이다.
kind는 statement, items, split, metric, bar 중 하나다.
items와 split에는 items 배열을 두고 각 항목에는 label과 선택 detail을 둔다.
metric에는 metric 객체(value 문자열, unit, context)를 둔다.
bar에는 chart 객체(unit, context, points 배열)를 둔다. 점 필드는 label, value 수치, 선택 highlight 불리언이다.
"""
PATTERNS = {
    "statement": ("big_statement", "conclusion", "statement", "none"),
    "items": ("assertion_evidence", "claim", "evidence", "items"),
    "split": ("split_comparison", "comparison", "split", "items"),
    "metric": ("big_number", "quantitative", "metric", "metric"),
    "bar": ("data_storytelling", "quantitative", "chart", "chart"),
}


def model_call(codex, model, output, label, prompt, images):
    command = [
        codex, "exec", "--model", model, "--ignore-user-config", "--ephemeral",
        "--skip-git-repo-check", "--sandbox", "read-only", "--cd", str(output),
        "--color", "never", "--json",
    ]
    for image in images:
        command.extend(["--image", str(image.resolve())])
    result = subprocess.run([*command, "-"], input=prompt, text=True, encoding="utf-8",
                            errors="replace", capture_output=True, timeout=150)
    if result.returncode:
        raise RuntimeError(f"{label} model run failed:\n{result.stderr[-1500:]}\n{result.stdout[-1500:]}")
    events = [json.loads(line) for line in result.stdout.splitlines() if line.startswith("{")]
    reply = next(event["item"]["text"] for event in reversed(events)
                 if event["type"] == "item.completed" and event["item"]["type"] == "agent_message")
    fence = chr(96) * 3
    reply = reply.strip().removeprefix(fence + "json").removeprefix(fence).removesuffix(fence).strip()
    usage = next(event["usage"] for event in events if event["type"] == "turn.completed")
    payload = json.loads(reply)
    write_json(output / f"{label}-response.json", payload)
    write_json(output / f"{label}-usage.json", usage)
    return payload, usage


def materialize(seed, candidates, for_display=False):
    if len(candidates) != 4:
        raise ValueError("The model must return four slides per case.")
    slides = []
    for index, item in enumerate(candidates, 1):
        kind = item["kind"]
        pattern, info, layout, visual_kind = PATTERNS[kind]
        ids = item.get("source_ids", [])
        render_ids = ["SRC-01"] if for_display and kind in {"metric", "bar"} else ids
        visual = {"kind": visual_kind}
        if kind in {"items", "split"}:
            visual["items"] = item["items"]
        elif kind == "metric":
            visual["metric"] = {**item["metric"], "source_ids": render_ids}
        elif kind == "bar":
            visual["chart"] = {**item["chart"], "source_ids": render_ids, "type": "bar"}
        content = {"headline": item["headline"]}
        if item.get("lead"):
            content["lead"] = item["lead"]
        slides.append({
            "id": f"S-{index:02}", "purpose": item["headline"], "primary_message": item["headline"],
            "information_type": info, "visual_pattern": pattern, "layout_pattern": layout, "section": "main",
            "content": content, "visual": visual, "evidence": [{"statement": item["headline"],
                "status": "conceptual_example", "source_ids": ids}],
            "speaker_notes": "", "validation": ["source_alignment", "typography", "visual_review"],
        })
    return {**seed, "slides": slides}


def render_pair(output, group, payload, images=False):
    metrics = {}
    for case, example in CASES.items():
        seed = read_json(SKILL / "examples" / example / "presentation.json")
        deck = materialize(seed, payload[case])
        location = output / group / case
        location.mkdir(parents=True)
        write_json(location / "manifest.json", deck)
        write_json(location / "content.json", validate_deck(deck, location))
        display = materialize(seed, payload[case], for_display=True)
        if validate_deck(display, location)["status"] != "pass":
            raise ValueError(f"{group}/{case} has invalid content beyond omitted visual citations.")
        html_path = location / "deck.html"
        html_path.write_text(render_deck(display, location), encoding="utf-8")
        command = [sys.executable, "-B", str(SCRIPTS / "render_presentation.py"),
                   str(html_path), "--out-dir", str(location / "render")]
        if not images:
            command.append("--geometry-only")
        subprocess.run(command, capture_output=True, timeout=150)
        layout = read_json(location / "render" / "layout-report.json")
        metrics[case] = {
            "slides": layout["slides"], "visible_characters": layout["visible_characters"],
            "uncited_slides": sum(not item.get("source_ids") for item in payload[case]),
            "used_patterns": [slide["visual_pattern"] for slide in deck["slides"]],
            "layout_findings": layout["findings"],
        }
    return metrics


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", required=True)
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--reference", type=Path, action="append", required=True)
    args = parser.parse_args()
    codex = shutil.which("codex")
    if not codex:
        parser.error("An authenticated Codex CLI is required for this optional comparison.")
    output = args.out_dir.resolve()
    output.mkdir(parents=True)
    sources = "\n\n".join(case + "\n" + (SKILL / "examples" / example / "source.md").read_text(encoding="utf-8")
                          for case, example in CASES.items())

    def generate(group):
        method = METHODS.get(group, METHODS["D"])
        images = args.reference if group in {"D", "E-initial"} else []
        return model_call(codex, args.model, output, group, "\n\n".join((BASE, method, CONTRACT, sources)), images)

    groups = ["A", "B", "C", "D", "E-initial"]
    with ThreadPoolExecutor(max_workers=3) as pool:
        generated = dict(zip(groups, pool.map(generate, groups)))
    measured = {}
    for group, (payload, usage) in generated.items():
        measured[group] = {"usage": usage, **render_pair(output, group, payload, images=group == "E-initial")}
    initial, _ = generated["E-initial"]
    images = [file for case in CASES for file in sorted((output / "E-initial" / case / "render" / "html-pages").glob("*.png"))]
    review = (
        "기술 예시 4장, 서점 예시 4장 순서의 실제 장표 이미지와 검수를 확인하고 같은 JSON 형식으로 수정하라. "
        "핵심 주장, 정보 밀도, 출처, 비교 조건, 한글 표현을 원자료에 맞춰 점검하라.\n" +
        json.dumps({"initial": initial, "measured": measured["E-initial"]}, ensure_ascii=False)
    )
    revised, usage = model_call(codex, args.model, output, "E",
                               "\n\n".join((BASE, CONTRACT, sources, review)), images)
    measured["E"] = {"usage": usage, **render_pair(output, "E", revised, images=True)}
    write_json(output / "report.json", {"model": args.model, "groups": measured})
    print(output / "report.json")


if __name__ == "__main__":
    main()
