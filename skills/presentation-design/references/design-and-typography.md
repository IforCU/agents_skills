# Design system and Korean typography

Define the palette, type hierarchy and alignment before building slides. Honor user-provided branding, masters, aspect ratio and fonts. Choose a [design preset](../assets/design-tokens.json) suited to the topic and viewing conditions, or set the manifest's `accent` to the project's emphasis color. A light canvas is a practical starting point. A dark canvas can suit a talk with predominantly dark visual evidence. Check the text and accent against the chosen background.

| Preset | Composition |
| --- | --- |
| Minimal Corporate | Aligned content, clear headlines, light neutral canvas |
| Editorial Technical | Asymmetric columns, larger margins, emphasis through space and type |
| Product Keynote | Spacious focal composition, few labels, strong foreground contrast |
| Research Presentation | Related findings and evidence placed together with descriptive captions |
| Data-Driven Executive | Prominent metric or comparison, space for units and context |

The starter uses a 12-column grid, a spacing scale, five palettes, and 16:9, 16:10 and 4:3 canvases. Use the token file for background, roles, colors, regular typography, line height and margins. Use restrained rules and chart accents. Preserve type and spacing relationships when applying a different palette. Choose layouts based on the content, even when a theme favors a certain composition.

## Hierarchy and composition

- Give the cover title space to establish the topic. Use `role: "cover"` on the first main slide with `big_statement`, `statement`, `visual.kind: "none"` and empty `evidence`. Set `content.headline` to the title. Add `content.subtitle` for an optional topic subtitle and `content.identification` for essential date, presenter or organization details. Put scope, results, methods and sources on content slides or in notes.
- Set a reading order from the conclusion headline to the primary visual and its evidence. Add a subtitle just below the headline only when it contributes context the reader needs before reaching the body. Use `content.lead` for that optional line in the starter. Set it in smaller, legible gray and omit it when the headline stands on its own.
- Place short source or method notes near the related text, chart or image in smaller, legible gray. Keep evidence, units and caveats that affect how the audience interprets the result in the main graphic or body. Check gray text against the actual background.
- Compose directly on the canvas. Align related elements on shared guides and use deliberate gaps to separate groups. Give the primary evidence enough space for labels. Use symmetry for comparisons and asymmetric placement when the evidence needs more room. Preserve open areas where empty space sharpens the focus.
- When a slide feels tight, count the separate text blocks before adjusting gaps or type. Attach labels to the primary visual, keep one legend, and move a second table, status strip or summary box to its own slide.
- Use unboxed headings, body text and evidence. Exclude repeated filled panels, borders around text groups, rounded cards, shadows, top accent rules and status badges. Reserve visible lines and shapes for data, boundaries, transitions and other relationships the audience needs to see.

## Semantic color

- Keep background, primary text and supporting text neutral. Use the project accent for the key observation, metric or path. Keep the same meaning for each role throughout the deck. Express statuses in words. Use line style, direct labels or marker shape for distinctions such as an exception path.
- Use more than one hue in a chart only when the data requires distinct categories or series. Define the mapping before plotting, use it consistently, and verify that labels or symbols preserve meaning without color. Check contrast on the actual output.
- Chart colors set by the user, the brand or the project record come first. Without them, use the accent for other charts and these defaults for the following ones:
  - **Outcomes** Green for positive, red for negative, light amber for incomplete, gray for no result, and slate `#64748B` for attempted but undetermined.
  - **Magnitude comparison** Gray for every mark, with red only on the one value the headline names. Here red means emphasis, an exception to a single meaning per color, so the headline says why that value stands out.
  - **Paired charts** The same item keeps the same color in both charts.
- Label each mark with its name and value, because green and red can look alike. The starter charts draw only the accent and a lighter tint of it, so use a [custom chart](rendering.md#format-paths) for these colors.

## Korean text

- Use short, natural headlines and familiar Korean. Write concise bullets for visible lists. Keep the recognized spelling of necessary product and API names and explain an unfamiliar term briefly at first use. Use full sentences when the reasoning or qualification needs them.
- Check Hangul/Latin letter weight, letter spacing and line height together. The HTML starter prioritizes Pretendard and Noto Sans KR, followed by locally available system fonts. Check actual glyph rendering and substitution. The PPTX starter sets Latin and East Asian font references and supports an explicit installed font. Treat browser and Office results independently.
- Break lines at meaningful phrases. Keep text around punctuation, numerals, units, signs, versions and product names together when useful. Keep a number and its unit on the same baseline in a Big Number composition. Korean digit–counter pairs such as “110명” and “24권” read as one expression, even when the number uses a larger size. Retain spacing in “한 명” and “260 ms” and keep each pair on one line. Set natural Hangul wrapping first, then add targeted breaks or shorten the phrase if a line fails. [National Institute of Korean Language, Article 43](https://www.korean.go.kr/kornorms/m/m_regltn.do)
- Check at render size and at a presentation-distance reduction. Move secondary detail before shrinking type. Treat the token sizes as layout starts. A source footer can be smaller than audience-facing chart labels. Font size alone does not establish readability.
- Verify licensing before bundling a font. The skill references installed fonts and ships no font files. Use the [research record](research.md#글꼴과-접근성) for font and accessibility sources.
