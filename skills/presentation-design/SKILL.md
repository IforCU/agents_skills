---
name: presentation-design
description: Design and build presentations or review rendered slides from reports, documents, data, or existing decks. Shape the narrative, choose evidence-led visuals, apply a coherent design system, and validate the actual HTML, PDF, or PPTX output. Presentation language defaults to Korean.
---

# Presentation Design

Use for presentation narrative, slide design, deck production, and rendered-slide review. For a Korean technical report or a text-only technical draft, prefer `korean-report-writing` when available. For conversion of a finished Marp manuscript, use `marp` when available. Accept an existing deck for review without requiring reconstruction of its source.

## Preview

Open the [eight rendered slide examples and their evidence checks](examples/pattern-gallery/preview.md). For the full gallery and before-and-after examples, use the [visual reference index](references/reference-index.md).

## Workflow

1. **Analyze the source.** Identify purpose, audience, claims, evidence, results, limitations, uncertainties, and the decision or action. Tag evidence provenance and preserve locators, values, units, denominators, dates and measurement conditions. Place material in the main sequence, speaker notes, appendix, or reference list according to its role. Use the findings already prepared by a reporting workflow when available.
2. **Design the narrative.** Choose a sequence that answers the audience's questions. Derive it from the claims and decisions. Report section order is only a source locator. Read [content and narrative](references/content-and-narrative.md) when restructuring the material or planning notes.
3. **Plan the slides.** Use the [presentation schema](schemas/presentation.schema.json) and [slide schema](schemas/slide.schema.json). Assign each slide one primary message, a purpose, evidence, a visual pattern and a layout. Record key caveats on the slide where audiences need them. Use [evidence guidance](references/evidence-and-data.md) for claims, charts and screenshots.
4. **Choose the visual pattern.** Use [selection rules](rules/visual-selection-rules.json) and only the relevant sections of the [pattern library](references/patterns.md). Look up example images by pattern in the [reference index](references/reference-index.md). Use varied compositions when the nature of the information changes.
5. **Apply a design system.** Honor user-supplied brand guidelines and templates. Otherwise select [one preset](assets/design-tokens.json), use neutral surfaces and typography with one project accent, and use additional colors only for meaningful distinctions. Read [design system and typography](references/design-and-typography.md) for mixed Korean–Latin text and layout. Use natural Korean by default and honor explicit language requests.
6. **Generate the requested format.** Use [rendering and commands](references/rendering.md). Default to HTML. Use the requested PDF, editable PPTX, or Markdown path when supported. Keep the manifest, sources and reproducible assets available for handoff. A design-only request can end at a verified content plan.
7. **Inspect actual output.** Check content and semantics, machine-measurable layout, then rendered pages. For PDF and PPTX, inspect images rendered from the exported artifact. Review all pages on a contact sheet and zoom into dense, changed or flagged slides at normal size. Use [visual QA](references/visual-qa.md) and the relevant [anti-patterns](references/anti-patterns.md).
8. **Refine and report.** Fix the cause, regenerate the affected output, and repeat inspection. Default to two revision passes after the first render. Stop earlier on a clean pass or a concrete blocker. Report the delivered files, checked formats, unresolved findings and any unverified scope. Rendering or image review must actually occur before claiming visual verification.

## Operating rules

- Keep source claims traceable. Label inferences, proposals, vendor statements, test conditions and conceptual assets. Never invent missing data or pass off a mockup as product evidence.
- Keep the number and its unit on one line in large metric typography. In Korean, join digit–counter expressions such as `110명`; retain natural spacing in `한 명` and `260 ms`.
- Preserve the source material. Inspect user-supplied sensitive material locally when possible. Use already available tools and report missing prerequisites or permissions for unsupported paths.
- Fit information to the presentation by changing text, evidence placement or slide boundaries. Review the impact before changing type size. Use the [content](rules/content-rules.json), [layout](rules/layout-rules.json) and [validation](rules/validation-rules.json) values as configured defaults.
- Reuse checked layouts and assets. Use deterministic validation for measurable constraints and agent reasoning for narrative, accuracy and visual review. The intermediate JSON can be passed to a different model for rendering or scoped fixes. Measure the quality, cost and token impact before establishing a split-model default.
