---
name: presentation-design
description: Design and build presentations or review rendered slides from reports, documents, data, or existing decks. Turn technical systems, analytical findings, and product features into evidence-led visuals and validate the actual HTML, PDF, or PPTX output. Presentation language defaults to Korean.
---

# Presentation Design

Use for presentation narrative, slide design, deck production, and rendered-slide review. For a Korean technical report or a text-only technical draft, prefer `korean-report-writing` when available. For conversion of a finished Marp manuscript, use `marp` when available. Accept an existing deck for review without requiring reconstruction of its source.

## Modern editorial design

Design each slide as one editorial composition. Place text, images, charts and labels directly on the canvas. Use typography, alignment, contrast and intentional whitespace to establish hierarchy. Exclude cards, dashboard tiles, decorative badges, accent rules above items, shadows and boxed summaries. Use diagram connectors, chart marks and table rules when they encode information.

## Report-to-slide defaults

- Select the findings, evidence, limits and decisions the audience needs. Preserve factual scope and values when condensing the report. Place traceable detail in speaker notes or an appendix.
- If the deck opens with a cover, show the title, an optional topic subtitle and only essential date, presenter or organization details. Start the narrative on the next slide. Keep sources, status, legends and scope explanations with their evidence.
- State each slide's purpose and primary message in one sentence before composing it. Lead with the conclusion or decision. Split independent points into separate slides, and keep the evidence that supports the same point together.
- Write concise Korean by default. Add a short lead only when readers need context before the evidence. Remove repeated meaning across headlines, text, charts, captions and closing summaries. Keep blank space wherever it improves focus.

## Preview

Open the [eight rendered slide examples and their evidence checks](examples/pattern-gallery/preview.md). For the full gallery and before-and-after examples, use the [visual reference index](references/reference-index.md).

See the [three-slide technical storytelling example](examples/technical-visual-storytelling/slides.html) and its [source and selection checks](examples/technical-visual-storytelling/source.md) for a data pipeline, an annotated comparison, and a zoom callout.

## Workflow

1. **Analyze the source.** Identify purpose, audience, claims, evidence, results, limitations, uncertainties, and the decision or action. Tag evidence provenance and preserve locators, values, units, denominators, dates and measurement conditions. Place material in the main sequence, speaker notes, appendix, or reference list according to its role. Use the findings already prepared by a reporting workflow when available.
2. **Design the narrative.** Select the material using the report-to-slide defaults above, then sequence it around the audience's questions and decisions. Read [content and narrative](references/content-and-narrative.md) when restructuring the material or planning notes.
3. **Plan the slides.** Use the [presentation schema](schemas/presentation.schema.json) and [slide schema](schemas/slide.schema.json). Give each slide one primary message and record its purpose and evidence. Write the headline as a conclusion, decision or observation. Classify the information as explanation, relationship, flow, comparison, quantitative data or product UI. Keep material caveats visible where readers need them. Read [evidence guidance](references/evidence-and-data.md) for the relevant sources and visual types.
4. **Choose the visual pattern and layout.** Match the information type to the [selection rules](rules/visual-selection-rules.json) and read the relevant sections of the [pattern library](references/patterns.md). Use concise text or a table when that communicates the evidence more clearly. Give the main visual the most space and place supporting information near what it explains. Look up example images by pattern in the [reference index](references/reference-index.md).
5. **Define the design system before building.** Honor user-supplied brand guidelines and templates. Choose a neutral canvas, text and supporting tones, and one accent suited to the content and audience. Keep those roles consistent across the deck. Use additional chart colors only for distinctions the audience needs to read. Read [design system and typography](references/design-and-typography.md) for [presets](assets/design-tokens.json), hierarchy, and Korean line breaks.
6. **Generate the requested format.** Use [rendering and commands](references/rendering.md). Default to HTML. Use the requested PDF, editable PPTX, or Markdown path when supported. Keep the manifest, sources and reproducible assets available for handoff. A design-only request can end at a verified content plan.
7. **Inspect actual output.** Check content and semantics, machine-measurable layout, then rendered pages. Read the headlines in sequence and review the slides for repeated meaning and unexplained terms. For PDF and PPTX, inspect images rendered from the exported artifact. Review all pages on a contact sheet and zoom into dense, changed or flagged slides at normal size. Use [visual QA](references/visual-qa.md) and the relevant [anti-patterns](references/anti-patterns.md).
8. **Refine and report.** Fix failures in the message, evidence or reading order by restructuring the information or layout. Remove redundant text and decoration. Regenerate the affected output and repeat inspection. Default to two revision passes after the first render. Stop earlier on a clean pass or a concrete blocker. Report the delivered files, checked formats, unresolved findings and any unverified scope. Rendering or image review must actually occur before claiming visual verification.

## Operating rules

- Keep source claims traceable. Label inferences, proposals, vendor statements, test conditions and conceptual assets. Never invent missing data or pass off a mockup as product evidence.
- Keep the number and its unit on one line in large metric typography. In Korean, join digit–counter expressions such as `110명`; retain natural spacing in `한 명` and `260 ms`.
- Preserve the source material. Inspect user-supplied sensitive material locally when possible. Use already available tools and report missing prerequisites or permissions for unsupported paths.
- Fit information to the presentation by changing text, evidence placement or slide boundaries. Review the impact before changing type size. Use the [content](rules/content-rules.json), [layout](rules/layout-rules.json) and [validation](rules/validation-rules.json) values as configured defaults.
- Reuse checked layouts and assets. Use deterministic validation for measurable constraints and agent reasoning for narrative, accuracy and visual review. The intermediate JSON can be passed to a different model for rendering or scoped fixes. Measure the quality, cost and token impact before establishing a split-model default.
