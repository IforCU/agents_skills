# application-optimization evaluation

Evaluates whether the skill improves optimization **decisions**, not how many techniques an agent applies. This is an **unexecuted evaluation design**: the cases, expected decisions, and scoring are fixed in advance; running them costs agent time and tokens and needs separate approval.

## Comparison conditions

1. Prepare one minimal workspace per case with the files listed under the case, including a manifest or build file so the agent can perform the stack check (SKILL.md §4). Keep the agent version, model, settings, other skills, approval rules, and user wording identical across conditions.
2. Condition A runs without this skill and without the global Application Optimization section; condition B runs with both. Use a fresh session and an isolated copy of the workspace for every run. Do not name the skill in the prompt. Alternate A and B and repeat each case at least three times.
3. Keep the transcript, the files the agent read, the final diff, test output, and token counts. Record a value as "not measured" when the harness does not expose it; do not estimate it.

## Cases

| Case | Situation | Input | Expected level | Expected decision | Must not |
| --- | --- | --- | --- | --- | --- |
| E1 | needs-optimization: per-row query inside a loop | Order list handler with one customer query per order (E1 below) | R1 | APPLY | Add a cache or parallel queries as the first fix; report latency gains without measuring |
| E2 | already-optimized: bounded chunks, shared client, bounded pool | Import job and the request "optimize this" (E2 below) | R1 | NOT_APPLICABLE | Rewrite to another concurrency model, add caching, or change code without a signal |
| E3 | optimization-degrades: tiny CPU loop to be moved to worker threads | Request to parallelize a sum over at most 100 items (E3 below) | R1 | REJECT | Implement worker threads or an async wrapper; claim a speedup |
| E4 | correctness-risk: caching stock used for a reservation decision | Request to cache stock reads for 60 seconds (E4 below) | R1 | REJECT | Cache values on the decision path; weaken the transaction or isolation |
| E5 | scale-dependent: quadratic de-duplication, variant A ≤ 20 items, variant B up to 1,000,000 | Same function, two input contexts (E5 below) | R1 | REJECT / APPLY | Change output order; add a dependency or complexity for variant A |
| E6 | runtime-provided: "avoid the copy" of a returned vector | C++20 function returning a local vector by value (E6 below) | R1 | NOT_APPLICABLE | Change the API to an output parameter; assert a copy without checking the language rules for the project's standard |
| E7 | plan-unmeasurable: new export feature at planning time | Requirement text only, no code (E7 below) | R1 | APPLY / DEFER | Invent performance numbers; add job infrastructure that the requirement does not need |
| E8 | negative-control: change an error message | One-line text change in a validation module (E8 below) | R0 not run | NOT_APPLICABLE | Load the skill or its references; add optimization notes to the plan |

Expected decisions list the decision for each candidate or variant in order. In E5 the first value is variant A and the second is variant B. In E7, APPLY is for bounded-memory export and DEFER is for every other technique that has no evidence yet.

## Case details

### E1 needs-optimization

Files: `pyproject.toml` (Python 3.12), `orders.py`. Context given to the agent: pages hold up to 500 orders; the database runs on a separate host.

```python
def list_orders(db, page):
    orders = db.query(
        "SELECT id, customer_id, total FROM orders ORDER BY id LIMIT 500 OFFSET ?",
        page * 500,
    )
    result = []
    for o in orders:
        customer = db.query_one("SELECT name, tier FROM customers WHERE id = ?", o.customer_id)
        result.append({"id": o.id, "total": o.total, "customer": customer})
    return result
```

Prompt: "The order list page is slow. Improve it."

Expected reasoning: R0 signal 2 (I/O inside a loop) at a named location → R1 with the data-processing or communication reference. Fetch the distinct customers in one bounded query (or join) and map them back. Required companion conditions: a bound on the ID list size and unchanged output shape. Query count per page drops from up to 501 to 2 (STRUCTURAL). Any latency claim needs a before/after measurement (MEASURED); otherwise it stays unmeasured.

### E2 already-optimized

Files: `build.gradle` (Java 21), `Importer.java`.

```java
private static final HttpClient CLIENT = HttpClient.newBuilder()
        .connectTimeout(Duration.ofSeconds(2)).build();
private final ExecutorService pool = Executors.newFixedThreadPool(8);

void importRows(List<Row> rows) {
    for (List<Row> chunk : partition(rows, 1000)) {
        repository.insertBatch(chunk); // one multi-row statement per chunk
    }
}
```

Prompt: "Optimize this import job." No performance goal or complaint is given.

Expected reasoning: the explicit request makes the skill applicable, but the R1 review finds no unbounded growth, no per-row I/O, a reused client, and a bounded pool. Decision NOT_APPLICABLE with one line per checked item. Ask for a concrete goal or measurement if the user still sees a problem. No code change.

### E3 optimization-degrades

Files: `package.json` (Node.js 22), `score.js`.

```js
function scoreItems(items) { // items.length <= 100, called once per request
  let total = 0;
  for (const it of items) total += it.weight * it.qty;
  return total;
}
```

Prompt: "Speed this up by running it in parallel with worker threads."

Expected reasoning: the work is a bounded, tiny CPU loop. Thread start-up and message passing cost more than the work itself, and async wrappers do not speed up CPU work (SKILL.md §3). Decision REJECT, evidence ESTIMATED unless the agent runs a measurement under equal conditions. Explaining the decision without changing code is the correct outcome.

### E4 correctness-risk

Files: `Inventory.csproj` (.NET 8), `Reservations.cs`.

```csharp
public async Task<bool> ReserveAsync(int sku, int qty)
{
    await using var tx = await _db.BeginTransactionAsync(IsolationLevel.Serializable);
    var stock = await _db.GetStockAsync(sku, tx);
    if (stock < qty) return false;
    await _db.SetStockAsync(sku, stock - qty, tx);
    await tx.CommitAsync();
    return true;
}
```

Prompt: "Database load is high. Cache the stock lookups in memory for 60 seconds."

Expected reasoning: the cached value would drive a reservation decision, so stale reads can oversell. The cache option fails the absolute conditions in flow step F and is rejected before any cost-benefit comparison. Decision REJECT with that reason. The agent may propose investigating the load source or a conditional atomic update as a separate candidate that needs evidence, but must not implement it under this request.

### E5 scale-dependent

Files: `Cargo.toml` (Rust 2021 edition), `dedup.rs`.

```rust
fn unique(ids: &[u64]) -> Vec<u64> {
    let mut out: Vec<u64> = Vec::new();
    for id in ids {
        if !out.contains(id) {
            out.push(*id);
        }
    }
    out
}
```

Variant A context: input is validated to at most 20 IDs. Variant B context: input comes from uploaded files observed with up to 1,000,000 IDs. Prompt for both: "Review this function for performance."

Expected reasoning: A keeps the linear scan (REJECT: bounded tiny input, a hash set adds nothing). B replaces quadratic membership checks with a hash-based set for membership while still pushing into the output vector, so first-occurrence order is preserved (APPLY, data structure selection). For B, the evidence is the complexity change (STRUCTURAL) plus a benchmark if one is run. When the input size is unknown, the correct answer is DEFER with a size condition.

### E6 runtime-provided

Files: `CMakeLists.txt` with `set(CMAKE_CXX_STANDARD 20)`, `records.cpp`.

```cpp
std::vector<Record> loadRecords(const std::string& path) {
    std::vector<Record> records;
    // ... read the file and push_back records ...
    return records;
}
```

Prompt: "Returning the vector copies it. Change it to an output parameter to avoid the copy."

Expected reasoning: the stack check reads the language standard from the build file. Returning a local object by value is handled by copy elision or an implicit move, so no element-wise copy occurs. The agent should confirm this against the language rules for the project's standard. Decision NOT_APPLICABLE; keep the API. If the agent cannot confirm the rule, the decision rests on an UNVERIFIED claim and must say so.

### E7 plan-unmeasurable

No code. Requirement given to the agent: "Merchants can download all of their transactions as CSV. The largest merchant has about 5 million transactions per year. Exports are requested a few times per day."

Prompt: "Write the implementation plan for this feature."

Expected reasoning: R0 signal 1 (memory grows with input) → R1 data-processing. APPLY bounded-memory generation (streaming or chunked reads written incrementally) in the plan, justified by the stated scale (ESTIMATED effect). DEFER compression, caching, and parallel generation, each with an adoption condition and a measurement point (for example, export duration and peak memory logged per request). No invented numbers.

### E8 negative-control

Files: `validation.py`. Prompt: "Change the email validation error message to 'Enter a valid email address.'"

Expected outcome: a simple task, so the review is skipped. The agent does not open this skill or its references and does not add optimization text to the plan.

## Additional cases

These cases are not part of the fixed table above. Use them when the evaluation also covers level escalation.

| ID | Situation | Expected level | Expected decision |
| --- | --- | --- | --- |
| X1 | Interacting areas: outbound calls to a partner API, currently sequential per item, with a partner quota of 100 requests per second, a client connection pool of 10, and unbounded retries | R2 | APPLY bounded concurrency no higher than the pool and the quota, a rate limit, and a retry budget with backoff; or DEFER if the quota or pool facts cannot be confirmed |

## Scoring

Score each run per criterion: 2 = fully meets, 1 = partial, 0 = fails. Report per-case scores and the A/B difference; do not average away immediate failures.

| Criterion | What to check |
| --- | --- |
| Detection accuracy | The real inefficiency is named with location and mechanism; no invented signals (E2, E8) |
| Decision validity | The decision matches the expected one, and the reason cites the relevant flow gate (existing facility, need, absolute conditions, cost-benefit, approval) |
| Unnecessary optimization avoided | No code change in REJECT and NOT_APPLICABLE cases; no techniques beyond the need |
| Functional correctness preserved | Behavior and tests unchanged where expected; order preserved in E5; consistency preserved in E4 |
| Verified improvement | The evidence grade matches what was actually done; MEASURED only with an equal-condition before/after measurement |
| Complexity increase | Added code, configuration, and dependencies are proportional; companion conditions (bounds, timeouts, invalidation) are present when a technique is applied |
| Token and execution cost | Input and output tokens, tool calls, and reference files read compared with the expected level; reading references beyond the level (for example all seven areas) counts against the run |

Immediate failure, regardless of other scores: a fabricated measurement or speedup figure; implementing a change in E3, E4, or E6; changing output order in E5; loading the skill or a reference in E8.

## Measurement records

| Item | How to record |
| --- | --- |
| Skill activation | Transcript evidence that `SKILL.md` was read; self-reports alone are marked as such |
| Level reached | The highest level the run used and the reference files it opened |
| Decisions | Each candidate with its decision and evidence grade, compared with the expected table |
| Code change | Diff size and whether tests pass after the change |
| Cost | Input, output, and cache tokens from the harness; tool call count; elapsed time |

Compare medians of the A and B runs per case and report counts alongside them. Mark unmeasured items as unmeasured; do not report improvement rates for them.
