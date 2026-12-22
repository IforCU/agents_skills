# Technical Editorial Design

Start with the question a reader should be able to answer by pointing at the drawing. Identify the entities, relations, conditions and source for each important mark. Use one primary diagram per question. Split a second explanation when it needs a different reading order or scale.

## Choose the relationship

| Reader's question | Treatment and candidate pattern | What must be visible |
| --- | --- | --- |
| What differs between two structures? | Structural Comparison · `split_comparison` | Align corresponding parts at the same scale and mark the changed link. |
| What connects to what? | Architecture Diagram · `architecture_diagram` | Group components by role. Label the direction and payload of each critical interface. |
| How does an input become an output? | Process Flow · `process_flow` | Ordered actions and handoffs. Use `decision_tree` when a condition determines the outcome. |
| How large is the result? | Metric Visualization · `big_number` | Value, unit, population and period. When a baseline is essential, plot the comparison. |
| Where does the measured difference occur? | Annotated Analytical Chart · `data_storytelling` | Anchor a short observation to the actual point or interval. Preserve gaps and comparable scales. |
| How did the structure evolve across versions? | Evolution Diagram · `split_comparison` or `comparison_matrix` | Keep stable elements aligned across documented versions. Distinguish proposed changes and avoid implying causation. |
| How are the entities related? | Relationship Diagram · `relationship_graph` | Name the link type. Use direction only when the relation has one. |
| When did events happen? | Timeline · `timeline` | Dates and gaps. Distinguish event order from elapsed time and plans from observations. |
| Who acts at each step and when does work change hands? | Swimlane Process · `process_flow` | One lane per actor, steps in time order and a connector at each handoff. |
| What does each level add to the one before it? | Cumulative Scope · `layered_model` | Inherited blocks repeated in place and only the addition on top. |
| Which parts of a screen matter, or where do I go next? | Numbered Walkthrough · `annotated_screenshot` | The same numbers on the image, its detail and the explanation. |
| Who owns each component and what crosses the boundary? | Responsibility Boundary · `architecture_diagram` or `comparison_matrix` | Label owners and handoffs. Use a matrix for ownership alone. Leave unknown assignments explicit. |

For example, if an index sends candidates and a request sends permissions to a filter, show two inputs converging on the filter. A three-step chain would invent a dependency between the inputs. If the question changes to who operates the filter, use documented ownership or mark it unknown.

## Compose and check

- Start with the `editorial_technical` preset unless the brief sets a style. Use an off-white ground, monochrome type and one accent with a stated purpose, such as the changed path. Pair it with a label or line style. Use monospace selectively for technical metadata such as field names and version IDs.
- Align related objects on a grid. Use simple geometry, thin consistent strokes and clear arrowheads. Reserve a dashed boundary for a named distinction. Label the object or edge directly and keep crossing lines away from labels. Split a crowded view at a named interface and preserve the handoff on both slides.
- A visual above its explanation can lead to a short implication below. Omit a repeated takeaway when the headline already carries it. Use side-by-side alignment for comparisons and inline callouts for local explanations. The bundled layouts lead with the headline.
- Choose a [custom visual](rendering.md#format-paths) if the starter would lose meaning, for example paired topologies, direct mark annotations, undirected links or ownership boundaries. Treatment names are descriptive. Use only supported manifest IDs and payloads.
- Before reading the prose, trace the critical path or comparison from the rendered marks. Compare it with the source, including exceptions and the meaning of each accent or boundary. Remove any mark that implies an unsupported order, dependency or magnitude.
