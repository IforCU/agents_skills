# Design system and Korean typography

Honor user-provided grids, branding, masters, aspect ratio and available fonts. Choose one [design preset](../assets/design-tokens.json) for the deck. Default to a light preset such as `minimal_corporate`. Use a dark treatment selectively when it improves contrast and legibility for technical architecture or data flows. Keep type roles, spacing and color meanings consistent and check their contrast on each surface.

| Preset | Composition |
| --- | --- |
| Minimal Corporate | Aligned grid, direct headings, neutral surfaces, restrained dividers |
| Editorial Technical | Asymmetric columns, larger margins, emphasis through space and type |
| Product Keynote | Spacious focal composition, few labels, strong foreground contrast |
| Research Presentation | Related findings and evidence placed together with descriptive captions |
| Data-Driven Executive | Clear metric or comparison first, compact charts and decisions |

The starter uses a 12-column grid, a spacing scale, five palettes, and 16:9, 16:10 and 4:3 canvases. Use the token file for background, roles, colors, regular typography, line height and margins. Use restrained rules and chart accents. Preserve type and spacing relationships when applying a different palette. Choose layouts based on the content, even when a theme favors a certain composition.

## Hierarchy and composition

- Keep a first-page cover simple. Use the deck title with generous space and include only required identification such as the date or team. Begin the findings, evidence and method notes on the content slides. For a title-only cover in the bundled starter, use the `big_statement` pattern with the `statement` layout and `visual.kind` set to `none`. Set the first slide's `content.headline` to the title, leave `evidence` empty, and omit `content.lead`.
- Set a reading order from the conclusion headline to the primary visual and its evidence. Add a subtitle just below the headline only when it contributes context the reader needs before reaching the body. Use `content.lead` for that optional line in the starter. Set it in smaller, legible gray and omit it when the headline stands on its own.
- Place short source or method notes near the related text, chart or image in smaller, legible gray. Keep evidence, units and caveats that affect how the audience interprets the result in the main graphic or body. Check gray text against the actual background.
- Give the primary visual enough space for labels and meaningful differences. Align related elements on a common grid and use whitespace to separate groups. Use symmetry for comparisons on shared criteria and asymmetry when the evidence needs more room than the accompanying text.
- Use neutral surfaces and one project accent as a starting point. Reserve boundaries for groups with meaningful separation and markers for meaningful distinctions. Use cards for independent items when the grouping helps readers scan.

## Semantic color

- Give each recurring role a stable color across charts, diagrams and slides. Use the `positive`, `caution` and `negative` tokens as a starting point for normal, warning and error. Assign the project accent to the primary path or key series when it carries that meaning. Give distinct exception paths and data types consistent labels and markers.
- Pair status and data roles with text, line styles, shapes or patterns. Use neutrals or low-saturation tones for context. Check that the same role stays recognizable with adequate contrast on both light and dark surfaces.

## Korean text

- Use short, natural headlines and familiar Korean. Write concise bullets for visible lists. Keep the recognized spelling of necessary product and API names and explain an unfamiliar term briefly at first use. Use full sentences when the reasoning or qualification needs them.
- Check Hangul/Latin letter weight, letter spacing and line height together. The HTML starter prioritizes Pretendard and Noto Sans KR, followed by locally available system fonts. Check actual glyph rendering and substitution. The PPTX starter sets Latin and East Asian font references and supports an explicit installed font. Treat browser and Office results independently.
- Break lines at meaningful phrases. Keep text around punctuation, numerals, units, signs, versions and product names together when useful. Keep a number and its unit on the same baseline in a Big Number composition. Korean digit–counter pairs such as “110명” and “24권” read as one expression, even when the number uses a larger size. Retain spacing in “한 명” and “260 ms” and keep each pair on one line. Set natural Hangul wrapping first, then add targeted breaks or shorten the phrase if a line fails. [National Institute of Korean Language, Article 43](https://www.korean.go.kr/kornorms/m/m_regltn.do)
- Check at render size and at a presentation-distance reduction. Move secondary detail before shrinking type. Treat the token sizes as layout starts. A source footer can be smaller than audience-facing chart labels. Font size alone does not establish readability.
- Verify licensing before bundling a font. The skill references installed fonts and ships no font files. Use the [research record](research.md#글꼴과-접근성) for font and accessibility sources.
