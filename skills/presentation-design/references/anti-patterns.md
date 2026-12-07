# Presentation anti-patterns

Use severity to triage. A blocker changes facts, obscures mandatory information, or makes the requested artifact unusable. A major issue materially weakens communication. A minor issue can be deferred if readability, meaning and evidence are intact. Heuristic flags require interpretation in the actual deck. The [corrected examples](reference-index.md#수정-전후-예시) illustrate representative repairs.

| Anti-pattern | Detect and impact | Severity | Correction | Automation and review |
| --- | --- | --- | --- | --- |
| Wall of text | Long continuous lines make the main message hard to find | Major | Extract assertion, visible evidence and note detail | Count length and rendered lines; check meaning visually |
| Bullet-point dumping | Many peer bullets conceal order and importance | Major | Split into meaningful groups or a comparison, move exposition into notes | Count items; review hierarchy |
| Document-to-slide conversion | Slide titles reproduce headings with no decision or narrative | Major | Organize around the audience's questions | Detect title similarity; review the sequence |
| Repetitive card grids | Most slides share the same slots despite different information | Major | Match each slide to evidence and relationship | Count patterns; assess purpose visually |
| Excessive rounded rectangles | Walls of repeated capsules add edges without meaning | Minor | Use shared alignment and simple rules | Sample shape tokens; inspect |
| Decorative icon overload | Icons create a competing layer of attention | Minor | Retain functional signals and remove duplicates | Count shapes; judge contribution |
| Unsupported statistics | A number lacks a source, unit or calculation | Blocker | Supply a traceable source or use an explicit limitation | Check presence; compare to source |
| Fake screenshots | A concept is presented as proof that a product exists or works | Blocker | Substitute authentic evidence or label the concept | Check label/locator; confirm provenance |
| Excessive density | Crowding impedes reading and hides scope or caveats | Major | Prioritize, split or move supporting material | Measure elements and overlap; inspect |
| Tiny typography | Projected labels or essential conditions are unreadable | Major | Remove duplication, redistribute space or separate the slide | Measure size; inspect at scale |
| Excessive colors | Unrelated accents flatten visual hierarchy | Major | Use neutral surfaces, one project accent and meaningful semantic colors | Compare computed colors; review roles |
| Excessive borders and shadows | Every block competes for attention | Minor | Reserve boundaries for structure and meaning | Count decorative styles; inspect |
| Inconsistent alignment | Related elements have different reference lines | Major | Use common grid guides and equal spacing where appropriate | Compare geometry; inspect intentional offsets |
| Unnecessary diagrams | A simple statement is broken into meaningless shapes | Major | Use a concise statement or visual evidence | Requires judgment |
| Overly complex diagrams | Crossings, density or tiny labels hide core relationships | Major | Show the relevant subgraph; keep the rest in the appendix | Detect crossings where possible; trace relations |
| Decorative charts | Shape implies data without a measurable distinction | Major | Use actual plotted data or substitute an appropriate visual | Check series; inspect claim relevance |
| Repeated information | Title, chart description or adjacent slides restate the same point | Minor | Give each repetition a distinct purpose or remove it | Flag text similarity; assess narrative role |
| Weak contrast | Labels blend into the background | Major | Adjust foreground/background and avoid status by color alone | Measure known solid pairs; inspect images and complex backgrounds |
| Inconsistent typography | Unplanned fonts or roles create uneven reading | Major | Apply a token scale and verify substitutions | Compare computed typography; inspect actual glyphs |
| Generic titles | A topic label omits the finding, decision or purpose | Major | State the actionable finding and retain uncertainty | Flag repeated and vague titles; check meaning |
| Visual contradicts data | Values, baseline, arrows or ordering disagree with the source | Blocker | Correct the model and regenerate the chart or diagram | Compare data where available; trace visual encoding |
