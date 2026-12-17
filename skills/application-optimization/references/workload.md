# Workload Optimization

Read the decision table first and open only the sections of candidate techniques. Implementation guidance is language-neutral; confirm the project's stack with each card's Stack lookup (SKILL.md §4).

Links verified on 2026-12-17 by fetching each page and confirming the cited statement.

## Decision table

| Technique | Signals | Preconditions | Avoid when | Try first |
| --- | --- | --- | --- | --- |
| [Lazy Evaluation](#lazy-evaluation) | Values computed eagerly but often unused; whole sequences built before the first element is consumed | Consumers may not need every value; computation is pure or its timing is irrelevant; the deferral boundary is clear | Result is always used; computation has side effects or must fail early; inputs may change before evaluation | Delete the unused computation; evaluate conditionally at the call site |
| [Early Exit](#early-exit) | Loops or pipelines keep running after the answer is known; full scan to find one match or first failure | The answer is decided before all input is seen; remaining work cannot change the result | Every item must be processed (auditing, side effects, aggregation); exit would skip required cleanup | Reorder so the deciding check comes first; a lookup structure instead of a scan |
| [Short-circuit Evaluation](#short-circuit-evaluation) | Costly operands in compound conditions evaluated before cheap ones; guards placed after the guarded call | Language semantics guarantee operand skipping; operands are free of required side effects | Operands with side effects that must always run; evaluation order is not guaranteed by the language | Reorder conditions cheap-first; keep as is when costs are similar |
| [Pruning](#pruning) | Search, traversal or query expands branches that cannot affect the result; large candidate sets filtered at the end | A valid bound or predicate proves a branch irrelevant; checking costs less than exploring | Bound is weak or wrong; result must include all branches; checking cost exceeds exploring cost | Filter earlier in the pipeline; index or partition the data |
| [Incremental Processing](#incremental-processing) | Aggregate or derived state fully recomputed after small input changes; total runtime scales with history | Operation can be updated from previous state plus new input; prior state is stored; a full recompute path exists | Operation is not decomposable; changes are widespread; state storage costs more than recompute | Run the full job less often; cache the result with expiry |
| [Delta Processing](#delta-processing) | Whole datasets re-sent or reloaded when a small fraction changed; sync copies unchanged records | Changes are identifiable (version, timestamp, log); deletes are detectable; consumers can apply a delta | No reliable change marker; deletions are invisible; deltas are as large as the data; ordering or gaps cannot be handled | Compress the full transfer; run a periodic full sync |
| [Dirty Checking](#dirty-checking) | Unchanged items rewritten, re-rendered, or recomputed; work done regardless of modification | Cheap, reliable way to detect change; change detection cost is lower than the work saved | Detection is as expensive as the work; false negatives cause missed updates; hidden mutations bypass the check | Track explicit change events; always write if writes are cheap |
| [Selective Processing](#selective-processing) | Full set processed though only a subset matters; rows, fields or partitions irrelevant to the request | The relevant subset is identifiable cheaply before the work; the rest can be skipped without effect | Subset selection costs about as much as processing; skipped items affect correctness; selection criteria are unstable | Narrow the input at the source (filter, projection); archive cold data |
| [Algorithm and Data Structure Selection](#algorithm-and-data-structure-selection) | Time grows faster than input size; lookup by scanning; repeated sorting or membership tests on lists | Input size and access pattern known; a measured or analysed hot spot; required ordering and stability semantics defined | Input is small; choice changes ordering, stability or precision semantics; gain is not in a hot path | Use the standard library's tested structure; keep the simple version for small inputs |

## Lazy Evaluation

- **Concept:** Defer computing a value or sequence element until a consumer actually needs it, and compute it at most as far as needed.
- **Inefficiency:** Values or whole collections are produced up front although some or all are never used.
- **Signals:** Intermediate collections built fully before filtering or taking the first few elements; expensive values computed on every path though only some paths read them; large data materialized in memory for one pass.
- **Preconditions:** Some consumers may not need every value; the computation is pure or its timing does not matter; the deferral boundary (where evaluation is forced) is clear.
- **Use when:** A significant fraction of values is unused, or streaming one element at a time avoids holding the whole sequence in memory.
- **Avoid when:** The value is always used, so deferral only adds bookkeeping; the computation has side effects or reads state that may change before evaluation; errors must surface early rather than at first use; the deferred computation holds an open resource such as a connection or file.
- **Expected effect:** Less computation for unused values and lower peak memory for streamed data; first-use latency moves to the consumer; total work is unchanged if everything is eventually used.
- **Cost and complexity:** Evaluation order becomes harder to reason about, errors surface far from their cause, and debugging and profiling are less direct.
- **Consistency and concurrency risks:** A deferred computation sees the state at evaluation time, not at definition time; evaluating twice may repeat work or diverge; concurrent first use can race.
- **Failure modes:** Resources released before deferred use; repeated evaluation of an expensive deferred sequence; exceptions at unexpected places; unbounded chains of deferred operations holding memory.
- **Alternatives:** Lazy Initialization (resource) defers creating a costly object or connection until first use, while Lazy Evaluation defers computing values or sequence elements. Selective Processing decides up front which items to process. Removing the unused computation is simpler than deferring it. Caching (redundancy) avoids repeated evaluation.
- **Implementation:** Defer only pure computations; define one evaluation point and whether results are remembered; materialize explicitly when the data is reused or when a resource must be closed; keep deferred chains short and document where evaluation is forced.
- **Stack lookup:** Does the language, collection library, ORM or query layer already evaluate lazily by default, and where is it forced? Which operations materialize? Which version-specific behavior (iterator reuse, fetch strategy) matters?
- **Verification:** Count elements or values actually computed before and after (STRUCTURAL); compare peak memory and execution time on the same input (MEASURED); test that results and error behavior are unchanged.
- **Sources:** None — general principle; no decision-driving external claim.

## Early Exit

- **Concept:** Stop a loop, scan or pipeline as soon as the result is determined, instead of finishing the remaining work.
- **Inefficiency:** Work continues after the answer is already known.
- **Signals:** Full iteration to find one match or check existence; validation that continues collecting errors nobody reads; search or retry loops with no break condition once success is certain.
- **Preconditions:** The result is fully decided at the exit point; remaining items cannot change it; no required side effect or cleanup is skipped.
- **Use when:** The decisive item tends to appear early or the exit condition is cheap, and the remaining work is expensive.
- **Avoid when:** Every item must be processed (auditing, metrics, aggregation, mandatory side effects); the exit skips cleanup that must run; the contract requires reporting all errors; ordering assumptions make the first match differ from the intended one.
- **Expected effect:** Work falls in proportion to how early exits occur; no effect when the decisive item is typically last or absent.
- **Cost and complexity:** Multiple exit points make control flow and resource cleanup harder to follow.
- **Consistency and concurrency risks:** Partial work done before exit may leave state half updated; in concurrent scans, cancellation of other workers must be handled; the first match found may depend on iteration order.
- **Failure modes:** Wrong result when the exit condition is incomplete; leaked resources on early return; non-deterministic first match under parallel search; skipped logging or accounting.
- **Alternatives:** Short-circuit Evaluation is the same idea inside a boolean expression, which the language already provides and you only order. Pruning cuts branches within a search before they are explored, while Early Exit stops the whole operation. An index or lookup structure (Algorithm and Data Structure Selection) avoids the scan entirely.
- **Implementation:** Exit as soon as the outcome is determined; guarantee cleanup on every exit path; order checks so the likely deciding item comes first when order does not matter; for parallel search, cancel remaining workers once a result exists.
- **Stack lookup:** Does the library function in use (find, any, exists, validation) already stop at the first decisive item? Which version-specific behavior differs for eager versus lazy variants?
- **Verification:** Count items examined before and after on representative inputs (STRUCTURAL); compare execution time on inputs where exit is early, late and absent (MEASURED); verify outputs and side effects equal the full-run version.
- **Sources:** None — general principle; no decision-driving external claim.

## Short-circuit Evaluation

- **Concept:** In a compound boolean condition, skip evaluating later operands once the result is determined by earlier ones.
- **Inefficiency:** An expensive condition or guarded call is evaluated although a cheaper operand already decides the outcome.
- **Signals:** Compound conditions with a costly call (query, remote request, heavy computation) placed before a cheap check; null or range guards placed after the guarded access.
- **Preconditions:** Language semantics guarantee that operands are skipped; operands have no side effects that must always happen.
- **Use when:** Operand costs differ clearly and the cheap or highly selective operand can decide most cases.
- **Avoid when:** An operand has a required side effect or can throw; the language does not guarantee evaluation order for that operator; reordering changes which error is reported; costs are similar so reordering adds no value.
- **Expected effect:** Fewer evaluations of the costly operand, in proportion to how often the cheap operand decides; no effect when the cheap operand rarely decides.
- **Cost and complexity:** Condition order becomes meaningful and must be preserved by later edits; hidden dependencies between operands.
- **Consistency and concurrency risks:** Skipped operands skip their side effects; readers may assume all operands run; guards that protect a later operand (such as null checks) must remain first.
- **Failure modes:** Reordering moves a guard after the guarded access; expected side effects not happening; different behavior between non-short-circuit and short-circuit operators of the same language.
- **Alternatives:** The language already provides this, so the developer decides only condition order and operand side effects; nothing needs to be built. Early Exit stops loops or whole operations, and Pruning cuts search branches. Lazy Evaluation defers values in general rather than inside one boolean expression.
- **Implementation:** Put guards first, then the cheapest and most selective checks, then costly ones; keep side-effecting operations out of conditions; add a comment where order is required for safety.
- **Stack lookup:** Does the language guarantee short-circuiting for the operators in use, and which operators (such as bitwise or non-short-circuit forms) do not? Do query or rule engines in use reorder conditions themselves?
- **Verification:** Count evaluations of the costly operand on representative inputs (STRUCTURAL); compare execution time only if the operand is a measured hot spot (MEASURED); test guarded cases (null, empty, out of range).
- **Sources:** None — general principle; no decision-driving external claim.

## Pruning

- **Concept:** Cut off branches of a search, traversal or query that provably cannot change the result, before exploring them.
- **Inefficiency:** Large parts of a search space are explored or candidate sets built although they cannot matter.
- **Signals:** Recursive search or traversal visiting irrelevant subtrees; candidate sets generated in full and filtered at the end; queries scanning partitions that cannot match.
- **Preconditions:** A valid bound, predicate or index proves a branch irrelevant; the test is cheaper than exploring the branch; the pruning rule never discards a branch that could contain the answer.
- **Use when:** The search space is large, most branches fail early, and a sound cut condition is available.
- **Avoid when:** The bound is loose, heuristic or unproven, so correct results might be lost; the result must include all branches; checking costs more than exploring; the data distribution is unknown and pruning rarely triggers.
- **Expected effect:** Fewer nodes, rows or partitions visited, depending on how tight the bound is and how the data is distributed; unchanged results if the rule is sound.
- **Cost and complexity:** Proving and maintaining the cut condition, extra metadata or indexes, harder reasoning about completeness.
- **Consistency and concurrency risks:** Bounds derived from shared best-so-far values need safe updates in parallel searches and make results order-dependent; stale metadata prunes valid branches.
- **Failure modes:** Wrong results from an unsound rule; stale partition statistics or indexes pruning live data; pruning that never triggers while adding overhead.
- **Alternatives:** Early Exit stops the whole operation, Pruning removes subsets inside it. Selective Processing narrows input by relevance before the work starts. Filtering earlier in a pipeline or partitioning data is simpler than a custom search rule. Algorithm and Data Structure Selection may replace the search.
- **Implementation:** Express the cut condition as a conservative predicate that may keep too much but never discards a valid branch; apply the cheapest checks first; keep a flag or test to run without pruning; record counts of pruned branches.
- **Stack lookup:** Does the database, search engine or library already prune (partition pruning, index use, predicate pushdown) and how is that shown in query plans or logs? What statistics or indexes must be kept current? Which version-specific limits apply?
- **Verification:** Count branches, rows or nodes visited with and without pruning (STRUCTURAL); compare execution time under the same data (MEASURED); verify results equal the unpruned version on test and randomized inputs.
- **Sources:** None — general principle; no decision-driving external claim.

## Incremental Processing

- **Concept:** Update a result or derived state from its previous value and the new input, instead of recomputing from all the data.
- **Inefficiency:** A small change triggers recomputation over the full history or dataset.
- **Signals:** Aggregates, indexes or reports rebuilt from scratch each run; runtime grows with total data rather than new data; a nightly full rebuild of mostly unchanged results.
- **Preconditions:** The operation can be decomposed so that new data updates previous state (sums, counts, merges); the previous state is stored reliably; a full recompute path exists for repair.
- **Use when:** New data is small relative to the total and the update logic is straightforward and exact.
- **Avoid when:** The operation is not decomposable (some medians, global rankings); changes touch most of the data; corrections or late arrivals invalidate earlier state without a handling rule; storing state costs more than recomputing.
- **Expected effect:** Work per run scales with the size of the change instead of the total; storage grows for retained state; result correctness depends on the update logic matching a full recompute.
- **Cost and complexity:** State storage, update and merge logic, backfill and rebuild procedures, tests comparing incremental and full results.
- **Consistency and concurrency risks:** Concurrent updates to the same state need atomic merge; a failed run may leave state half applied; reprocessing without idempotence double-counts.
- **Failure modes:** Drift between incremental state and full recompute; double counting after retry; missed updates after a gap; corrupted state without a rebuild path.
- **Alternatives:** Delta Processing selects and transfers only the changed records, while Incremental Processing folds those changes into an existing result; they are often used together. Dirty Checking decides which items need work. Precomputation (redundancy) computes a result ahead of demand and may refresh incrementally. Running the full job less often is simpler.
- **Implementation:** Persist state with a high-water mark (version, offset or timestamp); apply updates atomically and idempotently; keep a full rebuild path and schedule periodic reconciliation; handle late and corrected data explicitly.
- **Stack lookup:** Does the database, stream processor, build tool or framework already offer incremental or materialized updates, and how is it configured? Which version-specific limits (supported operations, refresh cost) apply?
- **Verification:** Compare rows or items processed per run and run time as total size grows (STRUCTURAL and MEASURED); compare incremental results with a full recompute on the same inputs; test retry, late data and failure mid-run.
- **Sources:** None — general principle; no decision-driving external claim.

## Delta Processing

- **Concept:** Identify, transfer and apply only the records or fields that changed since a known point, instead of whole datasets.
- **Inefficiency:** Full copies are loaded, sent or synchronized although a small share changed.
- **Signals:** Periodic full export or sync of a mostly unchanged dataset; whole objects sent when one field changed; transfer volume tracks dataset size, not change volume.
- **Preconditions:** Changes can be identified reliably (version, timestamp, change log, hash); deletions are detectable; consumers can apply a delta and know their base state; a full resync path exists.
- **Use when:** Change volume is small relative to the dataset and a trustworthy change marker is available.
- **Avoid when:** There is no reliable change marker; deletions are invisible to the marker; deltas are about as large as the full data; the consumer cannot guarantee it holds the expected base; clock skew makes timestamp markers unreliable.
- **Expected effect:** Data read, transferred and applied scales with the change volume; the cost of tracking changes and of resync paths is added.
- **Cost and complexity:** Change tracking, base-version management, delete handling, reconciliation and resync procedures.
- **Consistency and concurrency risks:** A missed or reordered delta leaves the consumer diverged without notice; concurrent writers can produce overlapping changes; timestamps near the cutoff can drop records.
- **Failure modes:** Lost deletes; deltas applied to the wrong base; gaps after downtime; clock skew skipping updates; silent drift with no periodic full check.
- **Alternatives:** Incremental Processing recomputes a result from changes, whereas Delta Processing is about moving and applying the changed data itself. Dirty Checking finds changed items inside one process. Selective Processing narrows by relevance, not by change. Compressing a full transfer is simpler when the data is small.
- **Implementation:** Mark changes with monotonic versions or log offsets rather than wall-clock times; include deletions as tombstones; apply deltas idempotently with a base-version check; overlap windows slightly and deduplicate; schedule periodic full reconciliation.
- **Stack lookup:** Does the database, replication, sync or API layer already provide change feeds, conditional requests or delta formats? How are change markers and retention configured? Which version-specific limits apply?
- **Verification:** Compare bytes and records transferred per run before and after (STRUCTURAL); run a full comparison between source and consumer after delta runs; test missed run, duplicated delta and delete handling.
- **Sources:** None — general principle; no decision-driving external claim.

## Dirty Checking

- **Concept:** Track or detect whether an item changed since it was last processed, and skip work for unchanged items.
- **Inefficiency:** Unchanged items are rewritten, recomputed or re-rendered on every cycle.
- **Signals:** Whole objects saved or redrawn though few fields changed; periodic jobs reprocessing everything; writes with identical content.
- **Preconditions:** A cheap and reliable change signal exists (flag, version, hash, field comparison); the check costs less than the work it saves; all mutation paths update the signal.
- **Use when:** Most items are unchanged between cycles and the unchanged work is expensive compared with detection.
- **Avoid when:** Detection costs about as much as the work; some mutation paths bypass the signal and a false negative would lose updates; items are mutated in place through shared references that the tracker cannot see; nearly everything changes each cycle.
- **Expected effect:** Work per cycle scales with the number of changed items; added cost is snapshots, hashes or flags per item and memory for tracking.
- **Cost and complexity:** Tracking state, snapshot memory, discipline around every mutation path.
- **Consistency and concurrency risks:** A change between the check and the action can be missed or applied twice; flags cleared before the work finishes lose updates when the work fails.
- **Failure modes:** Missed updates from untracked mutations; stale flag after partial failure; hash collisions; tracking overhead exceeding the saving on frequently changing data.
- **Alternatives:** Delta Processing and Incremental Processing work from a change source, whereas Dirty Checking compares or flags state in-process. Explicit change events from the writer avoid comparison entirely. Selective Processing filters by relevance, not by modification. Always writing is simpler when writes are cheap.
- **Implementation:** Clear the dirty marker only after the work succeeds; compare by version counter or content hash rather than reference identity when needed; route all mutations through one path that sets the signal; periodically process everything as a safety net.
- **Stack lookup:** Does the ORM, UI framework, cache or build tool already track changes, and how is it configured? Which mutation paths bypass it? Which version-specific behaviors affect its detection rules?
- **Verification:** Count items processed versus items changed per cycle (STRUCTURAL); compare cycle time and memory under the same change rate (MEASURED); test that every kind of mutation is detected and that failure does not clear the flag.
- **Sources:** None — general principle; no decision-driving external claim.

## Selective Processing

- **Concept:** Process only the subset of data, fields or partitions that matter for the current request, skipping the rest without effect.
- **Inefficiency:** The full set is processed although only a part is relevant.
- **Signals:** Filtering applied after heavy processing instead of before; all partitions or fields handled for a request needing a few; cold or archived data included in every run.
- **Preconditions:** The relevant subset can be identified cheaply before the main work; skipped items do not affect the result; selection criteria are stable and tested.
- **Use when:** The relevant fraction is small and selection can use an index, partition, flag or metadata.
- **Avoid when:** Selection costs about as much as processing; skipped items influence aggregate correctness; criteria change often or are poorly understood; an index kept for selection costs more than it saves.
- **Expected effect:** Work, data read and memory scale with the selected subset; selection structures add storage and maintenance cost.
- **Cost and complexity:** Selection criteria to maintain, indexes or partitions to keep current, tests for boundary cases.
- **Consistency and concurrency risks:** Selection metadata that lags behind data skips items that should have been processed; a subset chosen at one moment may be stale at processing time.
- **Failure modes:** Items missed due to wrong or stale criteria; filter applied after the costly step anyway; selection index out of date; edge-of-range items dropped.
- **Alternatives:** Pruning cuts branches within an exploration; Selective Processing narrows the input before work begins. Dirty Checking selects by change, Delta Processing by change source, and Selective Processing by relevance. Filtering at the data source or Projection (data-processing) is the usual first step.
- **Implementation:** Select as early as possible and at the source; express criteria explicitly and test boundaries; keep a path to process everything for verification; record how many items were selected and skipped.
- **Stack lookup:** Does the database, framework or pipeline already support filtering, projection, partitioning or predicate pushdown for this access path? Where is it configured, and which version-specific limits apply?
- **Verification:** Count items and bytes read and processed before and after (STRUCTURAL); compare execution time and memory under the same data (MEASURED); compare results with full processing on test data.
- **Sources:** None — general principle; no decision-driving external claim.

## Algorithm and Data Structure Selection

- **Concept:** Choose an algorithm and data structure whose cost grows slowly with input size for the actual access pattern.
- **Inefficiency:** Time or memory grows faster than the input because of a poorly matched algorithm or structure.
- **Signals:** Nested loops over large collections; repeated linear scans for lookup or membership; repeated sorting of the same data; memory held in a structure with per-item overhead far above the need.
- **Preconditions:** Input size and access pattern are known or measured; the location is a confirmed hot spot; required semantics (ordering, stability, uniqueness, precision) are written down.
- **Use when:** The input is large or will grow, the current cost grows super-linearly, and a standard structure matches the access pattern.
- **Avoid when:** The input is small and stays small, where the simple version is clearer and often as fast; the choice changes ordering, stability, tie-breaking or numerical results that callers rely on; the code is not on the hot path; a custom structure replaces a tested standard one.
- **Expected effect:** Time or memory falls according to the change in growth rate, and the benefit appears as input size grows; for small inputs constant factors can dominate and the result may be slower.
- **Cost and complexity:** More specialized structures, extra memory for indexes or hash tables, maintenance of invariants; custom algorithms need extensive tests.
- **Consistency and concurrency risks:** Changing iteration order can alter visible results; concurrent use requires a structure designed for it; a structure that is rebuilt or updated in place can be read in an inconsistent state.
- **Failure modes:** Worse performance at actual sizes; broken ordering or stability assumptions; hash-based structures degrading with poor keys; memory growth from auxiliary indexes.
- **Alternatives:** Removing the work (Early Exit, Pruning, Selective Processing) comes before choosing a faster way to do it. Caching (redundancy) avoids repeated computation, and Parallel Processing (execution) adds cores to a slow algorithm rather than fixing it. Keeping the simple version for small inputs is a valid decision.
- **Implementation:** State the semantics to preserve; replace scans with keyed lookup, repeated sorts with one sort or ordered structure, and nested loops with joins by key where the access pattern justifies it; test equivalence against the original on randomized inputs; keep the simple variant selectable for small inputs when thresholds are measured.
- **Stack lookup:** Does the standard library or framework already provide a suitable structure or algorithm and what are its documented complexity and ordering guarantees for the project's version? Is the existing code deliberately using the current structure for ordering or stability?
- **Verification:** Compare execution time and memory across several input sizes, including small ones (MEASURED); count comparisons or operations as size grows (STRUCTURAL); confirm identical results, including ordering and ties, with randomized equivalence tests.
- **Sources:** None — general principle; no decision-driving external claim.
