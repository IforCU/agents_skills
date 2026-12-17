# Redundancy Optimization

Read the decision table first and open only the sections of candidate techniques. Implementation guidance is language-neutral; confirm the project's stack with each card's Stack lookup (SKILL.md §4).

Links verified on 2026-12-17 by fetching each page and confirming the cited statement.

## Decision table

| Technique | Signals | Preconditions | Avoid when | Try first |
| --- | --- | --- | --- | --- |
| [Caching](#caching) | Same key read repeatedly across requests; read-heavy, rarely changing data; slow or costly backend | Staleness tolerance defined; invalidation or expiry possible; key includes all scope inputs | Low hit ratio; data must always be fresh; results depend on user or permission | Remove the redundant call; fix the query or index; use an existing HTTP or framework cache |
| [Memoization](#memoization) | Pure function called repeatedly with the same arguments inside one process or request | Deterministic, side-effect-free; arguments hashable or comparable; bounded input space | Impure or time-dependent function; unbounded distinct arguments; cheap function | Hoist the call out of the loop; compute once and pass the value |
| [Deduplication](#deduplication) | Same record or message processed more than once; duplicate rows or events at ingest | Stable identity for an item; duplicate window known; a store to remember seen identities | No reliable identity; duplicates are legitimate (repeated purchases); window unbounded | Fix the producer or upstream retry; add a unique constraint |
| [Singleflight](#singleflight) | Hot key with many concurrent misses; identical in-flight calls from one process | Calls are identical and read-only; callers accept one shared result or error | Callers need distinct results or credentials; calls are not safe to share; no timeout available | Cache with soft expiry or early refresh; reduce miss rate |
| [Request Coalescing](#request-coalescing) | Many clients ask a shared edge or proxy for the same uncached resource at the same time | A shared tier sees all duplicates; responses are shareable across clients | Per-user or private responses; long-running upstream blocking all waiters; no wait timeout | Serve stale while refreshing; warm the cache ahead of traffic |
| [Precomputation](#precomputation) | Expensive result needed on read path but inputs change rarely or on a schedule | Inputs and refresh trigger known; acceptable staleness; storage for results | Inputs change faster than refresh; most results never read; strict freshness | Compute lazily and cache; add an index or incremental update |
| [Result Reuse](#result-reuse) | Output of one step recomputed by another step in the same flow or batch | Same inputs and semantics in both steps; reusable lifetime is clear | Steps differ in input, precision or scope; reuse crosses a transaction or permission boundary | Pass the value explicitly; restructure the flow |
| [Idempotency-based Duplicate Prevention](#idempotency-based-duplicate-prevention) | Retries or double submits repeat a side-effecting operation; at-least-once delivery | Client-supplied or derived operation key; durable atomic record of key and effect | No way to store keys durably; key lifetime shorter than retry horizon; reads only | Make the operation naturally idempotent (upsert, set-state); remove needless retries |

## Caching

- **Concept:** Store a computed or fetched result under a key and serve later requests from the stored copy until it expires or is invalidated.
- **Inefficiency:** The same expensive read or computation is repeated for different requests.
- **Signals:** Same key fetched repeatedly across requests; read-to-write ratio is high; backend call count scales with request count for mostly unchanged data.
- **Preconditions:** A staleness bound is agreed; an expiry or invalidation path exists; the key contains every input that changes the result (tenant, user, permission, locale, version).
- **Use when:** Hit ratio is expected to be high, the backend is the bottleneck, and bounded staleness is acceptable.
- **Avoid when:** Most requests miss, so lookup and fill overhead can exceed the benefit ([Azure Cache-Aside](https://learn.microsoft.com/en-us/azure/architecture/patterns/cache-aside)). Also avoid when data must be strictly fresh or when responses depend on credentials and the key cannot capture them; a shared HTTP cache must not reuse a response to an authorized request unless the response explicitly allows it ([RFC 9111 §3.5](https://www.rfc-editor.org/rfc/rfc9111.txt)).
- **Expected effect:** Fewer backend calls and lower read latency for hits, to the degree hit ratio is high; cost shifts to memory and cache infrastructure.
- **Cost and complexity:** Memory or cache-tier cost, key design, invalidation logic, a second read path to test and operate.
- **Consistency and concurrency risks:** Cache-aside does not guarantee consistency between store and cache, and stale reads remain possible between a write and the next repopulation ([Azure Cache-Aside](https://learn.microsoft.com/en-us/azure/architecture/patterns/cache-aside)). Many concurrent misses on one key can overload the backend ([AWS Builders' Library](https://aws.amazon.com/builders-library/caching-challenges-and-strategies/)). Response timing can leak whether another tenant requested a key (same source).
- **Failure modes:** Caching error results and replaying them; a cold or flushed cache pushing full load onto the backend (modal behavior, [AWS Builders' Library](https://aws.amazon.com/builders-library/caching-challenges-and-strategies/)); unbounded growth; keys that mix users or permissions.
- **Alternatives:** Memoization is the in-process, function-level form for pure computations. Result Reuse is a within-flow handoff with no key or expiry. Precomputation fills results before demand instead of on miss. Singleflight and Request Coalescing reduce concurrent misses and complement a cache.
- **Implementation:** Define key (all scope inputs), freshness bound, size cap with an eviction policy, and an invalidation path. Fill on miss; add jitter to expiry; keep error entries out or give them a short separate lifetime; guard concurrent fills; expose hit and miss counters. Prefer protocol-level HTTP caching where the response is shareable.
- **Stack lookup:** Does the framework, ORM, HTTP client, or gateway already provide caching, and is it enabled by default for the project's version? Where is it configured (TTL, size, key)? Which version-specific defaults or limits change the decision?
- **Verification:** Same-conditions before and after: hit ratio, backend call count (STRUCTURAL), p95/p99 latency (MEASURED), memory usage, error rate; test that stale data after a write stays within the agreed bound and that users never see each other's entries.
- **Sources:** [Azure Cache-Aside pattern](https://learn.microsoft.com/en-us/azure/architecture/patterns/cache-aside) — supports: low-hit-ratio overhead, no consistency guarantee, staleness after writes; [AWS Builders' Library: Caching challenges and strategies](https://aws.amazon.com/builders-library/caching-challenges-and-strategies/) — supports: modal behavior, negative cache with distinct lifetime, timing side channel, thundering herd; [RFC 9111 HTTP Caching](https://www.rfc-editor.org/rfc/rfc9111.txt) — supports: shared cache and Authorization rule.

## Memoization

- **Concept:** Remember the return value of a deterministic function for given arguments and return it on repeat calls.
- **Inefficiency:** The same pure computation runs again with identical inputs within one process or request.
- **Signals:** Same arguments evaluated repeatedly in a loop, recursion with overlapping subproblems, or several callers per request computing the same derived value.
- **Preconditions:** The function is deterministic and has no side effects; arguments can be compared cheaply; the set of distinct arguments is bounded or evictable.
- **Use when:** The computation is costly relative to a lookup and repeats are frequent within the memo's lifetime.
- **Avoid when:** The function reads time, randomness, mutable state, or the environment; distinct arguments are effectively unbounded; the computation is cheaper than the lookup; the memo would be shared across users with different permissions.
- **Expected effect:** Fewer evaluations of the function for repeated arguments; CPU time falls when repeats dominate, memory use rises with stored entries.
- **Cost and complexity:** Memory for entries, key construction cost, scope and lifetime decisions, hidden coupling to argument identity.
- **Consistency and concurrency risks:** A memo that outlives a change in underlying inputs returns stale values; shared memos across threads need safe access and may compute the same entry twice.
- **Failure modes:** Unbounded growth leaks memory; mutable returned values modified by one caller corrupt later callers; exceptions or error results stored as valid values.
- **Alternatives:** Caching is the cross-request, keyed, expiring form (use it when sharing across requests or processes). Result Reuse needs no key because the value is passed within a known flow. Precomputation computes before demand. Hoisting a call out of a loop is simpler than any of them.
- **Implementation:** Scope the memo to the shortest sufficient lifetime (call, request, batch). Key by all inputs; cap size with eviction; store only successful results; return immutable or copied values.
- **Stack lookup:** Does the language, framework, or a library already offer a per-request or function-level memo? Is the function actually pure in this codebase? Which version-specific behavior (thread safety, key equality) matters?
- **Verification:** Count function evaluations per input set before and after (STRUCTURAL); compare CPU time under the same input (MEASURED); check memory growth with representative argument variety; add a test that results equal the unmemoized version.
- **Sources:** None — general principle; no decision-driving external claim.

## Deduplication

- **Concept:** Detect items already seen, by identity, and drop or merge them so each is handled once.
- **Inefficiency:** Duplicate records, messages, or events cause repeated processing and storage.
- **Signals:** At-least-once queues delivering repeats; repeated rows in ingestion; the same event emitted by multiple sources; downstream work scales with duplicates.
- **Preconditions:** A stable identity (natural or derived) distinguishes duplicates from legitimate repeats; a defined window or store for seen identities exists.
- **Use when:** Duplicates are common, processing is costly or non-idempotent, and identity is reliable.
- **Avoid when:** Identity is ambiguous so distinct items would be dropped; repeats are legitimate business events; the window needed is unbounded and the seen-set cannot be bounded. Queue-side deduplication only covers a limited interval (for example, a 5-minute interval for one managed FIFO queue service, [AWS SQS](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/FIFO-queues-exactly-once-processing.html)), and standard queues may deliver a message more than once, so consumers must tolerate repeats ([AWS SQS](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/standard-queues-at-least-once-delivery.html)).
- **Expected effect:** Less duplicate processing and storage proportional to the duplicate rate; no effect on latency of unique items.
- **Cost and complexity:** A seen-set store, identity design, cleanup of old entries, and a decision on what to do with a detected duplicate.
- **Consistency and concurrency risks:** Check-then-act races let two workers both pass the check; a seen-set that is not atomic with the effect loses or doubles work.
- **Failure modes:** Seen-set growth; identity collisions dropping valid items; duplicates arriving after the window expires; a crash between recording and processing losing an item.
- **Alternatives:** Idempotency-based Duplicate Prevention makes repeated execution of an operation harmless via a client-supplied key and stored outcome, whereas deduplication discards repeated items by identity before processing; use deduplication for data streams and idempotency for retried commands. A unique constraint in the store is the simplest form. Caching reuses results rather than dropping items.
- **Implementation:** Define identity and window; record identity atomically with the effect (unique constraint or conditional write); expire entries after the window; log or count dropped duplicates; keep an explicit policy for late duplicates.
- **Stack lookup:** Does the queue, broker, database, or ingestion framework already deduplicate, and what are its window and scope for the project's version? Where is identity defined? Which defaults change the decision?
- **Verification:** Compare duplicate processing count and downstream write count before and after (STRUCTURAL); inject known duplicates and verify exactly one effect; check seen-set size over time and false-drop rate.
- **Sources:** [Amazon SQS FIFO exactly-once processing](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/FIFO-queues-exactly-once-processing.html) — supports: limited deduplication interval; [Amazon SQS standard queues at-least-once delivery](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/standard-queues-at-least-once-delivery.html) — supports: messages can be delivered more than once.

## Singleflight

- **Concept:** Within one process, let the first of several identical in-flight calls run and make the others wait for and share its result.
- **Inefficiency:** Concurrent identical calls each hit the backend, multiplying load on a hot key.
- **Signals:** Hot key with many concurrent misses; backend call count spikes after expiry or restart; identical read calls overlapping in time from one service instance.
- **Preconditions:** Calls are identical and read-only; sharing one result or error among callers is acceptable; a per-call timeout and cancellation policy exist.
- **Use when:** Concurrent duplicates are observed or expected on a miss path and the backend cost per call is high.
- **Avoid when:** Callers need different credentials, scopes, or results; calls have side effects; one slow leader would block every waiter without a timeout; a failed leader call would fail all waiters when they could retry independently.
- **Expected effect:** During overlap, backend calls per distinct key fall toward one per process; has no effect when calls do not overlap.
- **Cost and complexity:** In-flight table, key discipline, error-sharing and cancellation semantics, harder debugging of shared failures.
- **Consistency and concurrency risks:** All waiters see the same value, which may be slightly older than a fresh call would return; a leader's cancellation or timeout can wrongly cancel waiters. Many concurrent misses on one key are a known overload cause ([AWS Builders' Library](https://aws.amazon.com/builders-library/caching-challenges-and-strategies/)).
- **Failure modes:** Slow leader stalls all waiters; shared error amplified to every caller; key too coarse merges distinct requests; each process still sends one call, so a fleet sends N.
- **Alternatives:** Request Coalescing is the same idea at a shared tier (proxy, gateway, cache) and covers all instances, while Singleflight covers one process. Caching avoids repeat calls over time, not only overlapping ones. Soft expiry with background refresh prevents the synchronized miss.
- **Implementation:** Key in-flight work by request identity including scope; run the call once; give each waiter its own deadline and ability to give up; do not share across scopes; remove the entry on completion; optionally let waiters retry on leader failure.
- **Stack lookup:** Does the cache library, data loader, or HTTP stack already collapse concurrent identical calls, and is it enabled? Where would the in-flight table live? Which version-specific limits (cancellation, error propagation) apply?
- **Verification:** Load test with many concurrent identical requests: count backend calls per key (STRUCTURAL), compare p99 latency and backend error rate under the same load (MEASURED); test leader failure and timeout paths.
- **Sources:** [AWS Builders' Library: Caching challenges and strategies](https://aws.amazon.com/builders-library/caching-challenges-and-strategies/) — supports: many clients needing the same uncached resource at the same time can overload the backend.

## Request Coalescing

- **Concept:** A shared tier merges many simultaneous requests for the same resource into one upstream request and fans the response out.
- **Inefficiency:** A burst of identical requests reaches the origin because no shared point suppresses duplicates.
- **Signals:** Many clients request the same uncached or just-expired resource simultaneously; origin load spikes on popular objects; a gateway or proxy sees all duplicates.
- **Preconditions:** A shared tier sits in front of the origin and sees every duplicate; the response is shareable across clients; a wait timeout is available.
- **Use when:** Popular resources expire or are published at once and origin capacity is the limit.
- **Avoid when:** Responses are per-user or private; long-running upstream calls would hold all queued requests; no timeout exists. In a reverse-proxy cache, requests that wait on the lock are released after a timeout and then go to the origin without their response being cached ([nginx proxy module docs](https://nginx.org/en/docs/http/ngx_http_proxy_module.html)), so coalescing bounds waiting but is not a guarantee of one upstream call.
- **Expected effect:** Origin requests per object fall toward one per shared-tier instance during bursts; waiting clients may see higher latency than a direct call if the leader is slow.
- **Cost and complexity:** Shared-tier configuration, lock lifetime tuning, observability of waiters.
- **Consistency and concurrency risks:** Fan-out of one response means all clients see the same version; a slow or failed leader affects every waiter; lock timeout lets duplicates through.
- **Failure modes:** Queue of waiters grows behind a slow origin; coalescing private responses leaks data between users; lock timeout fallthrough produces a burst; each tier instance still sends its own request.
- **Alternatives:** Singleflight is the in-process variant; use Request Coalescing when duplicates arrive at different processes. Caching stores results for later requests, while coalescing handles simultaneous ones. Serving stale content during refresh avoids waiting at all.
- **Implementation:** Enable only for shareable, cacheable responses; set a wait timeout shorter than client timeouts; key by full cache key including variant headers; limit lock age so a stuck leader is replaced; monitor waiters and fallthroughs.
- **Stack lookup:** Does the CDN, reverse proxy, API gateway, or framework cache already coalesce, and is it off by default for the project's version? Where is it configured? Which version-specific timeout and fallthrough behaviors apply?
- **Verification:** Fire a burst of identical requests at a cold object: count origin requests (STRUCTURAL) and compare origin load and p99 latency before and after (MEASURED); test slow-origin and timeout behavior.
- **Sources:** [nginx ngx_http_proxy_module](https://nginx.org/en/docs/http/ngx_http_proxy_module.html) — supports: one request populates a new cache element; on lock timeout the request goes upstream and its response is not cached.

## Precomputation

- **Concept:** Compute results ahead of demand, on a schedule or on change, and read them directly on the hot path.
- **Inefficiency:** An expensive derived result is recomputed on every read although its inputs change rarely.
- **Signals:** Aggregates, reports, or joins recomputed per request; read latency dominated by computation; inputs change on a known cadence or event.
- **Preconditions:** The inputs and refresh trigger are known; staleness window is accepted; storage exists for results; the computation can be rerun or updated incrementally.
- **Use when:** Reads vastly outnumber changes and demand is predictable enough that most precomputed results will be read.
- **Avoid when:** Inputs change faster than refresh; most results are never read; strict freshness is required; refresh cost exceeds on-demand cost. A precomputed view silently serves stale results if a refresh is missed, so refresh recency needs monitoring ([Azure Materialized View](https://learn.microsoft.com/en-us/azure/architecture/patterns/materialized-view)).
- **Expected effect:** Read-path latency and compute per read fall; compute and storage move to refresh time and the maximum staleness equals the refresh interval or lag.
- **Cost and complexity:** Refresh pipeline, storage, backfill and rebuild procedure, monitoring of freshness.
- **Consistency and concurrency risks:** The copy is not fully consistent with the source and its staleness window follows from refresh interval or event lag ([Azure Materialized View](https://learn.microsoft.com/en-us/azure/architecture/patterns/materialized-view)); refreshes can block or race with reads.
- **Failure modes:** Missed refresh leaves stale data unnoticed; refresh load collides with peak traffic; rebuild after schema change takes long; wasted work on unread results.
- **Alternatives:** Caching computes on first miss and expires, so only requested results are paid for. Memoization is in-process and per function. Result Reuse shares within one flow. Incremental Processing (workload) of an aggregate may avoid full recomputation.
- **Implementation:** Define source of truth, refresh trigger, and maximum staleness; write results atomically or swap versions; record last-refresh time and alert on age; keep a rebuild path from source; limit refresh concurrency.
- **Stack lookup:** Does the database, warehouse, or framework already offer materialized or scheduled views, and is refresh configured? Where are refresh schedules defined? Which version-specific limits (refresh cost, locking) apply?
- **Verification:** Compare read-path latency and compute per read before and after under the same load (MEASURED); measure result age against the staleness bound; count refresh runs and failures; confirm results match on-demand computation.
- **Sources:** [Azure Materialized View pattern](https://learn.microsoft.com/en-us/azure/architecture/patterns/materialized-view) — supports: stale results if refresh is missed; staleness window follows refresh interval or lag.

## Result Reuse

- **Concept:** Pass an already computed result to later steps in the same flow, batch, or transaction instead of recomputing it.
- **Inefficiency:** Different steps of one operation compute or fetch the same value independently.
- **Signals:** The same lookup or calculation appears in several functions of one request or job; identical sub-queries in one batch; a value fetched, discarded, and fetched again.
- **Preconditions:** Both steps need the same inputs and semantics; the result lifetime is bounded by the flow; the value is not mutated in between.
- **Use when:** The reuse boundary is explicit and local, such as one request, one batch, or one transaction.
- **Avoid when:** Steps differ in input, precision, or scope; reuse would cross a permission or transaction boundary; the value may change during the flow and later steps need the fresh value.
- **Expected effect:** Fewer duplicate fetches or computations per request or job; no effect across independent requests.
- **Cost and complexity:** Wider function signatures or a request-scoped context; coupling between steps.
- **Consistency and concurrency risks:** A reused value can be stale within a long flow; a context object shared between threads or users can mix scopes.
- **Failure modes:** Hidden global used as a result store leaks across requests; reused mutable object altered by an earlier step; wrong assumption that two steps mean the same thing.
- **Alternatives:** Memoization automates reuse keyed by arguments and fits when callers cannot be restructured. Caching is cross-request and needs invalidation. Precomputation moves the work before the flow. Restructuring so one step owns the computation is the simplest form.
- **Implementation:** Compute once at the owner step; pass the value or a request-scoped holder explicitly; treat it as read-only; discard it when the flow ends.
- **Stack lookup:** Does the framework offer a request-scoped context or unit-of-work identity map that already reuses loaded results? Is it enabled and what is its scope? Which version-specific behavior changes it?
- **Verification:** Count fetches or computations of the value per request or job before and after (STRUCTURAL); run functional tests that the result is identical; check no state leaks across requests.
- **Sources:** None — general principle; no decision-driving external claim.

## Idempotency-based Duplicate Prevention

- **Concept:** Attach a unique key to each logical operation and store its outcome so a repeated request returns the recorded result instead of executing the effect again.
- **Inefficiency:** Retries, double submits, and redelivery repeat side-effecting work or create duplicate resources.
- **Signals:** Clients or brokers retry non-idempotent writes; payment, order, or provisioning calls can be sent twice; at-least-once delivery feeds side-effecting handlers.
- **Preconditions:** The caller supplies or the system derives a stable operation key; the key and the effect are recorded atomically in durable storage; key lifetime covers the retry horizon.
- **Use when:** Operations have external side effects, retries are expected, and exactly-once effect matters more than the cost of key storage.
- **Avoid when:** Keys cannot be stored durably or atomically with the effect: recording the token and the mutation must be all-or-nothing ([AWS Builders' Library](https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/)); the key lifetime is shorter than retries can occur; the operation is a pure read; a naturally idempotent write (set-state, upsert) already suffices.
- **Expected effect:** Duplicate side effects are eliminated for repeated keys; extra cost is one key lookup and write per operation. Does not reduce load from the retries themselves.
- **Cost and complexity:** Key generation and propagation, durable key store, atomic recording, expiry, handling of in-progress and mismatched requests.
- **Consistency and concurrency risks:** A concurrent request with the same key while the first runs needs a defined response; reusing a key with different parameters must be rejected rather than silently replaying ([Stripe idempotent requests](https://docs.stripe.com/api/idempotent_requests)).
- **Failure modes:** Key removed before late retries arrive, so the retry is treated as new (one provider removes keys after at least 24 hours, [Stripe](https://docs.stripe.com/api/idempotent_requests)); key recorded but effect failed, or effect done but key not recorded; keys shared across users or operations.
- **Alternatives:** Deduplication drops repeated items in a stream by identity before processing, whereas this makes a repeated command safe and returns its stored outcome; use it for retried commands with side effects. A unique constraint can stand in for simple create operations. Caching is for reads and does not protect writes.
- **Implementation:** Require the key on side-effecting calls; scope it by caller and operation; in one atomic step check, execute, and record key, request fingerprint, and outcome; reject fingerprint mismatch; define in-progress behavior; expire keys after a lifetime longer than the retry window.
- **Stack lookup:** Does the framework, gateway, broker, or external API already support idempotency keys or deduplicated delivery, and with what lifetime and scope for the project's version? Where is the key generated and stored? Which defaults change the decision?
- **Verification:** Replay each operation with the same key sequentially and concurrently: confirm one effect and identical response (STRUCTURAL); test key expiry, parameter mismatch, and crash between record and effect; track duplicate-effect count and key store size.
- **Sources:** [AWS Builders' Library: Making retries safe with idempotent APIs](https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/) — supports: token and mutations must be recorded atomically; [Stripe: Idempotent requests](https://docs.stripe.com/api/idempotent_requests) — supports: keys removed after at least 24 hours, parameter mismatch is an error, conflicting in-flight request.
