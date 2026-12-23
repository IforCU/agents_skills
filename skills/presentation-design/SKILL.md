---
name: presentation-design
description: "Plan, design, or review presentation slides from documents and data. Explain technical systems with diagrams and inspect rendered HTML, PDF, or PPTX decks. 보고서·기술 문서·데이터로 발표를 설계하고 제작하거나 기존 장표의 전달력과 디자인을 검수한다."
metadata:
  routing: "purpose=design,review; target=slides; output=presentation"
---

# Presentation Design

Default to Korean and HTML. Honor the requested language, format, brand and template. For a text-only Korean technical report or conversion of a finished Marp manuscript, prefer `korean-report-writing` or `marp` respectively when available.

Use Planner, Implementer and Reviewer as work stages. One agent can perform all three. Share the slide plan and findings if work is already divided. For review only, infer the intended message from the supplied slides and go to Evaluation without rebuilding a manifest. For design only, stop after choosing patterns and checking the plan against the source and audience.

## Principles · always

- Give each content slide one message. Establish the relationship before writing the headline or arranging text. Keep essential limits next to the evidence. Reserve a cover for the title, optional subtitle and essential identification.
- Use space, alignment, type and meaningful lines on a shared grid. Keep recurring roles visually stable. Avoid cards, decorative badges, filler and prose that repeats a graphic.
- Preserve originals and inspect sensitive material locally when possible. Keep source locators, units, dates and conditions. Distinguish observations, proposals, inferences and mockups. Never fabricate data, connections or product evidence.

## Reasoning · Design Planner

Identify what the audience must understand or decide. For restructuring or notes, use [narrative guidance](references/content-and-narrative.md). For measurements, diagrams or product evidence, check the applicable [evidence rules](references/evidence-and-data.md).

Before production, capture each slide's **question → answer and source → relationship → visual choice and observable check** in the working plan. Use existing manifest fields where available. No separate deliverable is required. If the relationship lacks support, narrow the claim or show the gap. Read the sequence together and merge redundant points.

## Patterns · choose by purpose

For systems, mechanisms and technical comparisons, apply [Technical Editorial Design](references/technical-editorial.md). For each distinct choice, check the candidate's use, avoidance and validation criteria before composing. Prefer a sentence or table when it answers the question more directly.

If you need candidate IDs, run `python -B scripts/patterns.py` from this skill directory for the short purpose index. Request only relevant sections with a command such as `python -B scripts/patterns.py process_flow architecture_diagram`. Without Python, find the matching [selection rule](rules/visual-selection-rules.json) and [pattern section](references/patterns.md). Resolve ambiguous choices by identifying what the alternative would obscure.

## References · Design Implementer

Use the plan to set hierarchy, alignment and color roles with [design and typography](references/design-and-typography.md). Open a matching [rendered example](references/reference-index.md) only for a specific unresolved question about composition or when requested. Take the relevant technique and check it against this slide's evidence.

When the deck has charts, settle their colors before building the full deck. Use colors the user gave or the project record already holds without asking. Otherwise show the [color mapping](references/design-and-typography.md#semantic-color) on one rendered chart and get it confirmed.

Follow the selected [build and rendering path](references/rendering.md). For bundled builds use the [deck](schemas/presentation.schema.json) and [slide](schemas/slide.schema.json) schemas. Run content validation and review warnings before export. Retain sources and editable assets.

## Evaluation · Design Reviewer

Inspect the delivered format using [visual QA](references/visual-qa.md). Check what the audience can infer from the actual slides against the plan and source. Review repetition across the deck even when automation passes. Fix, re-render and recheck affected slides and neighbors. Report delivered files, verified scope, significant findings and remaining limits. A visual pass requires actual image inspection.
