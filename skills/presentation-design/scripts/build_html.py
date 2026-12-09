"""Build a self-contained, editable HTML deck from a validated manifest."""

import argparse
import base64
import html
import json
import mimetypes
from pathlib import Path

from presentation import SKILL, asset_path, graph_positions, is_title_cover, metric_parts, read_json, validate_deck

TEMPLATES = SKILL / "assets" / "layout-templates"


def esc(value):
    return html.escape(str(value))


def words(language):
    if language.split("-")[0].lower() == "ko":
        return {
            "source": "출처", "missing": "미측정", "mockup": "화면 시안",
            "illustration": "개념 예시", "actual": "실제 화면",
            "previous": "이전 장표", "next": "다음 장표",
        }
    return {
        "source": "Sources", "missing": "Not measured", "mockup": "Mockup",
        "illustration": "Concept illustration", "actual": "Actual screenshot",
        "previous": "Previous slide", "next": "Next slide",
    }


def source_ids(slide):
    ids = [item for entry in slide["evidence"] for item in entry["source_ids"]]
    visual = slide["visual"]
    if visual["kind"] in {"metric", "chart", "image"}:
        ids.extend(visual[visual["kind"]]["source_ids"])
    return list(dict.fromkeys(ids))


def render_items(items, layout):
    rows = []
    for item in items:
        detail = f'<p data-qa-text>{esc(item["detail"])}</p>' if item.get("detail") else ""
        status = f' <span class="status" data-qa-text>{esc(item["status"])}</span>' if item.get("status") else ""
        rows.append(f'<li class="item" data-qa-box><strong data-qa-text>{esc(item["label"])}</strong>{status}{detail}</li>')
    return f'<ul class="item-list {layout}" data-qa-group>{"".join(rows)}</ul>'


def render_matrix(matrix):
    head = "".join(f'<th scope="col" data-qa-text>{esc(cell)}</th>' for cell in matrix["headers"])
    rows = []
    for first, *rest in matrix["rows"]:
        cells = "".join(f'<td data-qa-text>{esc(cell)}</td>' for cell in rest)
        rows.append(f'<tr><th scope="row" data-qa-text>{esc(first)}</th>{cells}</tr>')
    return f'<table class="matrix"><thead><tr>{head}</tr></thead><tbody>{"".join(rows)}</tbody></table>'


def render_image(image, root, labels):
    path = asset_path(root, image["path"])
    mime = mimetypes.guess_type(path.name)[0]
    data = base64.b64encode(path.read_bytes()).decode("ascii")
    pins, descriptions = [], []
    for index, annotation in enumerate(image.get("annotations", []), 1):
        position = f'--x:{annotation["x"]}%;--y:{annotation["y"]}%'
        pins.append(f'<span class="pin" style="{position}" aria-hidden="true">{index}</span>')
        descriptions.append(f'<span data-qa-text>{index}. {esc(annotation["text"])}</span>')
    return (
        '<figure class="showcase"><div class="image-frame">'
        f'<img data-qa-box alt="{esc(image["alt"])}" src="data:{mime};base64,{data}">{"".join(pins)}'
        f'</div><figcaption><strong data-qa-text>{labels[image["status"]]}</strong>'
        f'{"".join(descriptions)}</figcaption></figure>'
    )


def render_metric(metric, language):
    value, unit = metric_parts(metric, language)
    return (
        f'<div class="metric"><div class="metric-reading" data-qa-text>'
        f'<strong class="metric-value">{esc(value)}</strong><span class="metric-unit">{esc(unit)}</span></div>'
        f'<p class="context" data-qa-text>{esc(metric["context"])}</p></div>'
    )


def number(value):
    return str(value) if isinstance(value, int) else str(value).removesuffix(".0")


def bar_rows(points, lower, upper, labels):
    def pct(value):
        return 100 * (value - lower) / (upper - lower)

    rows = []
    baseline = pct(0)
    for point in points:
        value = point["value"]
        mark = " highlight" if point.get("highlight") else ""
        bar = ""
        if value is not None:
            start, end = sorted((baseline, pct(value)))
            bar = f'<i style="--start:{start:.4f}%;--span:{end-start:.4f}%"></i>'
        row_value = labels["missing"] if value is None else number(value)
        rows.append(
            f'<div class="bar-row{mark}"><span data-qa-text>{esc(point["label"])}</span>'
            f'<div class="bar-track" style="--baseline:{baseline:.4f}%" aria-hidden="true">{bar}</div>'
            f'<strong data-qa-text>{row_value}</strong></div>'
        )
    if any(point["value"] for point in points):
        midpoint = f'<span style="left:{baseline:.4f}%" data-qa-text>0</span>' if 12 < baseline < 88 else ""
        marks = f'<span data-qa-text>{number(lower)}</span>{midpoint}<span data-qa-text>{number(upper)}</span>'
        rows.append(f'<div class="scale"><span></span><div>{marks}</div></div>')
    return f'<div class="bars">{"".join(rows)}</div>'


def line_series(points, lower, upper, labels):
    points_svg, paths, captions, run = [], [], [], []
    for index, point in enumerate(points):
        x = 1000 * (index + .5) / len(points)
        value = point["value"]
        label = esc(point["label"])
        if value is None:
            if run:
                paths.append(" ".join(run))
                run = []
            captions.append(f'<div><span data-qa-text>{label}</span><strong class="missing" data-qa-text>{labels["missing"]}</strong></div>')
            continue
        y = 165 - 150 * (value - lower) / (upper - lower)
        run.append(f"{x:.3f},{y:.3f}")
        radius = 6 if point.get("highlight") else 4
        points_svg.append(f'<circle cx="{x:.3f}" cy="{y:.3f}" r="{radius}"/>')
        captions.append(f'<div><span data-qa-text>{label}</span><strong data-qa-text>{number(value)}</strong></div>')
    if run:
        paths.append(" ".join(run))
    marks = "".join(f'<polyline class="series" points="{coords}"/>' for coords in paths)
    guides = "".join(f'<line class="gridline" x1="0" x2="1000" y1="{y}" y2="{y}"/>' for y in (15, 90, 165))
    return (
        '<svg class="line-plot" viewBox="0 0 1000 180" preserveAspectRatio="none" aria-hidden="true">'
        f'{guides}{marks}{"".join(points_svg)}</svg>'
        f'<div class="line-points" style="--columns:{len(captions)}">{"".join(captions)}</div>'
    )


def render_chart(chart, labels):
    points = chart["points"]
    values = [point["value"] for point in points if point["value"] is not None]
    lower, upper = min(0, *values), max(0, *values)
    if lower == upper:
        upper = lower + 1
    if chart["type"] == "bar":
        series = bar_rows(points, lower, upper, labels)
    else:
        series = line_series(points, lower, upper, labels)
    return f'<figure class="chart">{series}<figcaption data-qa-text>{esc(chart["unit"])} · {esc(chart["context"])}</figcaption></figure>'


def render_graph(flow, slide_id):
    coords = graph_positions(flow)
    arrows = []
    marker = f"arrow-{slide_id}"
    for edge in flow["edges"]:
        start = coords[edge["from"]]
        end = coords[edge["to"]]
        if start == end:
            continue
        # Stop the arrow near the node boundary. The adjacent edge list carries
        # the complete relation, including self loops and labels.
        dx, dy = end[0] - start[0], end[1] - start[1]
        direction = (dx ** 2 + dy ** 2) ** .5
        inset = min(direction / 3, 72 if abs(dx) >= abs(dy) else 26)
        x1, y1 = start[0] + dx * inset / direction, start[1] + dy * inset / direction
        x2, y2 = end[0] - dx * inset / direction, end[1] - dy * inset / direction
        arrows.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" marker-end="url(#{marker})" stroke-width="2"/>')
    nodes = []
    for node in flow["nodes"]:
        x, y = coords[node["id"]]
        name = esc(node["label"])
        nodes.append(f'<div class="graph-node" data-qa-box style="--x:{x/10}%;--y:{100*y/252}%"><strong data-qa-text>{name}</strong></div>')
    return (
        '<div class="graph" data-qa-group><svg viewBox="0 0 1000 252" preserveAspectRatio="none" aria-hidden="true">'
        f'<defs><marker id="{marker}" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0,0 L8,4 L0,8 Z"/></marker></defs>'
        f'{"".join(arrows)}</svg>{"".join(nodes)}</div>'
    )


def render_flow(flow, layout, slide_id):
    labels = {node["id"]: node["label"] for node in flow["nodes"]}
    pairs = [(edge["from"], edge["to"]) for edge in flow["edges"]]
    node_ids = list(labels)
    linear = layout == "flow" and 2 <= len(node_ids) <= 4 and pairs == list(zip(node_ids, node_ids[1:]))
    edges = []
    for edge in flow["edges"]:
        if linear and "label" not in edge:
            continue
        note = f' · {esc(edge["label"])}' if "label" in edge else ""
        edges.append(f'<li data-qa-text>{esc(labels[edge["from"]])} → {esc(labels[edge["to"]])}{note}</li>')
    if layout in {"architecture", "relationships"}:
        nodes = render_graph(flow, slide_id)
    else:
        items = []
        for node in flow["nodes"]:
            detail = f'<p data-qa-text>{esc(node["detail"])}</p>' if "detail" in node else ""
            items.append(f'<li class="flow-node" data-qa-box><strong data-qa-text>{esc(node["label"])}</strong>{detail}</li>')
        count = len(items)
        columns = count if count <= 4 else 3
        flow_class = "flow-nodes linear" if linear else "flow-nodes"
        nodes = f'<ol class="{flow_class}" data-qa-group style="--columns:{columns}">{"".join(items)}</ol>'
    edge_list = f'<ul class="edge-list">{"".join(edges)}</ul>' if edges else ""
    return f'<div class="flow">{nodes}{edge_list}</div>'


def render_visual(slide, root, labels, language):
    visual = slide["visual"]
    kind = visual["kind"]
    value = visual.get(kind)
    layout = slide["layout_pattern"]
    return {
        "none": lambda: "",
        "items": lambda: render_items(value, layout),
        "image": lambda: render_image(value, root, labels),
        "matrix": lambda: render_matrix(value),
        "metric": lambda: render_metric(value, language),
        "chart": lambda: render_chart(value, labels),
        "flow": lambda: render_flow(value, layout, slide["id"]),
    }[kind]()


def render_slide(slide, root, labels, sources, index, language):
    lead = slide["content"].get("lead")
    context = f'<p class="lead" data-qa-text>{esc(lead)}</p>' if lead else ""
    visual = render_visual(slide, root, labels, language)
    refs = " · ".join(f'{key} {sources[key]["title"]}' for key in source_ids(slide))
    footer = f'<small class="source-refs" data-qa-text>{esc(refs)}</small>' if refs else ""
    if not is_title_cover(slide, index):
        footer += f'<span class="page-index">{index:02}</span>'
    return (
        f'<section class="slide layout-{slide["layout_pattern"]}" data-slide-id="{slide["id"]}" aria-labelledby="title-{slide["id"]}">'
        f'<header><h1 id="title-{slide["id"]}" data-qa-text>{esc(slide["content"]["headline"])}</h1>'
        f'{context}</header><div class="stage">{visual}</div>'
        f'<footer>{footer}</footer></section>'
    )


def render_deck(deck, root):
    tokens = read_json(SKILL / "assets" / "design-tokens.json")
    preset = tokens["presets"][deck["design_preset"]].copy()
    preset["accent"] = deck.get("accent", preset["accent"])
    canvas = tokens["canvas"][deck["aspect_ratio"]]
    labels = words(deck["language"])
    sources = {source["id"]: source for source in deck["sources"]}
    layout = read_json(SKILL / "rules" / "layout-rules.json")
    korean_fonts = tokens["fonts"]["korean"][:-1]
    fonts = korean_fonts + tokens["fonts"]["latin"]
    if deck["language"].split("-")[0].lower() != "ko":
        fonts = tokens["fonts"]["latin"][:-1] + tokens["fonts"]["korean"]
    settings = {
        "width": f"{canvas[0]}px", "height": f"{canvas[1]}px", "margin": f'{layout["padding"]}px',
        "fonts": ",".join([json.dumps(font) for font in fonts[:-1]] + [fonts[-1]]),
        **{key: f"{value}px" for key, value in tokens["type"].items() if key != "line_height"},
        **{key: f"{value}px" if isinstance(value, int) else value for key, value in preset.items()},
    }
    css = ":root{" + ";".join(f"--{key}:{value}" for key, value in settings.items()) + "}"
    css += f"@page{{size:{canvas[0]}px {canvas[1]}px;margin:0}}\n"
    css += (TEMPLATES / "slides.css").read_text(encoding="utf-8")
    qa = json.dumps({**layout, "canvas": canvas, "fonts": korean_fonts}, ensure_ascii=False)
    script = f"globalThis.presentationQA={qa};\n" + (TEMPLATES / "inspect.js").read_text(encoding="utf-8")
    pages = "\n".join(render_slide(slide, root, labels, sources, index, deck["language"])
                      for index, slide in enumerate(deck["slides"], 1))
    register = ""
    if sources:
        entries = "".join(
            f'<li>{key} · {esc(source["title"])} · {esc(source["locator"])}</li>'
            for key, source in sources.items()
        )
        register = f'<details class="source-register"><summary>{labels["source"]}</summary><ul>{entries}</ul></details>'
    return (
        '<!doctype html>\n'
        f'<html lang="{esc(deck["language"])}"><head><meta charset="utf-8">'
        '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; img-src data:; style-src \'unsafe-inline\'; script-src \'unsafe-inline\'; base-uri \'none\'; form-action \'none\'">'
        f'<meta name="viewport" content="width=device-width, initial-scale=1"><title>{esc(deck["title"])}</title>'
        f'<style>{css}</style></head><body><nav class="deck-nav" aria-label="{esc(deck["title"])}">'
        f'<button type="button" data-step="-1">{labels["previous"]}</button><span>{esc(deck["title"])}</span>'
        f'<button type="button" data-step="1">{labels["next"]}</button></nav>'
        f'<main class="slides">{pages}</main>{register}<script>{script}</script></body></html>\n'
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        root = args.manifest.resolve().parent
        deck = read_json(args.manifest)
        result = validate_deck(deck, root)
        if result["status"] != "pass":
            parser.exit(1, json.dumps(result, ensure_ascii=False, indent=2) + "\n")
        page = render_deck(deck, root)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with args.out.open("x", encoding="utf-8", newline="\n") as output:
            output.write(page)
    except (ValueError, OSError) as error:
        parser.exit(1, f"{error}\n")
    print(args.out)


if __name__ == "__main__":
    main()
