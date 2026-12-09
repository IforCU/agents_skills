---
name: presentation-design
description: Design and build presentations or review rendered slides from reports, documents, data, or existing decks. Turn technical systems, analytical findings, and product features into evidence-led visuals and validate the actual HTML, PDF, or PPTX output. Presentation language defaults to Korean.
---

# Presentation Design

Use for presentation narrative, slide design, deck production, and rendered-slide review. For a Korean technical report or a text-only technical draft, prefer `korean-report-writing` when available. For conversion of a finished Marp manuscript, use `marp` when available. Accept an existing deck for review without requiring reconstruction of its source.

## Modern Technical Visual Storytelling

Use modern minimalism and editorial information design to give complex evidence a clear reading order. Use product storytelling to show what a feature does, analytical visualization to explain what the data reveal, and technical diagrams to show how systems work. Give color, shape and position a consistent meaning so the audience can follow the comparison, relationship or flow.

## Report-to-slide defaults

- Select the findings, evidence, limits and decisions a first-time audience needs. Cut background, work history and repeated emphasis from the report. Keep traceable detail in notes, an appendix or the source record when it helps verification.
- If the deck opens with a cover, put the title and any required identification on it. Start the story on the next slide with the main outcome or decision.
- Give each content slide a conclusion-led headline and one message. Write necessary text as short bullets, one point per item. Use a small gray subtitle only when missing context would make the headline unclear. Place brief source or method notes near the evidence in similarly subdued, readable type.
- Review the headline, subtitle, labels and neighboring slides for repeated meaning. Keep each point where the audience can grasp it most readily. Prefer familiar words and briefly explain any necessary technical term at first use.

## Preview

Open the [eight rendered slide examples and their evidence checks](examples/pattern-gallery/preview.md). For the full gallery and before-and-after examples, use the [visual reference index](references/reference-index.md).

See the [three-slide technical storytelling example](examples/technical-visual-storytelling/slides.html) and its [source and selection checks](examples/technical-visual-storytelling/source.md) for a data pipeline, an annotated comparison, and a zoom callout.

## Workflow

1. **Analyze the source.** Identify purpose, audience, claims, evidence, results, limitations, uncertainties, and the decision or action. Tag evidence provenance and preserve locators, values, units, denominators, dates and measurement conditions. Place material in the main sequence, speaker notes, appendix, or reference list according to its role. Use the findings already prepared by a reporting workflow when available.
2. **Design the narrative.** Select the material using the report-to-slide defaults above, then sequence it around the audience's questions and decisions. Read [content and narrative](references/content-and-narrative.md) when restructuring the material or planning notes.
3. **Plan the slides.** Use the [presentation schema](schemas/presentation.schema.json) and [slide schema](schemas/slide.schema.json). Give each slide one primary message and record its purpose and evidence. Write the headline as a conclusion, decision or observation. Classify the information as explanation, relationship, flow, comparison, quantitative data or product UI. Keep material caveats visible where readers need them. Read [evidence guidance](references/evidence-and-data.md) for the relevant sources and visual types.
4. **Choose the visual pattern and layout.** Match the information type to the [selection rules](rules/visual-selection-rules.json) and read the relevant sections of the [pattern library](references/patterns.md). Use concise text or a table when that communicates the evidence more clearly. Give the main visual the most space and place supporting information near what it explains. Look up example images by pattern in the [reference index](references/reference-index.md).
5. **Apply a design system.** Honor user-supplied brand guidelines and templates. Otherwise start with a light [preset](assets/design-tokens.json) and maintain the same typography and semantic color roles across the deck. Use a dark treatment selectively when it improves contrast and readability for technical architecture or data flows. Read [design system and typography](references/design-and-typography.md) for hierarchy, layout and mixed Korean–Latin text. Use natural Korean by default and honor explicit language requests.
6. **Generate the requested format.** Use [rendering and commands](references/rendering.md). Default to HTML. Use the requested PDF, editable PPTX, or Markdown path when supported. Keep the manifest, sources and reproducible assets available for handoff. A design-only request can end at a verified content plan.
7. **Inspect actual output.** Check content and semantics, machine-measurable layout, then rendered pages. Read the headlines in sequence and review the slides for repeated meaning and unexplained terms. For PDF and PPTX, inspect images rendered from the exported artifact. Review all pages on a contact sheet and zoom into dense, changed or flagged slides at normal size. Use [visual QA](references/visual-qa.md) and the relevant [anti-patterns](references/anti-patterns.md).
8. **Refine and report.** Fix failures in the message, evidence or reading order by restructuring the information or layout. Remove redundant text and decoration. Regenerate the affected output and repeat inspection. Default to two revision passes after the first render. Stop earlier on a clean pass or a concrete blocker. Report the delivered files, checked formats, unresolved findings and any unverified scope. Rendering or image review must actually occur before claiming visual verification.

## Operating rules

- Keep source claims traceable. Label inferences, proposals, vendor statements, test conditions and conceptual assets. Never invent missing data or pass off a mockup as product evidence.
- Keep the number and its unit on one line in large metric typography. In Korean, join digit–counter expressions such as `110명`; retain natural spacing in `한 명` and `260 ms`.
- Preserve the source material. Inspect user-supplied sensitive material locally when possible. Use already available tools and report missing prerequisites or permissions for unsupported paths.
- Fit information to the presentation by changing text, evidence placement or slide boundaries. Review the impact before changing type size. Use the [content](rules/content-rules.json), [layout](rules/layout-rules.json) and [validation](rules/validation-rules.json) values as configured defaults.
- Reuse checked layouts and assets. Use deterministic validation for measurable constraints and agent reasoning for narrative, accuracy and visual review. The intermediate JSON can be passed to a different model for rendering or scoped fixes. Measure the quality, cost and token impact before establishing a split-model default.
