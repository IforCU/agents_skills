# Visual quality assurance

## Three levels

| Level | Observable checks | Judgment |
| --- | --- | --- |
| Content | Manifest structure, source ID resolution, evidence fields, duplicate headlines, data and matrix consistency | Match claims and values to the source. Review terminology, omissions, repeated reasoning, notes and essential caveats. |
| Layout | Canvas and aspect ratio, boundary and text overflow, sibling overlap within declared geometry groups, broken assets, font and contrast heuristics | Review spacing, clipping, intended overlaps, read order, chart labels, actual fallback and template consistency. |
| Rendered visual and semantic | Inspect actual HTML screenshots and images from each delivered export | Review message, hierarchy, reading distance, density, consistency, evidence assets, values, arrows, and the relationship the pattern implies. |

At contact-sheet scale read slide order and narrative emphasis. At normal viewing size inspect dense tables, captions, mixed Korean text, small labels, screenshots and all changed or flagged slides. Inspect unresolved contrast against raster or gradient backgrounds visually. Geometric overlap may be intentional for callouts or diagram connectors. Measure overlap within relevant peer groups and record the intentional overlap's function in the design. The starter checks its declared groups. A check that cannot measure a property remains unverified for that property.

## Review the rendered slide

- Does the cover contain only the title, an optional topic subtitle and essential identification? Check for stray footers, legends, status or explanations.
- Does each slide communicate one primary message? Can the reader identify the main claim or visual first and connect each supporting element to it?
- Do the text and visuals sit directly on the canvas? Check for cards, dashboard tiles, filled panels, shadows, decorative badges and item accent rules. Check that each line or shape serves the information.
- Does a content slide's lead add context the audience needs before reading the body? Are the nearby notes readable and the decision-critical limitations prominent?
- Read the headlines in order, then compare each headline with its subtitle, body, captions and chart labels. Remove redundant text, repeated values, boxed recaps and anything added to fill space.
- Can a first-time reader understand the wording and visual labels? Verify that essential unfamiliar terms are briefly explained at first use.
- Does the visual fit the information type and make the message easier to understand? Would a short statement or table communicate it more clearly?
- Can the reader trace order, relationships, comparison criteria and exception paths from labels and visual cues without narration?
- Do plotted values, scales, units, comparisons, diagram paths and screenshot callouts agree with the sources? Are assumptions and material limits visible?
- Does every color follow the planned palette and serve a purpose? Do recurring colors convey the same roles, and do labels or symbols carry those meanings where needed?
- Do whitespace, alignment and typography give the most important information clear priority? Check natural Korean phrasing, line breaks, letter spacing and line height in the rendered format.
- Are essential labels and assets legible and free of clipping, unintended overlap and misalignment?

## Revise and record

Record the slide ID, observed issue, evidence, severity and change. Use the [anti-patterns](anti-patterns.md) to diagnose causes. Prioritize unsupported claims, data distortion, false evidence, clipping and unreadable content. Fix composition issues by removing unnecessary elements and restructuring content or layout first. Resolve information load and alignment before reducing type size. Recheck the modified slides and adjacent narrative after each export. Use the [configured iteration budget](../rules/validation-rules.json).

Record pass, fail, not applicable or unverified per stage and format. A failed or unresolved blocker prevents claiming the relevant output passed. A blocked render may still permit content and structural validation. Report the concrete difference to the user. Keep exact scores optional. A source-only review cannot establish visual quality.
