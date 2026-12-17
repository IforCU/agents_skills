# Data Processing Optimization

Read the decision table first and open only the sections of candidate techniques. Implementation guidance is language-neutral; confirm the project's stack with each card's Stack lookup (SKILL.md §4).

Links verified on 2026-12-17 by fetching each page and confirming the cited statement.

## Decision table

| Technique | Signals | Preconditions | Avoid when | Try first |
| --- | --- | --- | --- | --- |
| [Batching](#batching) | One call per item inside a loop (N+1 reads or writes); per-call overhead dominates | Items independent; the callee accepts a group; partial failure is handled | Items must succeed or fail individually without retry logic; one group exceeds callee limits; latency of the first item matters most | Remove the redundant call; fix the query shape; use an existing join or batch loader |
| [Bulk Processing](#bulk-processing) | Large load or update done row by row although the store has a dedicated bulk path | Store or service offers a bulk path; its error and transaction semantics are known | Per-row validation or triggers are required and bypassed by the bulk path; atomicity is needed but bulk is best-effort | Batching with a size cap; tune the existing write path |
| [Streaming](#streaming) | Whole result loaded into memory before use; memory grows with input size | Consumer can process items incrementally; producer supports incremental output | Consumer needs the full set (global sort, random access); the source cannot be re-read after failure and no checkpoint exists | Chunking with a size cap; Pagination |
| [Chunking](#chunking) | Input too large for one pass; one huge transaction or request; long locks | Work splittable into independent units; chunk boundary and progress record defined | Units depend on each other; all-or-nothing atomicity is required across the whole input | Streaming; Batching with a size cap |
| [Pagination](#pagination) | API or query returns an unbounded list; clients fetch everything at once | Stable sort key; clients can follow a cursor or page number | Consumers need a consistent snapshot and data changes during paging; deep offsets on large tables | Streaming for internal consumers; filter more narrowly |
| [Prefetching](#prefetching) | Predictable next access after the current one; latency-bound sequential reads | Access pattern predictable; spare capacity and memory; wasted fetch tolerable | Low prediction accuracy; backend already near capacity; data may change before use | Batching the known set; Caching (redundancy) |
| [Projection](#projection) | Queries or responses carry columns or fields the caller never reads | Caller's needed fields are known and stable; schema evolution handled | Generic endpoints whose clients vary; fields are cheap and projection adds many variants | Payload Reduction (communication); remove unused fields |
| [Data Partitioning](#data-partitioning) | One table, queue, or store is the bottleneck; scans touch data that is rarely needed | Partition key matches dominant access pattern; rebalancing plan exists | Queries mostly span partitions; skewed key creates a hot partition; dataset is small | Index or query fix; archive old data |
| [Compression](#compression) | Large compressible payloads or stored data; bandwidth or storage is the bottleneck | CPU headroom; data is compressible; peers support the codec | Small payloads; already compressed data; secrets and attacker-controlled input compressed together | Payload Reduction (communication); Projection |

## Batching

- **Concept:** Group several items into one call so per-call costs (round trip, parse, commit) are paid once.
- **Inefficiency:** Per-item calls multiply round trips and fixed overhead.
- **Signals:** Query or write inside a loop (N+1); call count grows with item count; per-call overhead dominates item work.
- **Preconditions:** Items are independent; the callee has a multi-item interface or can accept grouped input; failure of one item can be identified.
- **Use when:** Call count scales with items and the callee amortizes fixed cost over a group.
- **Avoid when:** Group size would exceed callee limits (one database service caps a batch write at 25 items, [DynamoDB BatchWriteItem](https://docs.aws.amazon.com/amazondynamodb/latest/APIReference/API_BatchWriteItem.html)); items must be individually acknowledged in order; waiting to fill a batch violates a latency requirement.
- **Expected effect:** Fewer calls and round trips, lower per-item overhead when call overhead dominates; per-item latency can rise while a batch fills.
- **Cost and complexity:** Grouping and flush logic, result-to-item mapping, partial-failure handling.
- **Consistency and concurrency risks:** Some batch APIs process items independently, so a response can succeed overall while returning unprocessed items that must be resent ([DynamoDB BatchWriteItem](https://docs.aws.amazon.com/amazondynamodb/latest/APIReference/API_BatchWriteItem.html)); a batch inside one transaction widens lock scope.
- **Failure modes:** Unprocessed items silently dropped; one bad item failing the whole group; unbounded batch size exhausting memory; retry of a whole batch duplicating already applied items.
- **Alternatives:** Bulk Processing uses a dedicated bulk path of the store or service (often different semantics and limits), whereas Batching groups ordinary calls to reduce call count. Round-trip Reduction (communication) is the broader goal and may use a batch endpoint. Prefer a join or set-based query when the data is in one store. Caching (redundancy) removes repeats instead of grouping them.
- **Implementation:** Collect items up to a size cap and a time limit; send as one call; map results back per item; resend only unprocessed or failed items with a retry limit and backoff; keep transaction scope as small as correctness allows; make the retried operation idempotent.
- **Stack lookup:** Does the ORM, driver, API client, or loader already batch or join (eager loading, multi-row insert, batch endpoint)? What are its default and maximum batch sizes? Is it disabled by default or by a setting in this version?
- **Verification:** Count calls or queries per request and per job before and after (STRUCTURAL); compare throughput and P95/P99 under the same data volume (MEASURED); test partial failure and resend paths.
- **Sources:** [DynamoDB BatchWriteItem](https://docs.aws.amazon.com/amazondynamodb/latest/APIReference/API_BatchWriteItem.html) — supports: example of one database's item cap per batch and unprocessed items returned when throughput is exceeded.

## Bulk Processing

- **Concept:** Use the store's or service's dedicated large-volume path instead of many ordinary operations.
- **Inefficiency:** Row-by-row loads pay per-statement parsing, round trips, and commit costs.
- **Signals:** Import, migration, or sync job writing rows one at a time; load time dominated by statement overhead.
- **Preconditions:** A bulk path exists; its handling of errors, constraints, triggers, and transactions is understood; input format matches the path.
- **Use when:** Large one-shot or periodic loads where the bulk path's semantics are acceptable.
- **Avoid when:** The bulk path skips validation, triggers, or audit that the workload needs; atomicity is required but the path is best-effort; by default a failed bulk load may abort entirely, as one database's bulk copy fails on the first error unless configured otherwise ([PostgreSQL COPY](https://www.postgresql.org/docs/current/sql-copy.html)).
- **Expected effect:** Higher load throughput and lower statement overhead; fewer round trips; effect depends on path internals.
- **Cost and complexity:** Different error handling, staging tables or files, format conversion, restricted features.
- **Consistency and concurrency risks:** Large loads hold locks or produce long transactions; bypassed triggers or constraints can leave derived data inconsistent; best-effort modes may load only part of the input.
- **Failure modes:** All-or-nothing failure after long work; partial load without a record of which rows were skipped; bulk path used against production without throttling and starving other queries.
- **Alternatives:** Batching groups ordinary calls and keeps normal semantics and per-item validation; use it when the bulk path's semantics do not fit. Chunking bounds the size of each bulk unit. Streaming feeds the bulk path without holding all input in memory.
- **Implementation:** Load into a staging area first when validation is needed; split input into bounded chunks with a progress record; define behavior on bad rows (reject file, skip and log); throttle during peak hours; reconcile row counts afterward.
- **Stack lookup:** Which bulk interfaces does the database, queue, or service offer (bulk load command, multi-row insert, import job, bulk API)? What do they do with constraints, triggers, indexes, and errors in this version? What size and rate limits apply?
- **Verification:** Compare rows per second and statement or call count before and after (STRUCTURAL for counts, MEASURED for throughput); reconcile input and stored row counts; test a bad-row input.
- **Sources:** [PostgreSQL COPY](https://www.postgresql.org/docs/current/sql-copy.html) — supports: by default COPY fails on an error during processing; an option exists for best-effort loading.

## Streaming

- **Concept:** Process data as it is produced, in small pieces, without holding the whole result in memory.
- **Inefficiency:** Loading everything first costs memory proportional to input and delays the first output.
- **Signals:** Entire result set or file loaded into a list or buffer; memory grows with input size; out-of-memory risk on large inputs; time to first byte equals total time.
- **Preconditions:** The consumer can work item by item; the producer supports incremental delivery; end of data and errors are signaled.
- **Use when:** Input is large or unbounded and processing is per item or per window.
- **Avoid when:** The consumer needs the whole set at once (global sort, random access); a mid-stream failure cannot be resumed and no checkpoint exists; the producer and consumer speeds differ without any flow control.
- **Expected effect:** Memory use bounded by buffer size instead of input size; earlier first output; total time is unchanged unless stages overlap.
- **Cost and complexity:** Incremental parsing, error handling mid-stream, resource lifetime (connection or cursor held open).
- **Consistency and concurrency risks:** A long-lived read can hold a snapshot, cursor, or lock and see changing data; partial output may already have been delivered when an error occurs.
- **Failure modes:** Resource held open and leaked on early exit; slow consumer blocking the producer; unbounded buffer between stages removing the memory benefit; partial results treated as complete.
- **Alternatives:** Chunking processes bounded pieces with explicit boundaries and progress records, which suits restartable jobs; Streaming is continuous flow. Pagination is a client-facing contract for fetching pages on demand. Backpressure (load-control) bounds the buffer between fast producers and slow consumers.
- **Implementation:** Read and process in a loop with a bounded buffer; close the source on every exit path; propagate errors to the consumer; apply flow control from consumer to producer; checkpoint progress when the job must resume.
- **Stack lookup:** Does the driver, HTTP client, serializer, or framework offer a streaming or cursor mode, and is it off by default (many default to buffering everything)? What is its fetch size or buffer default? What closes the underlying resource?
- **Verification:** Compare peak memory at small and large inputs before and after (MEASURED); confirm memory stays flat as input grows; measure time to first output; test failure mid-stream and cancellation.
- **Sources:** None — general principle; no decision-driving external claim.

## Chunking

- **Concept:** Split a large job into bounded units processed one after another (or in parallel) with a record of progress.
- **Inefficiency:** One giant unit of work holds memory, locks, and a transaction, and loses everything on failure.
- **Signals:** One transaction or request covers the entire input; long locks; failures restart from the beginning; timeouts on large inputs.
- **Preconditions:** Units are independent or ordered with a defined boundary; a progress marker can be persisted; reprocessing a unit is safe.
- **Use when:** The input is large enough to exceed memory, timeouts, or transaction limits, or restart cost matters.
- **Avoid when:** Atomicity across the whole input is a requirement; units depend on results of later units; chunk size is so small that per-chunk overhead dominates.
- **Expected effect:** Bounded memory and lock duration per unit; failures redo one chunk instead of everything; per-chunk overhead adds to total work.
- **Cost and complexity:** Progress tracking, chunk boundary choice, restart logic, idempotent chunk processing.
- **Consistency and concurrency risks:** Data changing between chunks can produce an inconsistent view of the whole; concurrent chunk workers may touch the same rows.
- **Failure modes:** Chunk partly applied then retried (duplicates); progress marker advanced before the work is durable; skewed chunks leaving one worker slow.
- **Alternatives:** Streaming avoids explicit chunk records and fits continuous flows that need no restart point. Pagination is the same idea exposed as an API contract. Batching groups calls for call-count reasons, while chunking limits unit size for resource and failure reasons. Incremental Processing (workload) avoids reprocessing unchanged data.
- **Implementation:** Pick a size cap from memory, timeout, and lock limits; define boundary by key range or sequence rather than offset when data changes; commit per chunk with the progress marker in the same transaction when possible; make each chunk idempotent; limit parallel chunks.
- **Stack lookup:** Does the batch framework, job scheduler, or ETL tool already provide chunked reads, commit intervals, and restart? Where are chunk size and commit interval configured, and what are the defaults?
- **Verification:** Compare peak memory, longest lock or transaction time, and recovery time after an injected failure before and after (MEASURED); verify the final result equals the unchunked result on a sample (STRUCTURAL for counts).
- **Sources:** None — general principle; no decision-driving external claim.

## Pagination

- **Concept:** Return a large result in ordered pages that the caller requests one at a time.
- **Inefficiency:** An unbounded list response costs memory, transfer, and latency for data the caller may not use.
- **Signals:** List endpoint or query without limit; clients fetch everything and filter locally; response size grows with table size.
- **Preconditions:** A deterministic total order including a unique tiebreaker; clients can carry a position token or page number; a maximum page size exists.
- **Use when:** Result sets are large or growing and callers usually need only part of them.
- **Avoid when:** Paging without a unique ordering, since the subset is unpredictable ([PostgreSQL LIMIT and OFFSET](https://www.postgresql.org/docs/current/queries-limit.html)); the caller needs a consistent snapshot while data is changing and the paging scheme cannot provide it; large offsets on big tables, because skipped rows are still computed ([PostgreSQL LIMIT and OFFSET](https://www.postgresql.org/docs/current/queries-limit.html)).
- **Expected effect:** Bounded response size and per-request cost; offset paging cost grows with page depth, keyset paging cost stays flat when an index supports the order.
- **Cost and complexity:** API contract change (an external interface, SKILL.md §2 I), token design, client changes, total-count handling.
- **Consistency and concurrency risks:** Inserts or deletes between page requests can duplicate or skip rows under offset paging; keyset paging avoids shifting positions but needs a stable, indexed, unique sort key; results across pages are not a snapshot unless one is provided.
- **Failure modes:** Missing tiebreaker causing duplicates or gaps; unbounded page size parameter; expensive total count on every request; stale cursor after the sort key changes.
- **Alternatives:** Offset (page number) paging is simple and allows jumping to a page but degrades with depth and shifts under writes. Keyset or cursor paging scales with depth and tolerates concurrent inserts better but cannot jump to arbitrary pages. Streaming and Chunking serve internal consumers without a page contract. Projection reduces the size of each page.
- **Implementation:** Define a unique, indexed order; set a default and maximum page size; return a next-page token carrying the last key for cursor paging; document behavior under concurrent change; do not compute total counts unless required.
- **Stack lookup:** Does the framework or API gateway already provide paging helpers or a standard pagination format? What defaults and maximums exist, and is the order guaranteed and indexed in this schema?
- **Verification:** Compare query cost and latency at shallow and deep pages (MEASURED, DB query plan is STRUCTURAL evidence); test inserts and deletes between page reads for duplicates and gaps; check the maximum page size is enforced.
- **Sources:** [PostgreSQL LIMIT and OFFSET](https://www.postgresql.org/docs/current/queries-limit.html) — supports: unpredictable subset without ORDER BY; rows skipped by OFFSET are still computed so a large OFFSET might be inefficient.

## Prefetching

- **Concept:** Load data before it is requested, based on a predicted next access.
- **Inefficiency:** Sequential, predictable accesses each wait for a full fetch latency.
- **Signals:** Next item or page is almost always requested after the current one; a loop alternates fetch and compute; latency-bound reads with idle capacity.
- **Preconditions:** Prediction accuracy is high; spare memory and backend capacity exist; staleness before use is acceptable.
- **Use when:** Reads are latency-bound and the future access is nearly certain.
- **Avoid when:** Predictions are often wrong so most fetched data is wasted; the backend is near capacity; data may change before use and freshness matters; the prefetched data crosses a permission boundary.
- **Expected effect:** Lower wait time when predictions hit; more total backend work and memory when they miss.
- **Cost and complexity:** Prediction logic, buffer management, cancellation of unused fetches.
- **Consistency and concurrency risks:** Prefetched data can become stale before use; prefetch concurrent with the main read adds load that can slow the main path.
- **Failure modes:** Wasted fetches overloading the backend; unbounded prefetch depth; prefetch keeps running after the consumer stops; errors in a prefetch surfacing at an unexpected time.
- **Alternatives:** Speculative Execution (execution) starts whole operations whose result may be discarded and has the same waste risk but at the computation level; Prefetching is limited to data reads. Batching the known set avoids prediction. Caching (redundancy) serves repeat reads. Streaming overlaps fetch and process by design.
- **Implementation:** Bound depth (items or bytes); start the prefetch only when prediction confidence is high; cancel on consumer exit; keep prefetched data read-only and short-lived; track hit and waste counters.
- **Stack lookup:** Does the driver, storage layer, or framework already read ahead (fetch size, read-ahead, lazy or eager loading)? Where is that configured and what are the defaults?
- **Verification:** Measure wait time per access and the hit and waste ratio before and after (MEASURED); backend load during prefetch; test the consumer exiting early.
- **Sources:** None — general principle; no decision-driving external claim.

## Projection

- **Concept:** Fetch or return only the fields the caller needs.
- **Inefficiency:** Extra columns and fields are read, transferred, and parsed but never used.
- **Signals:** Select-all queries; entities loaded fully for one field; responses larger than what the client renders; wide rows or large blobs fetched in lists.
- **Preconditions:** The caller's needed fields are known; the interface or query can express a subset; schema changes are handled.
- **Use when:** Unused data is large relative to the needed data, especially blobs, wide rows, or lists.
- **Avoid when:** The projection creates many endpoint variants that are costly to maintain; fields are small so the gain is negligible; callers vary and an interface change breaks existing consumers.
- **Expected effect:** Less I/O, memory, and transfer per request; covering indexes may avoid table reads.
- **Cost and complexity:** Query or interface variants, mapping partial objects, risk of code using absent fields.
- **Consistency and concurrency risks:** Partial objects saved back whole can overwrite unloaded fields; field-level access rules must hold in the projection.
- **Failure modes:** Code reads a field that was not loaded; many projection variants drifting from the schema; a hidden extra query to fetch the missing field (new N+1).
- **Alternatives:** Payload Reduction (communication) covers any reduction of transferred bytes, including filtering and compression, whereas Projection is selecting fields at the source. Compression (data-processing) shrinks the bytes that remain. Pagination bounds the number of rows rather than their width.
- **Implementation:** Select only the needed fields at the source; use explicit read models for list views; keep write paths on full entities; never save partial objects back without field-level updates.
- **Stack lookup:** Does the ORM, query layer, or API (field selection, sparse fields, read models) already support projection, and what does it load by default? Are lazy fields or blobs separated?
- **Verification:** Compare bytes read from the store and bytes returned per request before and after (STRUCTURAL); compare memory and latency for list endpoints (MEASURED); check no extra queries were introduced.
- **Sources:** [Azure Extraneous Fetching antipattern](https://learn.microsoft.com/en-us/azure/architecture/antipatterns/extraneous-fetching/) — supports: retrieving more data than needed causes unnecessary I/O and reduced responsiveness; overcorrecting the chatty-I/O antipattern is a cause.

## Data Partitioning

- **Concept:** Divide a dataset by key or function so each partition is smaller and can be stored, queried, or scaled separately.
- **Inefficiency:** One large store concentrates storage, contention, and scan cost.
- **Signals:** One table, queue, or index dominates latency or capacity; queries scan old or unrelated data; writes contend on one resource.
- **Preconditions:** The partition key matches the dominant access pattern; load and size distribute evenly across keys; a plan for rebalancing and growth exists.
- **Use when:** Data volume or throughput outgrows one node or one table, and most operations touch one partition.
- **Avoid when:** Most queries or transactions span partitions, because cross-partition operations typically have higher latency and complexity ([Azure data partitioning guidance](https://learn.microsoft.com/en-us/azure/architecture/best-practices/data-partitioning)); the key is skewed and creates a hot partition that gets disproportionate load; the dataset is small; an index or archive would solve it.
- **Expected effect:** Smaller scans and parallel capacity per partition when access is partition-local; shifts cost to routing and cross-partition work.
- **Cost and complexity:** Key design, routing, rebalancing, harder joins, transactions, and schema changes. Repartitioning later is expensive (an architectural and data change, SKILL.md §2 I).
- **Consistency and concurrency risks:** Transactions across partitions need coordination or become eventually consistent; uniqueness constraints and ordering are per partition.
- **Failure modes:** Hot partition from a skewed or monotonic key; cross-partition queries scatter to all partitions; rebalancing under load; partition key chosen that cannot be changed.
- **Alternatives:** Indexing, query tuning, or archiving old data are cheaper first steps. Read replicas or Caching (redundancy) handle read load without moving data. Chunking splits work, not storage.
- **Implementation:** Pick the key from the dominant query; check distribution on real data; route by key; keep cross-partition queries rare and bounded; plan rebalancing and monitor per-partition load.
- **Stack lookup:** Does the database offer native partitioning or sharding, and what are its limits (key choice, cross-partition queries, rebalancing) in this version? Is the table already partitioned, and by which key?
- **Verification:** Compare per-partition load distribution and the P95/P99 of key queries before and after (MEASURED); count partitions touched per query (STRUCTURAL); test skewed keys.
- **Sources:** [Azure data partitioning guidance](https://learn.microsoft.com/en-us/azure/architecture/best-practices/data-partitioning) — supports: hot partition definition and bottleneck risk; cross-partition operations have higher latency and complexity.

## Compression

- **Concept:** Encode data into fewer bytes at the cost of CPU on both ends.
- **Inefficiency:** Large compressible data consumes bandwidth or storage.
- **Signals:** Large text, JSON, or log payloads over slow or costly links; storage dominated by repetitive data; transfer time exceeds compute time.
- **Preconditions:** Data is compressible; CPU headroom exists; both ends support the codec and negotiate it.
- **Use when:** Payloads are large and compressible and bandwidth or storage is the constraint.
- **Avoid when:** Payloads are small, since overhead can exceed savings; data is already compressed (images, archives, encrypted data); CPU is the bottleneck; secrets are compressed together with attacker-influenced data, which can leak the secret through output size, as shown by CRIME against header compression ([RFC 7541 §7](https://www.rfc-editor.org/rfc/rfc7541.html)).
- **Expected effect:** Fewer bytes on the wire or disk; more CPU and latency for compress and decompress; net effect depends on size, link speed, and CPU.
- **Cost and complexity:** Codec choice and level, negotiation, CPU cost, debugging of encoded data.
- **Consistency and concurrency risks:** Not a consistency matter; the risk is security and resource use: unbounded decompression can exhaust memory.
- **Failure modes:** Compressed size used to infer secret content; decompression bombs; double compression wasting CPU; level too high for latency-sensitive paths.
- **Alternatives:** Projection and Payload Reduction (communication) remove unneeded data first and are usually cheaper. Serialization Optimization (communication) shrinks representation without a CPU-heavy codec. Chunking compression units limits memory.
- **Implementation:** Compress only above a size threshold and for compressible content types; negotiate through the protocol (HTTP content coding); keep secrets out of compression contexts shared with attacker-controlled input; cap decompressed size; choose a level by CPU budget.
- **Stack lookup:** Does the server, proxy, client, or storage layer already compress, and which types and thresholds apply? Where is it configured, and is it on by default in this version?
- **Verification:** Compare transferred or stored bytes (STRUCTURAL) and latency, CPU use, and throughput under the same load (MEASURED); test small and incompressible inputs; review security of mixed secret and attacker data.
- **Sources:** [RFC 7541 HPACK](https://www.rfc-editor.org/rfc/rfc7541.html) — supports: compressing secrets with attacker-controlled data enabled the CRIME attack, which motivated a bounded-risk compressor.
