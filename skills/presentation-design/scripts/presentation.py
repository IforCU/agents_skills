"""Shared manifest contract and QA findings for the presentation commands."""

import json
import math
import re
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
KOREAN_COUNTERS = {
    "개", "개월", "건", "곳", "권", "년", "대", "마리", "명", "번", "분", "세",
    "시간", "원", "일", "장", "점", "초", "편", "회",
}


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def write_json(path, value):
    Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def finding(severity, code, at, message):
    return {"severity": severity, "code": code, "at": at, "message": message}


def report(stage, findings, **details):
    has_errors = any(item["severity"] == "error" for item in findings)
    return {"stage": stage, "status": "fail" if has_errors else "pass", "findings": findings, **details}


def print_warnings(result):
    for item in result["findings"]:
        if item["severity"] == "warning":
            print(f"warning [{item['code']}] {item['at']}: {item['message']}", file=sys.stderr)


def schema_errors(value, schema, at="$"):
    """Evaluate the keywords used by the two bundled JSON Schemas."""
    if "$ref" in schema:
        target = read_json(SKILL / "schemas" / schema["$ref"])
        yield from schema_errors(value, target, at)
        return

    types = {
        "object": lambda item: isinstance(item, dict),
        "array": lambda item: isinstance(item, list),
        "string": lambda item: isinstance(item, str),
        "number": lambda item: type(item) in (float, int) and math.isfinite(item),
        "boolean": lambda item: isinstance(item, bool),
        "null": lambda item: item is None,
    }
    expected = schema["type"]
    accepted = [expected] if isinstance(expected, str) else expected
    if not any(types[name](value) for name in accepted):
        yield finding("error", "schema_type", at, f"Expected {' or '.join(accepted)}.")
        return
    if "enum" in schema and value not in schema["enum"]:
        yield finding("error", "schema_value", at, f"Use one of {', '.join(schema['enum'])}.")
    if isinstance(value, str):
        if len(value) < schema.get("minLength", 0) or (
            "pattern" in schema and not re.search(schema["pattern"], value)
        ):
            yield finding("error", "schema_value", at, "String does not match the declared constraint.")
    if type(value) in (int, float) and not schema.get(
        "minimum", -math.inf
    ) <= value <= schema.get("maximum", math.inf):
        yield finding("error", "schema_value", at, "Number is outside the declared range.")
    if isinstance(value, dict):
        for key in schema.get("required", []):
            if key not in value:
                yield finding("error", "missing_field", f"{at}.{key}", "Required field is missing.")
        properties = schema.get("properties", {})
        for key, item in value.items():
            if key in properties:
                yield from schema_errors(item, properties[key], f"{at}.{key}")
            elif schema.get("additionalProperties") is False:
                yield finding("error", "unknown_field", f"{at}.{key}", "Field is not in the schema.")
    if isinstance(value, list):
        if len(value) < schema.get("minItems", 0):
            yield finding("error", "schema_value", at, f"Provide at least {schema['minItems']} items.")
        for index, item in enumerate(value):
            yield from schema_errors(item, schema["items"], f"{at}[{index}]")


def asset_path(root, name):
    path = (root / name).resolve()
    if not path.is_relative_to(root.resolve()) or Path(name).is_absolute():
        raise ValueError("Asset path must stay inside the manifest folder.")
    if path.suffix.lower() not in {".png", ".jpg", ".jpeg", ".webp", ".svg"} or not path.is_file():
        raise ValueError("Use an existing PNG, JPEG, WebP or SVG asset.")
    return path


def graph_positions(flow):
    """Lay out small graphs and fan-outs without routing through the middle node."""
    keys = [node["id"] for node in flow["nodes"]]
    if len(keys) == 3:
        center = keys[1]
        first, last = keys[0], keys[2]
        edges = {(edge["from"], edge["to"]) for edge in flow["edges"]}
        if (first, last) in edges:
            if (center, last) in edges:
                return {first: (220, 65), center: (220, 187), last: (780, 126)}
            return {first: (220, 126), center: (780, 65), last: (780, 187)}
        if (last, first) in edges:
            if (center, first) in edges:
                return {last: (780, 65), center: (780, 187), first: (220, 126)}
            return {last: (780, 126), center: (220, 65), first: (220, 187)}
    if len(keys) <= 3:
        return {key: (180 + index * 640 / (len(keys) - 1), 126) for index, key in enumerate(keys)}
    columns = math.ceil(len(keys) / 2)
    return {
        key: (170 + index % columns * 660 / (columns - 1), 58 + index // columns * 136)
        for index, key in enumerate(keys)
    }


def graph_node_width(flow):
    return 1000 / max(4, (len(flow["nodes"]) + 1) // 2 + 1)


def graph_links(flow, coords):
    """Inset arrows from the label area in the shared 1000-by-252 coordinate space."""
    half_width = graph_node_width(flow) / 2 + 5
    for edge in flow["edges"]:
        x1, y1 = coords[edge["from"]]
        x2, y2 = coords[edge["to"]]
        dx, dy = x2 - x1, y2 - y1
        if dx or dy:
            inset = min(.42, 1 / max(abs(dx) / half_width, abs(dy) / 27))
            yield x1 + dx * inset, y1 + dy * inset, x2 - dx * inset, y2 - dy * inset


def is_linear_flow(flow, layout):
    ids = [node["id"] for node in flow["nodes"]]
    pairs = [(edge["from"], edge["to"]) for edge in flow["edges"]]
    return layout == "flow" and 2 <= len(ids) <= 4 and pairs == list(zip(ids, ids[1:]))


def metric_parts(metric, language):
    """Keep the number and unit on the same line while respecting local spacing."""
    value, unit = metric["value"].strip(), metric["unit"].strip()
    korean_count = (
        language.split("-")[0].lower() == "ko" and unit in KOREAN_COUNTERS and value[-1].isdigit()
    )
    if korean_count or unit in {"%", "%p", "‰", "°"}:
        return value, unit
    return value, "\u00a0" + unit


def is_title_cover(slide, index):
    if "role" in slide:
        return slide["role"] == "cover"
    return (
        index == 1
        and slide["layout_pattern"] == "statement"
        and slide["visual"]["kind"] == "none"
        and not slide["content"].get("lead")
        and not slide["evidence"]
    )


def slide_layout(slide):
    """Render legacy grids as the same open rows used for new grouped lists."""
    layout = slide["layout_pattern"]
    return "rows" if layout == "grid" else layout


def validate_deck(deck, root):
    schema = read_json(SKILL / "schemas" / "presentation.schema.json")
    findings = list(schema_errors(deck, schema))
    if findings:
        return report("content", findings)

    repetition_threshold = read_json(SKILL / "rules" / "validation-rules.json")["repeated_composition_threshold"]
    if type(repetition_threshold) is not int or repetition_threshold < 2:
        raise ValueError("repeated_composition_threshold must be an integer of at least 2.")
    content_rules = read_json(SKILL / "rules" / "content-rules.json")
    patterns = read_json(SKILL / "rules" / "visual-selection-rules.json")["patterns"]
    source_ids = set()
    slide_ids = set()
    headlines = set()
    visible_elements = {}

    def add(code, at, message, severity="error"):
        findings.append(finding(severity, code, at, message))

    def references(ids, at, required=False):
        if required and not ids:
            add("unsupported_claim", at, "Add the supporting source or correct the evidence status.")
        unknown = set(ids) - source_ids
        if unknown:
            add("unknown_source", at, f"Unknown source IDs: {', '.join(sorted(unknown))}.")

    for source in deck["sources"]:
        if source["id"] in source_ids:
            add("duplicate_id", source["id"], "Source ID must be unique.")
        source_ids.add(source["id"])

    for index, slide in enumerate(deck["slides"], 1):
        at = slide["id"]
        if at in slide_ids:
            add("duplicate_id", at, "Slide ID must be unique.")
        slide_ids.add(at)
        pattern = patterns[slide["visual_pattern"]]
        if slide["information_type"] != pattern["information_type"]:
            add("pattern_information", at, "Review the pattern against the information type.")
        if slide["layout_pattern"] not in pattern["layout_patterns"]:
            add("pattern_layout", at, "Select the layout defined for this pattern.")
        if pattern.get("deprecated"):
            add("legacy_card_pattern", at, "Use grouped_list with rows for new slides. Legacy grids render as open rows.",
                "warning")

        content = slide["content"]
        cover = is_title_cover(slide, index)
        if slide.get("role") == "cover":
            if (
                index != 1 or slide["section"] != "main"
                or slide["visual_pattern"] != "big_statement" or slide["layout_pattern"] != "statement"
                or slide["visual"]["kind"] != "none" or slide["evidence"] or "lead" in content
            ):
                add("cover_content", at, "Use the first main slide for a title, optional subtitle and essential identification.")
        if not cover and ("subtitle" in content or "identification" in content):
            add("cover_fields", at, "Use subtitle and identification on the cover; use lead for essential slide context.")

        headline = " ".join(content["headline"].casefold().split())
        if headline in headlines:
            add("repeated_headline", at, "Check that the repeated headline serves a distinct purpose.",
                content_rules["duplicate_headline"])
        headlines.add(headline)
        if any(headline == " ".join(content.get(key, "").casefold().split()) for key in ("lead", "subtitle")):
            add("repeated_title_text", at, "Remove the line that repeats the headline.", "warning")
        if not slide["evidence"] and not cover:
            add("review_claim", at, "Check whether the message needs an evidence entry.", "warning")
        for evidence in slide["evidence"]:
            references(evidence["source_ids"], at, evidence["status"] in content_rules["traceable_statuses"])

        visual = slide["visual"]
        kind = visual["kind"]
        expected_keys = {"kind"} if kind == "none" else {"kind", kind}
        if kind not in pattern["visual_kinds"] or visual.keys() != expected_keys:
            add("visual_kind", at, "Use a supported visual and supply only that visual's payload.")
            continue

        elements = int("lead" in slide["content"])
        if kind == "metric":
            references(visual[kind]["source_ids"], at, True)
            elements += 1
        elif kind == "chart":
            chart = visual[kind]
            references(chart["source_ids"], at, True)
            if sum(point["value"] is not None for point in chart["points"]) < 2:
                add("missing_data", at, "A chart needs at least two observed values.")
            elements += len(chart["points"])
        elif kind == "items":
            elements += len(visual[kind])
            if not visual[kind] or (slide["visual_pattern"] == "split_comparison" and len(visual[kind]) != 2):
                add("item_count", at, "Provide items for the visual and exactly two for a split comparison.")
        elif kind == "matrix":
            matrix = visual[kind]
            if any(len(row) != len(matrix["headers"]) for row in matrix["rows"]):
                add("matrix_width", at, "Each row must match the table header count.")
            elements += len(matrix["rows"])
        elif kind == "flow":
            flow = visual[kind]
            node_ids = {node["id"] for node in flow["nodes"]}
            if len(node_ids) != len(flow["nodes"]) or any(
                edge["from"] not in node_ids or edge["to"] not in node_ids for edge in flow["edges"]
            ):
                add("flow_nodes", at, "Use unique node IDs and connect defined nodes.")
            if slide["layout_pattern"] != "timeline" and not flow["edges"]:
                add("flow_edges", at, "Specify the relationships between the nodes.")
            elements += len(flow["nodes"])
        elif kind == "image":
            image = visual[kind]
            references(image["source_ids"], at, image["status"] == "actual")
            if slide["visual_pattern"] == "annotated_screenshot" and not image.get("annotations"):
                add("annotation_required", at, "Add annotations identifying the relevant area.")
            try:
                asset_path(root, image["path"])
            except ValueError as error:
                add("broken_image", at, str(error))
            elements += 1 + len(image.get("annotations", []))
        visible_elements[at] = elements
        if elements > pattern["visible_elements_guide"]:
            add("density", at, "Review the visible information density at presentation size.", "warning")

    run = []
    run_key = None

    def warn_repetition():
        if len(run) >= repetition_threshold:
            first, last = run[0]["id"], run[-1]["id"]
            layout, kind = run_key[1:]
            add("repeated_composition", f"{first}..{last}",
                f"Repeated layout {layout} with visual {kind}. "
                "Check whether this supports an intentional comparison or progression; "
                "redesign if the repeated composition obscures relationships between the information.", "warning")

    for index, slide in enumerate(deck["slides"], 1):
        key = None if is_title_cover(slide, index) else (
            slide["section"], slide_layout(slide), slide["visual"]["kind"]
        )
        if key != run_key:
            warn_repetition()
            run = []
            run_key = key
        if key is not None:
            run.append(slide)
    warn_repetition()

    return report("content", findings, slides=len(deck["slides"]), visible_elements=visible_elements)
