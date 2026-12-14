"""Look up presentation pattern selection rules and reference sections."""
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parent.parent


def main(ids):
    rules = json.loads((ROOT / "rules/visual-selection-rules.json").read_text(encoding="utf-8"))
    if not ids:
        for rule in rules["selection"]:
            print(f'{rule["info"]} -> {", ".join(rule["prefer"])}')
        return

    patterns = rules["patterns"]
    for pattern_id in ids:
        if pattern_id not in patterns or patterns[pattern_id].get("deprecated"):
            raise ValueError(f"unknown or legacy pattern ID: {pattern_id}")

    document = (ROOT / "references/patterns.md").read_text(encoding="utf-8")
    sections = {}
    for section in re.split(r"(?=^## )", document, flags=re.MULTILINE)[1:]:
        match = re.match(r"## [^\n]+\n\s*`([^`\n]+)`\s*(?:\n|$)", section)
        if match:
            pattern_id = match.group(1)
            if pattern_id in sections:
                raise ValueError(f"duplicate reference section for pattern ID: {pattern_id}")
            sections[pattern_id] = section.rstrip()
    for pattern_id in ids:
        if pattern_id not in sections:
            raise ValueError(f"missing reference section for pattern ID: {pattern_id}")
    for pattern_id in ids:
        print(json.dumps({pattern_id: patterns[pattern_id]}, ensure_ascii=False, indent=2))
        print(sections[pattern_id])


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    try:
        main(sys.argv[1:])
    except (ValueError, OSError, KeyError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        sys.exit(1)
