# Communication Optimization

Read the decision table first and open only the sections of candidate techniques. Implementation guidance is language-neutral; confirm the project's stack with each card's Stack lookup (SKILL.md §4).

Links verified on 2026-12-17 by fetching each page and confirming the cited statement.

## Decision table

| Technique | Signals | Preconditions | Avoid when | Try first |
| --- | --- | --- | --- | --- |
| [Connection Reuse](#connection-reuse) | New connection or TLS handshake per request; many short connections to the same peer | Peer supports persistent connections; idle and lifetime limits known | Peer or intermediary closes idle connections unpredictably and requests cannot be retried; connection pinned to one backend skews load | Enable keep-alive in the existing client; Connection Pooling (resource) |
| [Multiplexing](#multiplexing) | Many parallel requests to one host need many connections; connection count limits concurrency | Both ends and intermediaries support a multiplexed protocol; stream limits understood | Lossy network where one lost packet stalls all streams; intermediaries that downgrade; very large transfers starving small ones | Connection Reuse; a bounded number of connections |
| [Buffered I/O](#buffered-io) | Many tiny reads or writes; one system call or packet per small item | Data can wait briefly; flush points defined; buffer size bounded | Data must be durable or visible immediately; interactive latency matters; crash would lose unflushed data | Combine writes in the caller; use a batch API |
| [I/O Pipelining](#io-pipelining) | Client waits for each response before sending the next independent request on one connection | Requests independent and safe to retry; peer supports pipelining; response order is defined | Non-idempotent requests; peers or proxies that mishandle pipelining; failure of one request must not affect the others | Multiplexing; Round-trip Reduction |
| [Data Locality](#data-locality) | Large data pulled across the network to be filtered, aggregated, or joined by the caller | The data store or nearby node can run the operation; operation is expressible there | Logic is complex or unsafe to run at the data; data store is already the bottleneck; result needs data from many locations | Projection (data-processing); push down a filter or aggregate |
| [Payload Reduction](#payload-reduction) | Responses or requests carry fields, history, or verbose encoding the receiver does not use | Receiver's needs known; interface can express a smaller form | Changing the shape breaks external consumers without versioning; receiver needs the full data later anyway | Projection (data-processing); Compression (data-processing) |
| [Serialization Optimization](#serialization-optimization) | Serialization or parsing dominates CPU profile; large messages in a verbose format | Profile shows serialization cost; both ends can change together or a compatible format exists | Public or externally consumed interface; compatibility or debuggability matters more; messages are small or rare | Payload Reduction; Compression (data-processing) |
| [Round-trip Reduction](#round-trip-reduction) | Several sequential calls to the same service per user action; chatty API; latency scales with call count | Calls are independent or combinable; the service can offer a combined operation | Combined call would be too large or slow; callers need separate failure handling; the service cannot change | Batching (data-processing); remove unneeded calls; Caching (redundancy) |

## Connection Reuse

- **Concept:** Keep a connection open after a request and send later requests over it instead of establishing a new one.
- **Inefficiency:** Each new connection pays handshake round trips (TCP, TLS) and slow-start before useful data moves.
- **Signals:** A connection is opened and closed per request; handshake time shows in latency traces; many short-lived connections to the same host; ephemeral port or socket exhaustion.
- **Preconditions:** The peer supports persistent connections; idle timeout and maximum lifetime are known on both sides and on intermediaries.
- **Use when:** The same peer receives repeated requests over time.
- **Avoid when:** The peer or a proxy closes idle connections without warning and the requests cannot be safely retried; long-lived connections keep traffic pinned to one backend and unbalance load; connection state carries security context that must not be shared between users.
- **Expected effect:** Fewer handshakes and lower per-request latency, mainly for short requests; more open connections held by both sides.
- **Cost and complexity:** Idle and lifetime management, handling of stale connections, load balancer interaction.
- **Consistency and concurrency risks:** A request sent on a connection the peer has just closed can fail, and clients must be able to retry only when the request is safe to retry ([RFC 9112 §9.3.1](https://www.rfc-editor.org/rfc/rfc9112.html)); shared connections need safe concurrent use.
- **Failure modes:** Sending on stale connections; connection never recycled, so DNS or load balancer changes are ignored; a leak of unclosed connections.
- **Alternatives:** Connection Pooling (resource) manages a bounded set of reusable connections, with limits, timeouts, and health checks, whereas Connection Reuse is the basic act of keeping one open. Multiplexing lets one connection carry many concurrent requests. Reducing the number of calls (Round-trip Reduction) avoids the need.
- **Implementation:** Enable persistent connections in the client; set idle timeout below the peer's; bound lifetime so topology changes are picked up; retry only idempotent requests on a closed-connection failure; close on error.
- **Stack lookup:** Does the HTTP client, database driver, or gateway already keep connections alive, and what are its idle and lifetime defaults? Is a new client created per call? What does the server or load balancer enforce?
- **Verification:** Count connections opened and handshakes per request or per minute before and after (STRUCTURAL); compare P95/P99 latency under the same traffic (MEASURED); check error rate on stale connections.
- **Sources:** [RFC 9112 HTTP/1.1](https://www.rfc-editor.org/rfc/rfc9112.html) — supports: connections can be closed at any time and clients must anticipate recovery; automatic retry conditions depend on request idempotency (§9.3.1, §9.3.2).

## Multiplexing

- **Concept:** Carry several independent request and response streams over one connection by interleaving frames.
- **Inefficiency:** Without it, concurrency needs many connections, each with handshake and congestion state, or requests queue behind one another.
- **Signals:** Many parallel requests to one host; connection count limits concurrency; head-of-line queueing on a single connection; per-connection setup cost dominates.
- **Preconditions:** Client, server, and intermediaries support a multiplexed protocol; stream and flow-control limits are known.
- **Use when:** Many small concurrent requests go to the same peer.
- **Avoid when:** Network loss is high, because multiplexing over one TCP connection leaves TCP head-of-line blocking unaddressed ([RFC 9113](https://www.rfc-editor.org/rfc/rfc9113.html)); intermediaries downgrade the protocol and negate it; one bulk stream would starve small ones without prioritization or flow control.
- **Expected effect:** Fewer connections and less setup for concurrent requests; one lost packet can delay all streams on that connection.
- **Cost and complexity:** Protocol support on the whole path, flow-control and stream-limit tuning, harder per-request debugging.
- **Consistency and concurrency risks:** Streams are independent so ordering across them is not guaranteed; a connection failure aborts all in-flight streams at once.
- **Failure modes:** Stream concurrency limit reached, queueing requests; a large stream consuming flow-control window; all requests failing together when the connection drops.
- **Alternatives:** Connection Reuse sends requests one at a time per connection and is simpler. I/O Pipelining sends multiple requests on one connection but responses return in order, so one slow response blocks later ones. A small set of connections can bound the loss impact. Batching (data-processing) reduces the number of requests instead.
- **Implementation:** Use a multiplexed protocol on the connection; cap concurrent streams; set per-stream timeouts and flow-control windows; keep a few connections where a single one is a bottleneck; retry whole requests, not streams.
- **Stack lookup:** Which protocol versions do the client, server, load balancer, and CDN negotiate (HTTP/2, HTTP/3 or other multiplexed transport)? Is it enabled by default in this version, and what are the stream limits?
- **Verification:** Compare connection count and total time for a fixed set of concurrent requests (STRUCTURAL for connection count, MEASURED for time); test under packet loss; check starvation of small requests by large ones.
- **Sources:** [RFC 9113 HTTP/2](https://www.rfc-editor.org/rfc/rfc9113.html) — supports: multiplexes streams on one connection, and TCP head-of-line blocking is not addressed by the protocol.

## Buffered I/O

- **Concept:** Collect small reads or writes in memory and transfer them in larger units.
- **Inefficiency:** Each tiny operation pays a system call, packet, or disk operation overhead.
- **Signals:** Many small writes or reads in a loop; one system call or packet per record; small packets dominating a trace; I/O wait high with low throughput.
- **Preconditions:** Data may wait until a flush; flush points (size, time, end of unit) are defined; buffer size is bounded.
- **Use when:** Throughput matters more than the delay of each small item.
- **Avoid when:** Data must be durable or visible immediately; interactive latency is critical; a crash cannot lose the unflushed tail; protocol needs a response before the next write.
- **Expected effect:** Fewer system calls and packets, higher throughput; added delay up to the flush interval and more memory held.
- **Cost and complexity:** Flush policy, buffer sizing, error reporting delayed until flush.
- **Consistency and concurrency risks:** Unflushed data is lost on crash or kill; concurrent writers to one buffer need synchronization; readers may not see buffered writes.
- **Failure modes:** Missing final flush at close; errors surfaced late and attributed to the wrong operation; buffer too large raising memory use; buffering hiding data until a timeout.
- **Alternatives:** Batching (data-processing) groups logical items for one call, while Buffered I/O groups bytes at the stream layer. Streaming bounds memory for large data. Combining writes in the caller avoids an extra layer.
- **Implementation:** Use a bounded buffer; flush on size, time, and end of unit; flush and check errors before close; flush explicitly where visibility or durability is required; avoid double buffering.
- **Stack lookup:** Does the runtime, file or socket wrapper, logger, or driver already buffer, and with what default size and flush rule? Is buffering disabled by a setting, or already layered?
- **Verification:** Count system calls, packets, or write operations per unit of data before and after (STRUCTURAL); compare throughput and added latency (MEASURED); test crash and shutdown for lost data.
- **Sources:** None — general principle; no decision-driving external claim.

## I/O Pipelining

- **Concept:** Send several requests on one connection without waiting for each response, then read responses in order.
- **Inefficiency:** Strict request-then-wait leaves the link idle for one round trip per request.
- **Signals:** Sequential independent requests on one connection each wait for a reply; latency scales with request count times round trip.
- **Preconditions:** Requests are independent and safe to repeat; the peer supports pipelining; responses return in request order.
- **Use when:** Many small idempotent requests go to one peer over a high-latency link and multiplexing is unavailable.
- **Avoid when:** Requests are non-idempotent, as a client should not pipeline after a non-idempotent method until its response is received ([RFC 9112 §9.3.2](https://www.rfc-editor.org/rfc/rfc9112.html)); proxies or servers mishandle it; a failure should not affect other requests.
- **Expected effect:** Fewer idle round trips; later responses wait behind earlier slow ones.
- **Cost and complexity:** Tracking outstanding requests, matching responses, retry logic after connection failure.
- **Consistency and concurrency risks:** A connection failure leaves outstanding requests in unknown state, and only idempotent ones can be retried automatically ([RFC 9112 §9.3.2](https://www.rfc-editor.org/rfc/rfc9112.html)); one slow response blocks those behind it.
- **Failure modes:** Duplicate execution on retry of non-idempotent calls; head-of-line blocking behind a slow response; unbounded outstanding requests exhausting buffers.
- **Alternatives:** Pipeline Processing (execution) is staged parallel processing of work inside an application, not request overlap on a connection. Multiplexing avoids in-order response blocking with independent streams. Round-trip Reduction removes requests instead of overlapping them.
- **Implementation:** Limit outstanding requests; pipeline only idempotent requests; match responses by order; on failure, retry only requests known safe to repeat; add per-request deadlines.
- **Stack lookup:** Does the protocol client or server support or default to pipelining, and is it known to break on this path (proxies, load balancers)? Does the project's version of the protocol already offer multiplexing instead?
- **Verification:** Compare total time for a fixed request sequence on a high-latency link (MEASURED); count round trips (STRUCTURAL); test connection failure mid-pipeline for duplicate effects.
- **Sources:** [RFC 9112 HTTP/1.1](https://www.rfc-editor.org/rfc/rfc9112.html) — supports: pipelining definition, no pipelining after non-idempotent methods until response received, idempotent requests can be retried after connection failure.

## Data Locality

- **Concept:** Run the operation where the data lives instead of moving the data to the operation.
- **Inefficiency:** Large datasets cross the network only to be filtered, aggregated, or joined and then discarded.
- **Signals:** Fetching many rows to filter or sum in the application; reading whole files from remote storage to scan a part; cross-region reads on a hot path.
- **Preconditions:** The store or a nearby node can run the operation; the operation is expressible in its language or API; resource limits at the data side are acceptable.
- **Use when:** Result is much smaller than the input and data transfer dominates cost.
- **Avoid when:** The logic is complex, unsafe, or hard to deploy and version at the data side; the data store is already the bottleneck; the operation needs data from several locations; pushing logic into the store hides business rules from the application.
- **Expected effect:** Less data transferred and lower latency when result is smaller than input; more load on the data side.
- **Cost and complexity:** Logic in the data tier (queries, stored procedures, edge functions), deployment and testing across tiers.
- **Consistency and concurrency risks:** Running operations at the data side may use different transaction or isolation behavior; moving computation close to replicas may read stale data.
- **Failure modes:** Heavy aggregations starving the store's other workload; logic drift between tiers; function runs in the wrong location and still crosses the network.
- **Alternatives:** Projection (data-processing) and filtering at the source reduce what is read without moving logic. Caching (redundancy) or replicas place data near the reader. Payload Reduction shrinks what crosses the wire. Co-locating services in the same zone reduces round-trip cost without code change.
- **Implementation:** Push filters, aggregates, and joins into the store's query language; place compute in the same region or zone as the data; keep logic in versioned code; limit data-side resource use.
- **Stack lookup:** Does the database, query engine, or storage service support filter and aggregate pushdown or server-side functions, and what do the project's queries already push down? Where do services and data run relative to each other?
- **Verification:** Compare bytes transferred and rows read by the caller before and after (STRUCTURAL); measure latency and data-side load (MEASURED); verify results equal the application-side computation.
- **Sources:** None — general principle; no decision-driving external claim.

## Payload Reduction

- **Concept:** Send fewer bytes by omitting unneeded content and using compact representation.
- **Inefficiency:** Large messages carry unused fields, history, or verbose encoding.
- **Signals:** Responses much larger than the displayed data; repeated static data in each message; verbose field names on high-volume paths; transfer time dominates a trace.
- **Preconditions:** The receiver's needs are known; the interface can express a smaller form; versioning exists for changes.
- **Use when:** Messages are large or frequent and the extra content has no consumer.
- **Avoid when:** The change alters an external interface without versioning; the receiver needs the data in a later call anyway (extra round trips); the savings are negligible against fixed overhead.
- **Expected effect:** Fewer bytes per message, shorter transfer on slow links; fewer parse and memory costs at the receiver.
- **Cost and complexity:** Interface variants, field selection or versioning, client updates.
- **Consistency and concurrency risks:** Trimmed responses can leave clients without data they implicitly relied on; conditional or partial responses must keep validators correct.
- **Failure modes:** Clients issuing follow-up calls for removed fields (more round trips); breaking consumers; field sets diverging across endpoints.
- **Alternatives:** Projection (data-processing) selects fields at the data source; Payload Reduction covers the whole message including headers and envelope. Compression (data-processing) shrinks what remains, at CPU cost. Serialization Optimization changes the encoding. Pagination (data-processing) bounds item count.
- **Implementation:** Drop unused fields; use field selection or purpose-built responses; send deltas or conditional responses when the receiver has a copy; avoid repeating static data in each message; version the interface for changes.
- **Stack lookup:** Does the API framework, gateway, or protocol already offer field selection, conditional requests, or partial responses? What do responses include by default, and are client needs documented?
- **Verification:** Compare bytes per request and response before and after (STRUCTURAL); check follow-up call count did not rise; compare latency on a representative link (MEASURED); run consumer contract tests.
- **Sources:** None — general principle; no decision-driving external claim.

## Serialization Optimization

- **Concept:** Change the message encoding or serializer so encoding and decoding cost less CPU or fewer bytes.
- **Inefficiency:** Converting objects to and from a wire or storage format consumes CPU and memory, and the format may be verbose.
- **Signals:** Serialization or parsing prominent in a CPU profile; large messages in a verbose text format; repeated schema information per message; high allocation during parsing.
- **Preconditions:** Profiling shows serialization is a real share of cost; both ends can change together or a compatible format is negotiated; a schema and its evolution rules exist.
- **Use when:** Message volume or size makes serialization a measured bottleneck on internal interfaces.
- **Avoid when:** The interface is public or externally consumed; compatibility, readability, or debugging matters more than the gain; messages are small or infrequent; Payload Reduction or Compression would be cheaper.
- **Expected effect:** Lower CPU and allocation per message and smaller messages; the gain is limited to the serialization share of total time.
- **Cost and complexity:** Schema management, tooling, version compatibility, loss of human-readable payloads.
- **Consistency and concurrency risks:** Mixed old and new readers during rollout need backward and forward compatibility; type or precision differences can change values.
- **Failure modes:** Incompatible rollout breaking consumers; silent precision loss; unsafe deserialization of untrusted input; gains lost to a slow path elsewhere.
- **Alternatives:** Payload Reduction removes unneeded data and has no format change. Compression (data-processing) shrinks bytes without changing the format. Reusing serializer instances or streaming parsers is a smaller change than a format switch. A format change is an external interface and compatibility change and needs approval (SKILL.md §2 I).
- **Implementation:** Profile first; keep the old format during migration with negotiation or versioning; define schema evolution rules; validate untrusted input at the boundary; benchmark with realistic messages.
- **Stack lookup:** Which serializers and formats do the framework, client, and peers already support and negotiate? Are serializer instances reused, and are streaming or pull parsers available? Which version-specific limits apply?
- **Verification:** Compare CPU time and allocation for serialize and parse on realistic messages (MEASURED), message size (STRUCTURAL), and end-to-end latency to confirm the gain is visible; run compatibility tests across old and new versions.
- **Sources:** None — general principle; no decision-driving external claim.

## Round-trip Reduction

- **Concept:** Reduce the number of request and response exchanges needed to finish an operation.
- **Inefficiency:** Each exchange pays network latency, so many sequential small calls dominate total time.
- **Signals:** Several sequential calls to one service per user action; a client making one call per item or per property; latency grows with call count even when payloads are small.
- **Preconditions:** Calls can be combined or removed; the service can offer a combined operation or the client can drop unneeded calls; failure semantics of the combined call are defined.
- **Use when:** Latency is round-trip bound and calls are independent or can be joined server-side.
- **Avoid when:** The combined call becomes too large or slow; callers need independent failure handling; the service cannot be changed; the calls cannot be combined without losing the contract (overcompensating for chatty I/O by fetching too much data is itself an antipattern, [Azure Extraneous Fetching antipattern](https://learn.microsoft.com/en-us/azure/architecture/antipatterns/extraneous-fetching/)).
- **Expected effect:** Total latency falls roughly with the removed round trips; payload per call grows.
- **Cost and complexity:** New endpoints or query forms, response shaping, versioning of the combined operation.
- **Consistency and concurrency risks:** A combined read is more consistent than separate reads; a combined write needs defined partial-failure semantics; the combined operation may widen lock or transaction scope on the server.
- **Failure modes:** Over-fetching that trades round trips for payload size; combined endpoint failing for all items on one failure; many specialized endpoints to maintain.
- **Alternatives:** Batching (data-processing) groups same-kind calls for one endpoint, while Round-trip Reduction also covers composite endpoints, joined queries, and removing calls. Caching (redundancy) avoids repeat calls. I/O Pipelining overlaps requests rather than removing them. Prefetching (data-processing) hides latency of known next reads.
- **Implementation:** Remove calls whose results are unused; add a batch or composite endpoint with a size cap; use set-based or joined queries; define per-item results and partial failure; keep payload bounded.
- **Stack lookup:** Does the API, ORM, or client already offer batch endpoints, includes, joins, or query composition? Where does the call sequence originate (client, gateway, service), and which hops are remote?
- **Verification:** Count network calls per user action before and after (STRUCTURAL); compare end-to-end latency at realistic network latency (MEASURED); check payload size and partial-failure behavior.
- **Sources:** [Azure Chatty I/O antipattern](https://learn.microsoft.com/en-us/azure/architecture/antipatterns/chatty-io/) — supports: a large number of small network requests is a symptom, and treating remote objects as local can cause too many network round trips.
  - [Azure Extraneous Fetching antipattern](https://learn.microsoft.com/en-us/azure/architecture/antipatterns/extraneous-fetching/) — supports: overcompensating for chatty I/O by retrieving too much data is an antipattern.
