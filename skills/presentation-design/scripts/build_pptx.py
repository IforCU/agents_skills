"""Build an editable PPTX from a manifest using an available python-pptx."""

import argparse
import json
import os
from pathlib import Path

from build_html import source_ids, words
from presentation import (
    SKILL, asset_path, graph_links, graph_node_width, graph_positions, is_linear_flow, is_title_cover,
    metric_parts, print_warnings, read_json, slide_layout, validate_deck,
)

try:
    from pptx import Presentation
    from pptx.chart.data import CategoryChartData
    from pptx.dml.color import RGBColor
    from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_TICK_MARK
    from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
    from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
    from pptx.oxml.xmlchemy import OxmlElement
    from pptx.parts.image import Image
    from pptx.util import Inches, Pt
except ImportError as error:
    raise SystemExit("An available python-pptx installation is required for native PPTX output.") from error


def unit(px):
    return Inches(px / 96)


def color(hex_value):
    return RGBColor.from_string(hex_value.lstrip("#").upper())


def paint(fill, hex_value):
    fill.solid()
    fill.fore_color.rgb = color(hex_value)


def blend(foreground, background, opacity):
    """Return the flat color of foreground drawn over background at the given opacity."""
    front, back = color(foreground), color(background)
    return "".join(f"{round(b + (f - b) * opacity):02X}" for f, b in zip(front, back))


def text_frame(frame, value, pt, tone, font, *, bold=False, center=False, pad=0, lang=None):
    frame.clear()
    frame.word_wrap = True
    frame.margin_left = frame.margin_right = unit(pad)
    frame.margin_top = frame.margin_bottom = unit(pad)
    frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    paragraph = frame.paragraphs[0]
    if center:
        paragraph.alignment = PP_ALIGN.CENTER
    add_run(paragraph, value, pt, tone, font, bold, lang)


def add_run(paragraph, value, pt, tone, font, bold=False, lang=None):
    run = paragraph.add_run()
    run.text = value
    run.font.name = font
    run.font.size = Pt(pt)
    run.font.bold = bold
    run.font.color.rgb = color(tone)
    properties = run._r.get_or_add_rPr()
    if lang:
        # PowerPoint applies the language's line breaking: ko-KR text wraps between
        # words, as CSS word-break: keep-all does, instead of between syllables.
        properties.set("lang", lang)
    east_asian = OxmlElement("a:ea")
    east_asian.set("typeface", font)
    properties.append(east_asian)


class DeckSlide:
    def __init__(self, slide, width, height, palette, font, labels, language):
        self.slide = slide
        self.width = width
        self.height = height
        self.palette = palette
        self.font = font
        self.labels = labels
        self.language = language
        paint(slide.background.fill, palette["background"])

    def text(self, value, x, y, w, h, size, role="text", bold=False, center=False):
        shape = self.slide.shapes.add_textbox(unit(x), unit(y), unit(w), unit(h))
        text_frame(shape.text_frame, value, size, self.palette[role], self.font, bold=bold, center=center,
                   lang=self.language)
        return shape

    def connector(self, x1, y1, x2, y2, *, arrow=False):
        line = self.slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, unit(x1), unit(y1), unit(x2), unit(y2))
        line.line.color.rgb = color(self.palette["accent" if arrow else "border"])
        line.line.width = Pt(1.6 if arrow else 1)
        if arrow:
            tail = OxmlElement("a:tailEnd")
            tail.set("type", "triangle")
            line._element.spPr.get_or_add_ln().append(tail)

    def items(self, items, x, y, w, h, layout):
        columns = 2 if layout == "split" else 1
        gap = 32
        rows = (len(items) + columns - 1) // columns
        cell_w = (w - (columns - 1) * gap) / columns
        row_h = min(94, h / rows)
        top = y + (h - row_h * rows) / 2
        for index, item in enumerate(items):
            left = x + index % columns * (cell_w + gap)
            item_top = top + index // columns * row_h
            if layout == "rows":
                row_width = min(cell_w, 864)
                label_w = (row_width - 24) * .4
                label_h = detail_h = row_h
                detail_x, detail_y = left + label_w + 24, item_top
                detail_w = row_width - label_w - 24
            else:
                label_w = detail_w = cell_w
                label_h = row_h * .48
                detail_x, detail_y = left, item_top + label_h
                detail_h = row_h - label_h
            self.item_label(item, left, item_top, label_w, label_h)
            if item.get("detail"):
                self.text(item["detail"], detail_x, detail_y, detail_w, detail_h, 14, "muted")

    def item_label(self, item, x, y, w, h):
        label = self.text(item["label"], x, y, w, h, 18, bold=True)
        if item.get("status"):
            add_run(label.text_frame.paragraphs[0], f' · {item["status"]}', 14, self.palette["muted"],
                    self.font, lang=self.language)

    def matrix(self, table, x, y, w, h):
        rows = [table["headers"], *table["rows"]]
        cols = len(rows[0])
        shape = self.slide.shapes.add_table(len(rows), cols, unit(x), unit(y),
                                            unit(w), unit(min(h, len(rows) * 58)))
        shape.table.first_row = shape.table.horz_banding = False
        for row_index, row in enumerate(rows):
            for col_index, value in enumerate(row):
                cell = shape.table.cell(row_index, col_index)
                for side in ("L", "R", "T", "B"):
                    line = OxmlElement(f"a:ln{side}")
                    if side == "B":
                        line.set("w", str(Pt(1)))
                        solid_fill = OxmlElement("a:solidFill")
                        rgb = OxmlElement("a:srgbClr")
                        rgb.set("val", str(color(self.palette["muted" if row_index == 0 else "border"])))
                        solid_fill.append(rgb)
                        line.append(solid_fill)
                    else:
                        line.append(OxmlElement("a:noFill"))
                    cell._tc.get_or_add_tcPr().append(line)
                cell.fill.background()
                text_frame(cell.text_frame, value, 15, self.palette["text"], self.font,
                           bold=row_index == 0 or col_index == 0, pad=7, lang=self.language)

    def metric(self, metric, x, y, w, h):
        value, unit_text = metric_parts(metric, self.language)
        measure = self.text(value, x, y + 30, w, min(160, h / 2), 77, "accent", bold=True)
        measure.text_frame.word_wrap = False
        add_run(measure.text_frame.paragraphs[0], unit_text, 34, self.palette["accent"], self.font, bold=True,
                lang=self.language)
        self.text(metric["context"], x, y + min(195, h * .60), w, 53, 16, "muted")

    def chart(self, chart, x, y, w, h):
        chart_data = CategoryChartData()
        points = chart["points"]
        chart_data.categories = [point["label"] for point in points]
        chart_data.add_series(chart["unit"], [point["value"] for point in points])
        kind = XL_CHART_TYPE.BAR_CLUSTERED if chart["type"] == "bar" else XL_CHART_TYPE.LINE_MARKERS
        native = self.slide.shapes.add_chart(kind, unit(x), unit(y), unit(w), unit(h - 52), chart_data).chart
        native.has_legend = False
        # The unit is already in the context line below, as in the HTML deck.
        native.has_title = False
        for axis in (native.category_axis, native.value_axis):
            axis.tick_labels.font.name = self.font
            axis.tick_labels.font.size = Pt(13)
            axis.tick_labels.font.color.rgb = color(self.palette["text"])
        values = [point["value"] for point in points if point["value"] is not None]
        lower, upper = min(0, *values), max(0, *values)
        if upper == lower:
            upper = lower + 1
        native.value_axis.minimum_scale = lower
        native.value_axis.maximum_scale = upper
        series = native.series[0]
        if chart["type"] == "bar":
            # Bar charts list categories from the bottom; keep the manifest's top-to-bottom order.
            native.category_axis.reverse_order = True
            native.category_axis.major_tick_mark = XL_TICK_MARK.NONE
            native.category_axis.format.line.color.rgb = color(self.palette["border"])
            # Each bar carries its value, so the value axis would only repeat it. Hide it and
            # leave room past the longest bar so its label does not run into the bar.
            native.value_axis.visible = False
            native.value_axis.has_major_gridlines = False
            room = (upper - lower) * .14
            native.value_axis.maximum_scale = upper + room if upper > 0 else upper
            native.value_axis.minimum_scale = lower - room if lower < 0 else lower
            plot = native.plots[0]
            plot.gap_width = 150
            plot.has_data_labels = True
            plot.data_labels.show_value = True
            plot.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
            # As in the HTML deck: highlighted bars use the accent, the others a lighter accent.
            muted_bar = blend(self.palette["accent"], self.palette["background"], .57)
            for index, point in enumerate(series.points):
                highlight = points[index].get("highlight")
                paint(point.format.fill, self.palette["accent"] if highlight else muted_bar)
                label_font = point.data_label.font
                label_font.name = self.font
                label_font.size = Pt(13)
                label_font.bold = True
                label_font.color.rgb = color(self.palette["accent"] if highlight else self.palette["text"])
                point.data_label.position = XL_LABEL_POSITION.OUTSIDE_END
        else:
            series.format.line.color.rgb = color(self.palette["accent"])
            series.marker.format.fill.solid()
            series.marker.format.fill.fore_color.rgb = color(self.palette["accent"])
        context = f'{chart["unit"]} · {chart["context"]}'
        missing = [point["label"] for point in points if point["value"] is None]
        if missing:
            context += f' · {self.labels["missing"]}: {", ".join(missing)}'
        self.text(context, x, y + h - 48, w, 48, 14, "muted")

    def picture(self, image, root, x, y, w, h):
        path = asset_path(root, image["path"])
        if path.suffix.lower() not in {".png", ".jpg", ".jpeg"}:
            raise ValueError("Use a high-resolution PNG or JPEG copy for this native PPTX image.")
        pw, ph = Image.from_file(str(path)).size
        ratio = min(w / pw, (h - 72) / ph)
        width, height = pw * ratio, ph * ratio
        left = x + (w - width) / 2
        shape = self.slide.shapes.add_picture(str(path), unit(left), unit(y), unit(width), unit(height))
        properties = shape._element.xpath(".//p:cNvPr")[0]
        properties.set("descr", image["alt"])
        descriptions = []
        if image["status"] != "actual":
            descriptions.append(self.labels[image["status"]])
        for index, annotation in enumerate(image.get("annotations", []), 1):
            center_x = left + width * annotation["x"] / 100
            center_y = y + height * annotation["y"] / 100
            marker = self.slide.shapes.add_shape(MSO_SHAPE.OVAL, unit(center_x - 13), unit(center_y - 13),
                                                 unit(26), unit(26))
            paint(marker.fill, self.palette["text"])
            marker.line.fill.background()
            text_frame(marker.text_frame, str(index), 12, self.palette["background"], self.font,
                       center=True, bold=True, lang=self.language)
            descriptions.append(f'{index}. {annotation["text"]}')
        if descriptions:
            self.text(" · ".join(descriptions), x, y + height + 8, w, 55, 14, "muted")

    def flow(self, flow, x, y, w, h, layout):
        nodes = flow["nodes"]
        labels = {node["id"]: node["label"] for node in nodes}
        linear = is_linear_flow(flow, layout)
        edges = [edge for edge in flow["edges"] if not linear or "label" in edge]
        stage_h = h - 90 if edges else h
        if layout in {"architecture", "relationships"}:
            coords = graph_positions(flow)
            graph_top = y + (stage_h - 252) / 2
            box_w = w * graph_node_width(flow) / 1000
            for x1, y1, x2, y2 in graph_links(flow, coords):
                self.connector(x + w * x1 / 1000, graph_top + y1, x + w * x2 / 1000, graph_top + y2, arrow=True)
            for node in nodes:
                px, py = coords[node["id"]]
                self.text(node["label"], x + w * px / 1000 - box_w / 2, graph_top + py - 24, box_w, 48,
                          15, bold=True, center=True)
        elif len(nodes) <= 4:
            gap = 52 if linear else 24
            cell_w = (w - (len(nodes) - 1) * gap) / len(nodes)
            top = y + (stage_h - 100) / 2
            if layout == "timeline":
                self.connector(x, top - 10, x + w, top - 10)
            for index, node in enumerate(nodes):
                left = x + index * (cell_w + gap)
                self.item_label(node, left, top, cell_w, 42)
                if "detail" in node:
                    self.text(node["detail"], left, top + 42, cell_w, 58, 14, "muted")
                if linear and index < len(nodes) - 1:
                    self.connector(left + cell_w + 12, top + 21, left + cell_w + gap - 12, top + 21, arrow=True)
                if layout == "timeline":
                    marker = self.slide.shapes.add_shape(MSO_SHAPE.OVAL, unit(left), unit(top - 13), unit(7), unit(7))
                    paint(marker.fill, self.palette["accent"])
                    marker.line.fill.background()
        else:
            self.items(nodes, x, y, w, stage_h, "rows")
        if edges:
            pairs = []
            for edge in edges:
                label = f'{labels[edge["from"]]} → {labels[edge["to"]]}'
                pairs.append(f'{label} ({edge["label"]})' if "label" in edge else label)
            self.text(" · ".join(pairs), x, y + h - 90, w, 80, 13, "muted")


def make_pptx(deck, root, font):
    tokens = read_json(SKILL / "assets" / "design-tokens.json")
    width, height = tokens["canvas"][deck["aspect_ratio"]]
    palette = tokens["presets"][deck["design_preset"]].copy()
    palette["accent"] = deck.get("accent", palette["accent"])
    sources = {source["id"]: source for source in deck["sources"]}
    labels = words(deck["language"])
    result = Presentation()
    result.slide_width, result.slide_height = unit(width), unit(height)
    result.core_properties.title = deck["title"]
    result.core_properties.language = deck["language"]
    margin = tokens["grid"]["margin"]
    content_width = width - margin * 2
    for index, spec in enumerate(deck["slides"], 1):
        raw_slide = result.slides.add_slide(result.slide_layouts[6])
        slide = DeckSlide(raw_slide, width, height, palette, font, labels, deck["language"])
        layout = slide_layout(spec)
        data = spec["visual"]
        kind = data["kind"]
        value = data.get(kind)
        content = spec["content"]
        cover = is_title_cover(spec, index)
        editorial = layout == "editorial"
        statement = layout == "statement" and not cover
        if cover:
            line_sizes = {"subtitle": (64, 20), "identification": (44, 14)}
            lines = [(content[key], *size) for key, size in line_sizes.items() if key in content]
            top = (height - 208 - sum(line[1] for line in lines)) / 2
            if lines:
                top -= 48
            heading = slide.text(content["headline"], margin, top, content_width * .94, 208,
                                 palette["headline"] * 1.125, bold=True)
            if lines:
                heading.text_frame.vertical_anchor = MSO_ANCHOR.BOTTOM
            top += 208
            for text, line_height, size in lines:
                shape = slide.text(text, margin, top + 12, content_width * .94, line_height, size, "muted")
                shape.text_frame.vertical_anchor = MSO_ANCHOR.TOP
                top += line_height
            raw_slide.notes_slide.notes_text_frame.text = spec["speaker_notes"]
            continue
        headline_width = content_width * .44 if editorial else content_width
        head_y = 172 if statement or editorial else 48
        font_size = palette["headline"] * .75
        if statement:
            font_size *= 1.37
        slide.text(content["headline"], margin, head_y, headline_width,
                   158 if editorial or statement else 106, font_size, bold=True)
        if content.get("lead"):
            slide.text(content["lead"], margin, head_y + (158 if editorial or statement else 106),
                       headline_width, 62, 17, "muted")
        x = width * .49 if editorial else margin
        y = 110 if editorial else 368 if statement else (216 if content.get("lead") else 165)
        w, h = width - margin - x, height - 80 - y
        if kind == "items":
            slide.items(value, x, y, w, h, layout)
        elif kind == "matrix":
            slide.matrix(value, x, y, w, h)
        elif kind == "chart":
            slide.chart(value, x, y, w, h)
        elif kind == "image":
            slide.picture(value, root, x, y, w, h)
        elif kind == "metric":
            slide.metric(value, x, y, w, h)
        elif kind == "flow":
            slide.flow(value, x, y, w, h, layout)
        cited = [sources[key] for key in source_ids(spec)]
        footer = " · ".join(f'{source["id"]} {source["title"]}' for source in cited)
        if footer:
            slide.text(footer, margin, height - 54, content_width, 32, 10, "muted")
        bibliography = "\n".join(f'{source["id"]} · {source["locator"]}' for source in cited)
        raw_slide.notes_slide.notes_text_frame.text = "\n\n".join(
            value for value in (spec["speaker_notes"], bibliography) if value
        )
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--font", default="Malgun Gothic" if os.name == "nt" else "Noto Sans KR")
    args = parser.parse_args()
    try:
        deck = read_json(args.manifest)
        root = args.manifest.resolve().parent
        validation = validate_deck(deck, root)
        if validation["status"] != "pass":
            parser.exit(1, json.dumps(validation, ensure_ascii=False, indent=2) + "\n")
        artifact = make_pptx(deck, root, args.font)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with args.out.open("xb") as output:
            artifact.save(output)
    except (ValueError, OSError, AttributeError) as error:
        parser.exit(1, f"{error}\n")
    print_warnings(validation)
    print(args.out)


if __name__ == "__main__":
    main()
