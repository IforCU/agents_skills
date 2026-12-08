# Visual pattern library

Start with the information type in the [selection rules](../rules/visual-selection-rules.json). A named treatment such as Zoom-in Callout or Data Pipeline Diagram describes how to use an existing pattern. Use its `prefer` values as manifest pattern IDs. Use the rendered example at the matching row of the [visual reference index](reference-index.md). Treat content budgets as prompts to review density.

## Big Statement

`big_statement`

- **Use** for a conclusion or decision. Select it when the takeaway fits in one short headline.
- **Avoid** when the claim needs a visible comparison first.
- **Compose** Let the oversized statement dominate. Add a short qualification or source when needed.
- **Example** “판매 기록을 보고 발주량을 정합니다”.
- **Anti-pattern** Title, subtitle and cards repeat the conclusion.
- **Validate** At a glance, readers can state the decision and any visible qualification.

## Big Number

`big_number`

- **Use** for one quantitative result. Select it when a metric has a meaningful interpretation on its own.
- **Avoid** when two or more values are needed to understand a trend or ranking.
- **Compose** Give the value the main field. Keep the value and unit on one baseline and apply the language's spacing, for example “110명”, “24권” or “260 ms”. One number is primary. Supporting text carries the period, sample or baseline. Use traced data.
- **Example** “에세이 A의 2주 판매량” with “24권” as the focal point.
- **Anti-pattern** A large 24 without a unit or measurement context.
- **Validate** Check the value, unit, denominator or comparison basis and precision against the source.

## Assertion–Evidence

`assertion_evidence`

- **Use** for one testable claim and its support. Select it when the visual directly supports the headline.
- **Avoid** when the available visual only illustrates the topic.
- **Compose** Put the claim above a dominant chart, diagram, table or evidence list. Use a short assertion. Keep the evidence legible and the qualification near it.
- **Example** “판매량은 품목마다 달랐습니다”.
- **Anti-pattern** A headline about improvement paired with a generic illustration.
- **Validate** Ask whether the visual supports the precise claim and preserves the observed scope.

## Editorial Layout

`editorial_layout`

- **Use** for asymmetric narrative and emphasis. Select it when the audience benefits from a clear reading sequence.
- **Avoid** when equal comparison requires equal visual weight.
- **Compose** Use a narrow message column and a larger evidence column on a common grid. Use whitespace as separation. Use one image, metric or short grouped text block.
- **Example** “월요일에 재고를 확인하고 발주량을 제안합니다”.
- **Anti-pattern** Two uneven columns with no alignment or reading direction.
- **Validate** Check reading order and both columns independently at normal size.

## Bento Grid

`bento_grid`

- **Use** for independent items with unequal importance. Select it when one item deserves more space and the others still stand alone.
- **Avoid** when items are steps in a sequence or need common criteria.
- **Compose** Use a larger primary tile and smaller related tiles on shared guides. Keep one topic per tile and use restrained surfaces. Assets must support their own tiles.
- **Example** “발주 전에 확인하는 세 가지 정보”.
- **Anti-pattern** Six equally decorated tiles for one step-by-step process.
- **Validate** Tile size follows importance and repeats no message.

## Split Comparison

`split_comparison`

- **Use** for before/after or two alternatives. Select it when both sides can be compared on a common basis.
- **Avoid** when the objects use incompatible units or conditions.
- **Compose** Place corresponding measures or descriptions on aligned left/right fields. Keep the criteria and visual scale equal. For a structural before–after, align matching components and mark what changed. Put the comparison conclusion above.
- **Example** “고정 수량에서 판매 기록을 반영한 발주로”.
- **Anti-pattern** Large, colorful improved side and a shrunken old side hide equivalent information.
- **Validate** Check the same criteria, conditions and visual scale.

## Process Flow

`process_flow`

- **Use** for a sequence of actions. Select it when the original evidence defines the order and transitions.
- **Avoid** when the elements are peers, architectural layers or an undocumented sequence.
- **Compose** Show a small number of stages in reading order and write the key transition. Give each step a verb or action label and preserve necessary exceptions.
- **Example** “판매 기록 검토부터 주문까지”.
- **Anti-pattern** Arrows join all actions into a linear path even though approval can branch.
- **Validate** Follow the sequence from input to outcome and check each connector against the source.

## Architecture Diagram

`architecture_diagram`

- **Use** for system boundaries, components and information flow. Select it when the location and direction of interactions can be traced.
- **Avoid** when an illustrative shape is being presented as the deployed architecture.
- **Compose** Group components by responsibility. Position boundaries and directional links visibly. Keep labels short and include proof of topology or a proposed-design label.
- **Example** “판매 기록과 재고 기록을 발주 도구에서 합칩니다”.
- **Anti-pattern** Every service has an arrow to every other service with no link labels.
- **Validate** Verify node roles, boundaries, directions and proposed versus implemented status.

### Data pipelines, combined inputs and model internals

- Trace input → processing → transformation → output wherever those stages exist. Use distinct shapes or labels for processing modules and data objects. Label the data type, format or state at important handoffs and keep role colors and symbols consistent.
- Show the conditions or relationships behind branches, merges, loops and dependencies. For combined inputs, label what each source contributes and how the inputs merge. For model internals, show the documented blocks and intermediate representations at the level supported by the source.
- Emphasize the modules responsible for the slide's conclusion. Group or move secondary detail to a linked slide or appendix. Label the scope and retain any dependency, transformation or exception needed to explain the result. Trace normal and exception paths from the rendered diagram back to the source.

## Relationship Graph

`relationship_graph`

- **Use** for non-sequential entity relationships. Select it when links have identifiable actors and typed relationships.
- **Avoid** when a chronological or layered reading would describe the same content more clearly.
- **Compose** Place central entities near related groups and label relationship types. Keep nodes short. Use a traceable edge list when labels need more space.
- **Example** “거래처 두 곳과 공급 관계를 확인합니다”.
- **Anti-pattern** Similar color is used as the only indication of affiliation.
- **Validate** Check that links have a defined direction or are explicitly undirected.

## Comparison Matrix

`comparison_matrix`

- **Use** for precise comparison across alternatives. Select it when each alternative can be evaluated on the same dimensions.
- **Avoid** when the available data are unaligned or the comparison depends on prose.
- **Compose** Use row and column headers, consistent units and readable cell values. Lead with the comparison result and limit the visible rows. Move detail to the appendix.
- **Example** “발주 방식은 주기와 수량 기준이 다릅니다”.
- **Anti-pattern** Cells contain different measurement criteria presented as one ranking.
- **Validate** Check row/column correspondence and distinguish unknown values.

## Timeline

`timeline`

- **Use** for observed chronology or dated state changes. Select it when dates or an ordinal sequence are supported by the source.
- **Avoid** when the audience needs to decide future ownership or commitments instead.
- **Compose** Place events on a dated sequence. State whether spacing represents duration. One date and action per milestone. Retain material gaps.
- **Example** “가상 판매 기록은 2주간 수집했습니다”.
- **Anti-pattern** Equally spaced labels imply equal elapsed time for unequal periods.
- **Validate** Check ordering, dates, and whether visual spacing implies true durations.

## Roadmap

`roadmap`

- **Use** for future milestones and dependencies. Select it when the audience needs to understand an intended sequence.
- **Avoid** when the dates are historical or the plan has not been stated.
- **Compose** Place planned phases in order and identify dependencies or decision points. Use a plan label, concise milestone names, and dates or ranges as available.
- **Example** “다음 달까지 재발주 시범을 점검합니다”.
- **Anti-pattern** A future phase is labeled as a completed result.
- **Validate** Distinguish intended dates, confirmed commitments and actual completion.

## Product Showcase

`product_showcase`

- **Use** for product behavior shown through its interface. Use the authentic capture for a working feature. Use a labeled concept for work that the brief identifies as conceptual.
- **Avoid** when an illustrative image is the only basis for claiming a release.
- **Compose** Give the screenshot primary space and add a short feature observation. Keep the relevant screen legible. Crop with context and preserve source provenance.
- **Example** “버튼이나 방향키로 장표를 넘깁니다” with a capture of the working slide viewer.
- **Anti-pattern** A generated image is described as actual implementation proof.
- **Validate** Confirm asset provenance and screenshot or mockup status.

## Annotated Screenshot

`annotated_screenshot`

- **Use** for a specific location or behavior in an interface. Select it when short callouts can be pointed to unambiguous regions.
- **Avoid** when the full screenshot is unreadable at presentation size.
- **Compose** Use short callouts with thin connectors or numbered anchors. For a Zoom-in Callout, enlarge only the relevant region and keep a locator on the wider view. Muting unrelated regions is optional. Keep labels and overlays clear of the feature and its state.
- **Example** “발주량 제안이 표시되는 위치를 짚습니다”.
- **Anti-pattern** Arrows and balloons cover the control they describe.
- **Validate** Check anchor positions, crop context and reading order at normal size.

## Data Storytelling

`data_storytelling`

- **Use** for one evidence-backed quantitative finding. Select it when pattern, change or difference is the claim.
- **Avoid** when the series is incomplete or comparisons cannot be interpreted with the available conditions.
- **Compose** Use the chart as the focus and highlight the relevant observation. For a time series, use elapsed-time spacing. For incident analysis, anchor the annotation to the affected interval or point and show the reference or threshold when supported. Follow the [data rules](evidence-and-data.md#data) for scales, series and missing values.
- **Example** “에세이 A는 토·일요일에 더 많이 팔렸습니다”.
- **Anti-pattern** Qualitative opinions are converted to precise percentages for a chart.
- **Validate** Check every plotted value, aggregation, scale, missing value and visible qualifier.

## State Transition

`state_transition`

- **Use** for lifecycle states and transitions. Select it when a change in state has a trigger or guard condition.
- **Avoid** when the source only describes a task list without distinct states.
- **Compose** Show states as nodes and write transition triggers on or near edges. Use concise state labels. Preserve loops, failure paths and final states when relevant.
- **Example** “발주 건은 승인 이후 주문 상태가 됩니다”.
- **Anti-pattern** Activities are named as states and retry conditions are omitted.
- **Validate** Check valid states, transition conditions and any repeat paths.

## Decision Tree

`decision_tree`

- **Use** for conditional decisions and outcomes. Select it when branch conditions can be stated clearly.
- **Avoid** when the criteria are unknown or the branches do not represent decisions.
- **Compose** Lead with the decision question and connect labeled branches to outcomes. Use short, actionable branch labels and show unknown outcomes when needed.
- **Example** “재고 위험에 따라 발주 여부를 결정합니다”.
- **Anti-pattern** Both unlabeled branches appear to have the same meaning.
- **Validate** Trace each answer to the correct outcome and test boundary cases.

## Layered Model

`layered_model`

- **Use** for responsibilities or abstraction levels. Select it when the relative roles and dependencies are established.
- **Avoid** when layers imply dependencies or hierarchy unsupported by evidence.
- **Compose** Stack layers in a consistent order and describe each responsibility in one line. Use restrained lines and consistent labels. Show dependencies only when sourced.
- **Example** “재발주에는 기록과 판단과 실행이 필요합니다”.
- **Anti-pattern** A stack appears to require an unverified dependency between independent teams.
- **Validate** Verify responsibilities, order and any marked dependency.

## Status Matrix

`status_matrix`

- **Use** for progress, limitations and next action. Select it when items have comparable status categories.
- **Avoid** when statuses use different criteria or unknown outcomes are omitted.
- **Compose** Place item, explicit state and next step in aligned columns. Use words as well as any status color. Keep blockers and missing verification visible.
- **Example** “재고 기록은 준비됐고 발주 시범은 예정입니다”.
- **Anti-pattern** Green dots stand for both implemented and validated work.
- **Validate** Confirm category definitions, source status, and legibility without color.
