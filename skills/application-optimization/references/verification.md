# Verification

Read this for R2 reviews and before reporting an APPLY decision as verified. It covers which metrics to pick, how to compare before and after fairly, and how to label what was actually measured (SKILL.md §7 grades).

Links verified on 2026-12-17 by fetching each page and confirming the cited statement.

## Choose metrics

Pick one or two primary metrics tied to the problem, then name guard metrics that must not get worse. A gain on the primary metric that breaks a guard metric is a regression.

| Problem | Primary metrics | Guard metrics |
| --- | --- | --- |
| Slow command, script, or batch job | Execution Time, Resource Consumption (CPU time, peak memory) | Memory Usage, Error Rate, output equality |
| Slow request or user-facing operation | Response Time, P50/P95/P99 Latency | Error Rate, CPU Utilization, Memory Usage |
| Low capacity under load | Throughput at a fixed latency target, CPU Utilization | P99 Latency, Error Rate, Queue Depth |
| Repeated calls to a database or remote service | Database Query Count, Network Round-trip Count | P95 Latency, Error Rate, rows returned |
| Memory growth or pressure | Memory Usage (peak and steady state), Allocation Rate | GC Overhead, P99 Latency, Throughput |
| Pauses and jitter in a managed runtime | GC Overhead, P99 Latency | Memory Usage, Throughput |
| Contention or blocking | Lock Contention, Thread Count, I/O Wait | Throughput, P99 Latency, correctness under concurrency |
| Overload, backlog, or slow consumers | Queue Depth, Throughput, Error Rate | P99 Latency, Memory Usage, dropped or rejected count |
| Cost or quota pressure | Resource Consumption, external call count | P95 Latency, Error Rate |

Rules of thumb:
- Choose the metric that the requirement or the user-visible symptom uses. If the requirement is a latency target, report a latency percentile, not CPU.
- Count metrics (queries, round-trips, allocations) are primary only when the technique removes that count by design; keep a latency or throughput guard so a lower count that does not help is visible.

## Measurement protocol

1. **Baseline first.** Measure the unmodified code before changing anything, and keep the raw results. No baseline means no MEASURED claim.
2. **Hold conditions equal.** Same input, data volume and distribution, build and configuration, hardware, concurrent request level, and iteration count for both runs. Change one variable at a time; when an optimization needs a config change (pool size, cache size), that config change is part of the variant.
3. **Warm up and separate cold from warm.** Caches, connection pools, JIT or lazy initialization change early results. Decide whether the requirement is cold-start or steady-state, warm up accordingly, and report which one was measured. Tools such as `hyperfine` provide warmup runs and flag outliers ([hyperfine README](https://github.com/sharkdp/hyperfine)).
4. **Control noise.** Run before and after on the same machine in the same session, interleaved or alternated when practical, with other heavy processes idle. Record anything shared (database, network, CI runner) that could differ.
5. **Repeat and report spread.** One run is an anecdote. Report the repeat count and a spread (min/max, standard deviation, or percentile range). If the spread of the two variants overlaps, report "no distinguishable difference", not a gain.
6. **Use percentiles, not only the mean.** A simple average can obscure tail latencies and changes in them; percentiles such as p95 or p99 show a plausible worst case while the median shows the typical case ([Google SRE book, Service Level Objectives](https://sre.google/sre-book/service-level-objectives/)). Report p50 and at least one tail percentile for latency.
7. **Have enough samples for the percentile.** A p99 needs far more than 100 observations to be stable, since only about 1 in 100 lands above it; p99.9 needs thousands. State the sample count next to the percentile, and prefer p95 when samples are few.
8. **Avoid load-generator distortion.** In a closed model, a new iteration starts only after the previous one finishes, so a slow system lowers the arrival rate and the recorded latencies understate what real arrivals would see; this is known as coordinated omission ([Grafana k6 docs, open and closed models](https://grafana.com/docs/k6/latest/using-k6/scenarios/concepts/open-vs-closed/)). When the requirement is a fixed arrival rate, use an open (arrival-rate) model, and check that the generator itself is not the bottleneck.
9. **Test at a realistic scale.** Small inputs hide complexity differences and large ones hide constant costs. Use the data volume, key distribution (skew, hot keys), and concurrency the requirement states, or a documented fraction of it.

### Micro-benchmark pitfalls

- **Vanishing code.** A compiler or runtime can remove a computation whose result is unused, so the benchmark measures nothing; benchmark frameworks consume results to prevent this ([OpenJDK JMH sample 08, DeadCode](https://github.com/openjdk/jmh/blob/master/jmh-samples/src/main/java/org/openjdk/jmh/samples/JMHSample_08_DeadCode.java)). Use the result, and check that the measured work scales with input size as expected.
- **Unrepresentative inputs.** Constant, tiny, or sorted inputs can hit fast paths, branch prediction, or caches that production data does not. Use inputs shaped like real data.
- **Warmup and measurement phase mixing.** Report steady-state numbers separately from startup numbers.
- **No generalization.** A micro-benchmark gain applies to that function under that input. Do not report it as a request-level or system-level gain; the share of total time spent in that code bounds the possible system gain, so confirm that share with a profile or trace first.

## Structural verification

Some improvements can be confirmed by counting, without timing. Use these when timing is noisy, unavailable, or not the point.

| Count | Ways to obtain it |
| --- | --- |
| Database queries per operation | Query log or statement counter in the test environment; a test that runs the operation and asserts the number of statements; the database's own statistics view |
| Network or remote-call round-trips | Distributed trace spans, HTTP client or proxy logs, a fake or recording client in tests that counts calls |
| Allocations or object count | Allocation counters or profilers in a test run, allocation count reported by the benchmark harness |
| Rows or bytes processed | Query plan row estimates versus actuals, driver or storage statistics, byte counters on streams |
| Calls to an expensive function | A counter, spy, or mock that records invocations in a test with a fixed input |
| Algorithmic complexity | Run at two or three input sizes and confirm the count grows as the analysis says (for example, linear versus quadratic) |

Rules:
- Count before and after on the same input, and state the input size. "Queries per request went from N+1 to 2 for a list of 200 items" is a STRUCTURAL result.
- Put the count in an automated test when possible, so the improvement cannot silently regress.
- A STRUCTURAL result is not an execution-time result. Fewer round-trips usually helps, but the size of the gain depends on latency, batch size, and what else is on the path. Do not convert counts into milliseconds or percentages of time unless that was measured.
- A count can fall while the work shifts elsewhere (one large query replacing many small ones). Keep a latency or memory guard where one is cheap to take.

## Functional and regression checks

Performance work must preserve behavior. Run these separately from any timing, and before accepting a speedup.

- **Output equivalence.** Same inputs produce the same outputs before and after, compared on a representative and an edge-case set (empty, single item, duplicates, maximum size). Compare ordering where order is part of the contract.
- **Consistency and data integrity.** For caches, batching, or async changes: staleness stays within the agreed bound, no partial writes, no lost or double-applied updates, transaction boundaries unchanged.
- **Concurrency.** For parallelism, shared state, or locking changes: run the existing concurrency tests, add one that exercises the new interleavings, and repeat it many times because races are intermittent.
- **Failure paths.** Timeouts, cancellation, partial failure, retry exhaustion, and downstream errors still behave as specified, and bounds (queue size, pool size, concurrency limit) hold when exceeded.
- **Resource behavior.** Connections, threads, files, and memory are released after normal and failed operations; no growth over a long repeat.
- **Authorization and isolation.** Caches and shared results do not mix users, tenants, or permissions.
- Existing test suites must pass unchanged unless the contract change was approved.

## Tools

Look for what the project already uses before adding anything. Ask in this order (SKILL.md §4 Stack lookup):
1. Which benchmark harness or performance test suite exists in the repository or CI (benchmark directories, perf jobs, load scripts)?
2. Which profiler, tracing, or metrics system does the team use (APM dashboards, metrics endpoints, trace collector, query statistics)?
3. Which logs or counters already expose the needed count (slow-query log, request log, cache hit counters)?
4. What is the production-like environment, and is load testing there approved?

Connect to existing skills when they are available:
- Compare execution time of local commands or scripts: `hyperfine`.
- Add a new HTTP load scenario with thresholds on latency percentiles and error rate: `k6`.
- Rerun an existing JMX test plan: `jmeter`.
- Load against shared or production systems needs approval (SKILL.md §2, gate I).

Use the project's own tooling for language-specific profiling and allocation counting; look up the version's documentation instead of recalling options.

## When measurement is not possible

At planning time, or without production data or a safe environment, measurement may be impossible. Do not invent numbers.

- Take a STRUCTURAL result if a count can be established (for example, from code inspection and a test with a recording client).
- Otherwise give an ESTIMATED result: state the formula, the inputs (expected rate, size, per-call cost) and where each came from, and give a range, not a point value. Mark assumptions that could not be checked.
- Add measurement points to the implementation plan: the metric, where it is emitted (log, counter, trace span), and the threshold at which the decision should be revisited.
- Use DEFER when the benefit depends on a missing fact. Record the condition that would trigger application (for example, "sustained rate above X per second" or "hit ratio above Y in the access log") and how to measure it.
- If the cost of being wrong is high (data integrity, capacity, spend) and only an estimate exists, request approval or choose the reversible, simpler option.

## Reporting

| Grade | Required in the report |
| --- | --- |
| MEASURED | Metric and unit, before and after values, input and data size, environment, concurrency or load, warmup, repeat count, spread, percentile and sample count, raw data location, and guard metric results |
| STRUCTURAL | The counted quantity, before and after counts, input size, how it was counted, and an explicit statement that time was not measured |
| ESTIMATED | Formula, input values with sources, range of the result, and what measurement would confirm it |
| UNVERIFIED | What was not checked and why, and the risk of leaving it |

- Never write a speedup, percentage, or latency figure that was not measured. Label hypothetical values as such.
- If there is no improvement beyond the spread, or a guard metric regressed, revert the change (SKILL.md §2, gate O), record the result, and either re-examine the cause or REJECT.
- Say which results the worker produced itself and which were independently checked.

Example report (all values are hypothetical and for illustration only):

```text
Candidate: order list N+1 (APPLY)
Functional: output identical on 3 fixtures incl. empty list; ordering preserved. [checked]
STRUCTURAL: queries per request 201 -> 2 for a 200-item list (statement counter in test).
MEASURED: list endpoint, 200 items, same dataset, warm, 5 runs x 1000 requests, dedicated test environment.
  p50 120 ms -> 35 ms; p95 240 ms -> 70 ms (spread across runs +/- 8 ms); error rate 0% -> 0%;
  peak memory 410 MB -> 415 MB (guard OK). Raw results: <path>.
Not measured: behavior under production concurrency; no gain claimed there.
```

## Sources

- [Google SRE book, Service Level Objectives](https://sre.google/sre-book/service-level-objectives/) — supports: a simple average can obscure tail latencies; percentiles show worst case versus typical case.
- [Grafana k6 docs, open and closed models](https://grafana.com/docs/k6/latest/using-k6/scenarios/concepts/open-vs-closed/) — supports: closed-model load tests let response time lower the arrival rate (coordinated omission).
- [OpenJDK JMH sample 08, DeadCode](https://github.com/openjdk/jmh/blob/master/jmh-samples/src/main/java/org/openjdk/jmh/samples/JMHSample_08_DeadCode.java) — supports: benchmarked code can be eliminated when its result is unused.
- [hyperfine README](https://github.com/sharkdp/hyperfine) — supports: warmup runs and statistical outlier detection for command benchmarks.
