# Design system and Korean typography

Choose one [design preset](../assets/design-tokens.json) for the deck and apply it consistently. Honor user-provided grids, branding, masters, aspect ratio and available fonts. Use neutrals plus one project accent as a starting point. Semantic colors may signal distinct states, with text, a marker or a pattern carrying the same meaning. Avoid decorative gradients, shadows, repeated panels and palettes driven by an arbitrary count of colors.

| Preset | Composition |
| --- | --- |
| Minimal Corporate | Aligned grid, direct headings, neutral surfaces, restrained dividers |
| Editorial Technical | Asymmetric columns, larger margins, emphasis through space and type |
| Product Keynote | Spacious focal composition, few labels, strong foreground contrast |
| Research Presentation | Related findings and evidence placed together with descriptive captions |
| Data-Driven Executive | Clear metric or comparison first, compact charts and decisions |

The starter uses a 12-column grid, a spacing scale, five palettes, and 16:9, 16:10 and 4:3 canvases. Use the token file for background, roles, colors, regular typography, line height and margins. Use restrained rules and chart accents. Preserve type and spacing relationships when applying a different palette. Choose layouts based on the content, even when a theme favors a certain composition.

## Korean text

- Prefer short, natural headlines and consistent technical nouns. Use full sentences when reasoning or qualifications require them. Keep acronym definitions available and retain the recognized English spelling of APIs and product names.
- Check Hangul/Latin letter weight, spacing and font line heights together. The HTML starter prioritizes Pretendard and Noto Sans KR, followed by locally available system fonts. Check actual glyph rendering and substitution. The PPTX starter sets Latin and East Asian font references and supports an explicit installed font. Treat browser and Office results independently.
- Break lines at meaningful phrases. Keep text around punctuation, numerals, units, signs, versions and product names together when useful. Keep a number and its unit on the same baseline in a Big Number composition. Korean digit–counter pairs such as “110명” and “24권” read as one expression, even when the number uses a larger size. Retain spacing in “한 명” and “260 ms” and keep each pair on one line. Set natural Hangul wrapping first, then add targeted breaks or shorten the phrase if a line fails. [National Institute of Korean Language, Article 43](https://www.korean.go.kr/kornorms/m/m_regltn.do)
- Check at render size and at a presentation-distance reduction. Move secondary detail before shrinking type. Treat the token sizes as layout starts. A source footer can be smaller than audience-facing chart labels. Font size alone does not establish readability.
- Verify licensing before bundling a font. The skill references installed fonts and ships no font files. Use the [research record](research.md#글꼴과-접근성) for font and accessibility sources.
