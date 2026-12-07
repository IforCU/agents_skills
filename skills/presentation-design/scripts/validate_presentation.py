"""Validate a deck manifest or the DOM geometry collected from rendered HTML."""

import argparse
import json
from pathlib import Path

from presentation import finding, read_json, report, validate_deck, write_json


def validate_geometry(geometry, manifest=None):
    findings = []
    slides = geometry.get("slides", [])
    if not slides:
        findings.append(finding("error", "missing_geometry", "$", "No measured slides were found."))
    expected = [slide["id"] for slide in manifest["slides"]] if manifest else None
    actual = [slide["id"] for slide in slides]
    if expected is not None and actual != expected:
        findings.append(finding("error", "slide_sequence", "$", "Rendered slide IDs differ from the manifest."))
    for slide in slides:
        for issue in slide["findings"]:
            findings.append(finding(issue["severity"], issue["code"], slide["id"], issue["message"]))
    return report(
        "layout", findings, slides=len(slides),
        visible_characters=sum(slide["visible_characters"] for slide in slides),
        font_families=geometry.get("font_families", {}),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=["content", "layout"])
    parser.add_argument("input", type=Path)
    parser.add_argument("--manifest", type=Path, help="Compare the HTML slide order with this manifest.")
    parser.add_argument("--report", type=Path, help="Also save the JSON report to this path.")
    args = parser.parse_args()
    try:
        value = read_json(args.input)
        if args.stage == "content":
            result = validate_deck(value, args.input.resolve().parent)
        else:
            result = validate_geometry(value, read_json(args.manifest) if args.manifest else None)
    except (ValueError, KeyError, TypeError, OSError, AttributeError, OverflowError) as error:
        result = report(args.stage, [finding("error", "invalid_input", str(args.input), str(error))])
    if args.report:
        write_json(args.report, result)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 1 if result["status"] == "fail" else 0


if __name__ == "__main__":
    raise SystemExit(main())
