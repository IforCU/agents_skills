# Visual quality assurance

Review the actual artifact for each requested format using the [rendering paths](rendering.md#format-paths). For an existing deck, use slide numbers and available sources. Mark missing evidence or measurements unverified.

## Read the sequence

1. Look at all pages together at thumbnail size. Identify the dominant shape, reading direction and emphasis on each page. Compare neighbors and scan for recurring arrangements across the deck, including alternating templates and differently named patterns that look alike.
2. Read only the headlines. What does each slide add? Merge repeated claims when the second page contributes no new evidence, qualification or decision.
3. For each suspect run, record the slide range, what repeats, why it helps or hurts and the action. Preserve a stable frame for comparable measures, a progressive reveal or an explicit template. Verify what changes between frames. Keep recurring colors, scales, terms and alignment consistent.
4. When the question changes but the template hides that change, recompose around the new relationship. For instance, replace the middle of three lists with a branching diagram when it actually describes exceptions. Changing colors or rotating through layouts cannot fix a missing relationship.

The manifest check flags `repeated_composition` once per run of three or more slides by default ([threshold](../rules/validation-rules.json), integer ≥ 2). It compares normalized layout and visual kind within a section, excluding covers. This warning can occur for distinct images in the same frame. Review the actual sequence even without a warning. An intentional series can pass with a recorded reason.

## Inspect individual slides

Inspect dense, changed and flagged pages at normal size, including the actual PDF or PPTX export. Compare the first impression with the planned answer and observable check.

| Check | Pass condition |
| --- | --- |
| Message | A reader can identify one claim and its evidence. The cover has only identifying text. Leads, captions and closing lines each add useful information. |
| Relationships | With the explanation hidden, the graphic and its labels communicate the relevant structure, direction, boundaries, conditions and exceptions. Spatial grouping agrees with the source. |
| Accuracy | Trace values, scales, units, missing observations, status, screenshot anchors and diagram links back to the source. Scope limits are visible. No visual implies an unverified fact. |
| Consistency | Each accent, line style and symbol has a stable meaning that survives loss of color. Only informative marks remain. Check for decorative cards, badges, icons and borders. |
| Finish | At viewing distance the hierarchy is clear. Inspect Korean wrapping, number–unit pairs, fallback fonts, contrast, clipping, overlap, callout placement and grid alignment at normal size. |

## Fix and report

Use [anti-patterns](anti-patterns.md) for specific failures. Record slide ID, observation, severity and correction. Prioritize unsupported claims, distortion, false evidence and unreadable content. Remove duplication and adjust composition before shrinking type. Re-export and recheck the affected slides and their neighbors. Use the [revision limit](../rules/validation-rules.json), stopping earlier on a clean pass or concrete blocker.

Record `pass`, `fail`, `not_applicable` or `unverified` separately for content, measured layout and rendered visual review per format. Geometry checks cover declared elements and groups. Inspect intentional overlaps, raster contrast and unmeasured content visually. Report unresolved issues and verification limits. A successful build or layout check alone cannot establish visual quality.
