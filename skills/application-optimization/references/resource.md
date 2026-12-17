# Resource Optimization

Read the decision table first and open only the sections of candidate techniques. Implementation guidance is language-neutral; confirm the project's stack with each card's Stack lookup (SKILL.md §4).

Links verified on 2026-12-17 by fetching each page and confirming the cited statement.

## Decision table

| Technique | Signals | Preconditions | Avoid when | Try first |
| --- | --- | --- | --- | --- |
| [Thread Pooling](#thread-pooling) | A thread is created per task or request; thread count grows with load; thread creation shows in profiles | Tasks are short and independent; pool size and queue bound can be set; tasks do not wait on other tasks of the same pool | Tasks block on results of other tasks in the same pool; unbounded task submission; CPU-bound and blocking work share one pool | Use the executor or request pool the runtime or framework already provides; reduce the number of tasks |
| [Connection Pooling](#connection-pooling) | A connection is opened and closed per query or call; setup dominates short calls; connection-limit errors | Server maximum connections and client instance count are known; connections are returned on every path | Sum of all pool maximums exceeds the server limit; pool sized "as large as possible"; connections held during slow non-database work | Reuse the connection within a request; enable the driver's or client's built-in pooling |
| [Buffer Pooling](#buffer-pooling) | Large buffers allocated per request or message; allocation rate or GC pressure tracks buffer churn | Buffer sizes cluster into few classes; ownership and return points are clear; contents can be cleared when required | Buffers hold sensitive data that cannot be cleared; use after return cannot be ruled out; sizes vary widely; allocation is already cheap | Reuse one buffer inside a loop or request; stream instead of buffering whole payloads |
| [Resource Reuse](#resource-reuse) | A costly stateful object is created for every call; construction cost shows in profiles | Object is thread-safe or owned by one thread at a time; per-use state can be reset or kept outside | Object keeps per-use state that cannot be reset; sharing crosses a user or permission boundary | Create once at the owner and pass it in; use a pool if callers need exclusive use |
| [Lazy Initialization](#lazy-initialization) | Costly objects or connections created at startup but rarely used; slow start or large idle memory | Initialization is safe to run later and concurrently; a first-use delay is acceptable; first-use failure is handled | Latency-critical first request; failure must surface at startup; initialization cannot be made thread-safe | Remove the unused resource; initialize eagerly in the background after start |
| [Preallocation](#preallocation) | A collection or buffer of known size grows and is copied repeatedly; many small allocations in a hot loop | Final or typical size is known or estimable; memory for the reservation is available | Size estimate is unreliable and large; many idle instances would each hold a reservation; size comes from untrusted input | Size the collection from the known input count; reuse the structure across iterations |
| [Zero-copy](#zero-copy) | Data is copied between buffers or between kernel and user space only to be forwarded unchanged | No transformation, inspection, or encryption is needed in the application; platform and endpoints support it | Data must be modified, compressed, or encrypted in the application; platform restricts source or target types; source changes during transfer | Pass slices or views instead of copies; stream in chunks |
| [Resource Lifecycle Management](#resource-lifecycle-management) | Handles, connections, or streams not closed on error paths; open-handle count or memory climbs; pool exhaustion after errors | Every acquisition has one clear owner; release can be placed on all exit paths | Release left to garbage collection for scarce resources; ownership shared with no single releaser | Use the language's scoped-release construct; shorten resource lifetime |
| [Lock Granularity](#lock-granularity) | One coarse lock guards unrelated data; I/O inside a critical section; high lock wait time | Contention on the lock is measured; guarded data can be partitioned along invariants; a lock order is defined if several locks are needed | An invariant spans the data that would be split; several locks taken in varying order; contention is not the bottleneck | Shorten the critical section; move I/O and slow work outside the lock |
| [Lock Striping](#lock-striping) | One lock on a large keyed collection is contended; operations touch single keys independently | Operations are per key; keys spread evenly over stripes; stripe count can be fixed | Operations span keys or need consistent size or iteration; keys skewed to a few hot entries; contention is low | Use a concurrent collection from the runtime; reduce shared writes |

## Thread Pooling

- **Concept:** Keep a bounded set of worker threads that take tasks from a queue so threads are reused instead of created per task.
- **Inefficiency:** Creating a thread per task costs creation time and memory, and unbounded thread counts cause scheduling overhead and exhaustion.
- **Signals:** A thread is started per request or task; thread count tracks load without a ceiling; many threads are runnable at once on few cores; thread creation appears in profiles.
- **Preconditions:** Tasks are short or well bounded and mostly independent; pool size and queue bound can be configured; a rejection policy exists for overflow.
- **Use when:** Task rate is high, tasks are short, and thread creation or unbounded thread counts are measured costs.
- **Avoid when:** Tasks wait on results of other tasks that need the same pool, because all workers can end up waiting on work that cannot start ([Python concurrent.futures](https://docs.python.org/3/library/concurrent.futures.html)); CPU-bound and blocking I/O work share one pool and starve each other; submission has no bound.
- **Expected effect:** Lower thread creation cost and a bounded thread count; throughput improves only if threads were the bottleneck, and latency can rise when tasks queue.
- **Cost and complexity:** Size tuning, a queue and rejection policy, shutdown handling, and context propagation across reused threads.
- **Consistency and concurrency risks:** A task that waits on another task's result can deadlock when the pool has no free worker to run the awaited task ([Python concurrent.futures](https://docs.python.org/3/library/concurrent.futures.html)); thread-local state leaks between tasks on reused threads.
- **Failure modes:** Pool exhaustion when tasks block (starvation); an unbounded queue hiding overload and growing memory; tasks lost silently on shutdown; a long task monopolizing a worker.
- **Alternatives:** Sizing differs by work type: CPU-bound pools stay near the core count, while pools for I/O waiting can be larger but must stay within downstream capacity. Separate pools isolate classes of work (Bulkhead in load-control). Parallel Processing (execution) covers decomposing work; Bounded Queue (load-control) covers the submission bound. Asynchronous I/O avoids holding a thread while waiting.
- **Implementation:** Use a fixed maximum size chosen from work type and measured utilization; bound the queue and define overflow behavior (block, reject, or run in the caller); name threads; never wait inside a task on work submitted to the same pool; drain and stop on shutdown; export active, queued, and rejected counts.
- **Stack lookup:** Does the runtime or framework already provide an executor or request-thread pool, and what are its default size, queue, and rejection policy for this version? Where is it configured? Is a separate pool already used for blocking calls?
- **Verification:** Compare thread count, queue depth, task wait time, and P95/P99 latency before and after under the same load (MEASURED); count thread creations (STRUCTURAL); test saturation, rejection, and shutdown behavior.
- **Sources:** [Python concurrent.futures documentation](https://docs.python.org/3/library/concurrent.futures.html) — supports: callables in a thread pool that wait on other futures can deadlock (one runtime's documentation, the principle is general).

## Connection Pooling

- **Concept:** Maintain a bounded set of open connections to a server and lend them to callers instead of opening one per use.
- **Inefficiency:** Connection setup (network handshake, authentication, session state) is repeated for every short operation.
- **Signals:** A connection is opened and closed around each query or call; setup time is a large share of short-call latency; the server shows many short-lived sessions.
- **Preconditions:** The server's maximum connections and the number of client instances are known; every acquired connection is returned on all paths; session state can be reset between borrowers.
- **Use when:** Calls are frequent and short, and connection setup or churn is a measured share of latency or server load.
- **Avoid when:** The sum of all pool maximums across instances exceeds what the server accepts; one database sizes shared resources from its maximum connection setting, with a default typically around 100 ([PostgreSQL connection settings](https://www.postgresql.org/docs/current/runtime-config-connection.html)). Also avoid sizing the pool as large as possible, since beyond the server's useful concurrency more threads or connections slow work instead of speeding it ([HikariCP pool sizing](https://github.com/brettwooldridge/HikariCP/wiki/About-Pool-Sizing)), and avoid holding connections during slow non-database work.
- **Expected effect:** Fewer connection setups and lower per-call latency for short calls; throughput is capped by the server's real concurrency, so a bigger pool does not raise it past that point.
- **Cost and complexity:** Sizing across all instances, acquisition timeout and leak handling, validation of idle connections, behavior with proxies or session state.
- **Consistency and concurrency risks:** Session state (transactions, settings, temporary objects) can leak to the next borrower if not reset; an unreleased connection removes capacity, and when the pool is exhausted other users cannot reach the resource ([CWE-772](https://cwe.mitre.org/data/definitions/772.html)).
- **Failure modes:** Pool exhaustion from leaks or long holds; many instances each opening a full-size pool and exhausting the server; threads waiting on acquisition without a timeout; stale connections after a server restart.
- **Alternatives:** Connection Reuse (communication) keeps one connection or session alive across calls without a shared bounded pool; for a single-user client or a multiplexed protocol it may be enough. An external connection pooler can concentrate many clients onto few server connections. Fewer queries through Batching (data-processing) reduce the need for connections.
- **Implementation:** Set a maximum size derived from server capacity divided across instances, a minimum idle count, an acquisition timeout, a maximum connection lifetime and idle timeout, and leak detection; return connections on every exit path; reset session state on return; keep transactions short; export in-use, idle, waiting, and timeout counts.
- **Stack lookup:** Does the driver, ORM, framework, or platform already pool connections, and with which defaults for size, timeout, and lifetime in this version? Where is the maximum set, and how many instances run? What is the server's connection limit?
- **Verification:** Compare connection opens per request (STRUCTURAL) and P95/P99 latency (MEASURED) before and after; watch pool wait time, in-use count, timeouts, and server connection count at peak instance count; test exhaustion and leak behavior.
- **Sources:**
  - [PostgreSQL: Connection settings](https://www.postgresql.org/docs/current/runtime-config-connection.html) — supports: server maximum connections is bounded, sizes server resources, and defaults to about 100 (one database, not a general default).
  - [HikariCP: About pool sizing](https://github.com/brettwooldridge/HikariCP/wiki/About-Pool-Sizing) — supports: threads beyond the core count slow work rather than speed it, so smaller pools are often better (one library's guidance).
  - [CWE-772](https://cwe.mitre.org/data/definitions/772.html) — supports: unreleased database connections can exhaust the pool and deny other users.

## Buffer Pooling

- **Concept:** Keep reusable buffers and lend them out instead of allocating a new one per use.
- **Inefficiency:** Allocating and discarding large or numerous buffers creates allocation cost and memory-management pressure.
- **Signals:** Large buffers allocated per request, message, or read; allocation rate or GC time that tracks buffer churn; large-object or native allocation in hot paths.
- **Preconditions:** Buffer sizes cluster into few classes; ownership and the return point are clear; buffers can be cleared or overwritten before reuse when contents are sensitive.
- **Use when:** Profiling shows buffer allocation or its memory-management cost on a hot path, and allocation is not already cheap in this runtime.
- **Avoid when:** A buffer may still be referenced after return, so a later borrower reads or overwrites data in use; buffers hold sensitive data that cannot be cleared, because a resource made available for reuse without clearing exposes its prior contents ([CWE-226](https://cwe.mitre.org/data/definitions/226.html)); sizes vary widely so the pool holds mostly wasted space.
- **Expected effect:** Lower allocation rate and memory-management work on the measured path; resident memory rises by the pool's retained size.
- **Cost and complexity:** Ownership discipline, return on all paths, size classes, a retention cap, and clearing cost.
- **Consistency and concurrency risks:** Use after return corrupts another request's data; data from one request can appear in another when buffers are not cleared (CWE-226 above); returning the same buffer twice hands it to two owners.
- **Failure modes:** Buffers never returned (pool drains into plain allocation); a pool that retains peak memory forever; double return; oversized buffers kept for tiny uses.
- **Alternatives:** Resource Reuse is the general form for costly objects; reusing one buffer inside a loop needs no pool. Streaming (data-processing) or Chunking (data-processing) removes the large buffer. Zero-copy avoids the buffer when data is only forwarded. Preallocation sizes a single buffer rather than recycling many.
- **Implementation:** Use a few size classes with a maximum retained count and total bytes; clear or overwrite on return when contents are sensitive; one owner at a time with an explicit return point; reject foreign or double returns; drop buffers above a size limit instead of retaining them; export hit, miss, and retained-size counts.
- **Stack lookup:** Does the runtime, I/O framework, or serializer already pool buffers, and is it enabled by default in this version? Where are sizes and limits configured? Is the allocator or garbage collector already cheap for short-lived buffers?
- **Verification:** Compare allocation rate (bytes per request, STRUCTURAL), GC or memory-management time, P95/P99 latency (MEASURED), and retained memory before and after; test that a reused buffer never exposes the previous request's data.
- **Sources:** [CWE-226: Sensitive Information in Resource Not Removed Before Reuse](https://cwe.mitre.org/data/definitions/226.html) — supports: making a resource available for reuse without clearing its contents exposes prior information.

## Resource Reuse

- **Concept:** Create a costly stateful object once and use it for many operations instead of constructing it each time.
- **Inefficiency:** Objects that wrap expensive resources (clients, parsers, compiled patterns, sessions) are rebuilt on every call.
- **Signals:** A client, formatter, compiled expression, or session is constructed inside a loop or per request; construction appears in profiles; repeated connection setup from per-call clients.
- **Preconditions:** The object is thread-safe or used by one owner at a time; per-use state can be reset or kept outside the object; its lifetime is bounded by an owner.
- **Use when:** Construction is costly relative to use and the object is safe to share across the intended callers.
- **Avoid when:** The object keeps per-use state that cannot be reset; sharing would cross a user, tenant, or permission boundary; the object is not thread-safe and callers are concurrent. Creating a new instance of a class meant to be shared on every request can hurt performance, for example per-request creation of an HTTP client ([Azure Improper Instantiation](https://learn.microsoft.com/en-us/azure/architecture/antipatterns/improper-instantiation/)).
- **Expected effect:** Fewer constructions and less setup work per call; memory is held for the shared object's lifetime.
- **Cost and complexity:** Lifetime and ownership decisions, thread-safety review, reset logic, and configuration changes that affect every user of the shared object.
- **Consistency and concurrency risks:** A shared object with mutable state causes cross-request interference; a long-lived object may hold stale configuration, credentials, or name resolution.
- **Failure modes:** Shared state corrupted by concurrent use; stale credentials or addresses in a never-refreshed object; resources held by an owner that never releases them.
- **Alternatives:** Pooling (Thread Pooling, Connection Pooling, Buffer Pooling) fits when concurrent callers each need exclusive use of an instance; Resource Reuse fits when one thread-safe instance serves all callers. Result Reuse (redundancy) reuses computed values rather than objects. Connection Reuse (communication) is the network-level case.
- **Implementation:** Create the object at an owner scope (application, component, or request); make it immutable or thread-safe; refresh it on a defined schedule if it holds credentials or addresses; dispose it at the end of the owner's lifetime.
- **Stack lookup:** Does the framework's dependency injection, client factory, or runtime already manage shared instances and lifetimes? What is the default scope? Which version-specific refresh behavior (credentials, name resolution) applies?
- **Verification:** Count constructions per request (STRUCTURAL); compare per-call latency and resource counts (sockets, handles) before and after (MEASURED); run concurrency tests for cross-request interference.
- **Sources:** [Azure Improper Instantiation antipattern](https://learn.microsoft.com/en-us/azure/architecture/antipatterns/improper-instantiation/) — supports: repeatedly creating an instance meant to be shared hurts performance; a shareable thread-safe wrapper should be a shared instance or pool.

## Lazy Initialization

- **Concept:** Delay creating or loading a resource until the first time it is needed.
- **Inefficiency:** Resources initialized at startup but rarely or never used cost startup time and idle memory.
- **Signals:** Slow application start from creating many components; large idle memory from objects some deployments never use; connections opened that stay idle.
- **Preconditions:** Initialization can safely run at first use and under concurrent first uses; a slower first request is acceptable; initialization failure at first use is handled.
- **Use when:** A significant share of runs never need the resource, or startup time and memory matter more than first-use latency.
- **Avoid when:** The first request is latency-sensitive; initialization failure must be detected at startup; initialization cannot be made thread-safe; the resource is used on nearly every run anyway.
- **Expected effect:** Shorter startup and lower idle memory when the resource is often unused; the cost moves to the first use.
- **Cost and complexity:** Thread-safe initialization logic, error handling at first use, and harder reasoning about when side effects occur.
- **Consistency and concurrency risks:** Two threads can initialize at once and create duplicates or observe a half-built object unless initialization is synchronized or published safely; a failed first initialization may be cached or retried inconsistently.
- **Failure modes:** First-request latency spikes or timeouts; initialization errors surfacing in production traffic instead of at deploy; repeated attempts after failure; deadlock when one lazy resource depends on another in a cycle.
- **Alternatives:** Lazy Evaluation (workload) defers computing a value, while this defers creating a resource; the two combine but carry different risks. Eager initialization with a background warm-up avoids the first-request delay. Removing the unused resource is simpler. Preallocation is the opposite choice.
- **Implementation:** Initialize through one guarded path so only one thread builds the resource and others wait or reuse the result; use safe publication; define a timeout and failure policy; optionally trigger a background warm-up after start.
- **Stack lookup:** Does the framework or runtime already offer lazy component or module loading, and what is its default? Where is it configured? Which version-specific thread-safety guarantees apply?
- **Verification:** Compare startup time and idle memory before and after (MEASURED); measure first-use latency separately from steady-state P95/P99; test concurrent first use and initialization failure.
- **Sources:** None — general principle; no decision-driving external claim.

## Preallocation

- **Concept:** Reserve memory or capacity up front, sized from known or estimated needs, so growth and repeated small allocations are avoided.
- **Inefficiency:** Collections or buffers that grow incrementally are reallocated and copied repeatedly, and many small allocations add overhead.
- **Signals:** A collection built from a known number of items starts empty and grows; repeated resizing visible in profiles; many small short-lived allocations in a hot loop.
- **Preconditions:** The final or typical size is known or reasonably estimable; memory for the reservation is available; the reservation lifetime is bounded.
- **Use when:** The size is known from the input and growth or allocation cost is measurable.
- **Avoid when:** The size estimate is unreliable and the reservation is large, so memory is wasted or exhausted; many instances would each hold an unused reservation; the structure is small or short-lived so the saving is negligible; the size comes from untrusted input.
- **Expected effect:** Fewer reallocations and copies and a lower allocation count; peak memory can rise if the estimate is too high.
- **Cost and complexity:** Size estimation logic, a cap for untrusted sizes, and coupling the code to an expected data volume.
- **Consistency and concurrency risks:** A reservation sized from untrusted input is a memory-exhaustion vector; memory reserved but not filled stays held longer than needed; stale size constants drift from real data.
- **Failure modes:** Over-reservation wasting memory across many instances; an under-estimate still causing regrowth; out-of-memory from a very large requested capacity; confusing capacity with length.
- **Alternatives:** Buffer Pooling reuses buffers across operations rather than sizing one. Resource Reuse keeps a structure alive across iterations. Streaming (data-processing) avoids holding all data. Default growth is the right choice when sizes are small.
- **Implementation:** Reserve from a known count or a measured typical size; cap at a configured maximum; take the size from trusted metadata only; release or shrink after use if the reservation is large and long-lived.
- **Stack lookup:** Does the language's collections or I/O library offer a capacity or reserve option, and what are its growth defaults in this version? Does the runtime already pre-size for common cases?
- **Verification:** Count allocations or reallocations on the path (STRUCTURAL); compare allocation rate, GC or memory-management time, and peak memory under representative sizes (MEASURED).
- **Sources:** None — general principle; no decision-driving external claim.

## Zero-copy

- **Concept:** Move data between source and destination without copying it through intermediate application buffers, for example by letting the kernel transfer it directly.
- **Inefficiency:** Data that is only forwarded is copied several times between kernel and user space or between buffers, wasting CPU and memory bandwidth.
- **Signals:** A file or buffer is read fully into application memory only to be written to a socket or another file unchanged; repeated buffer-to-buffer copies on a hot path; high CPU in copy routines.
- **Preconditions:** The application does not need to inspect, transform, compress, or encrypt the bytes; the platform and both endpoints support the transfer mechanism; the source stays stable during transfer.
- **Use when:** Large volumes are forwarded unchanged and copy cost is the measured bottleneck.
- **Avoid when:** The application must modify, compress, or encrypt the data, so the copy is needed anyway and zero-copy can cover only the untouched part; the mechanism restricts source or target types, as one operating-system call requires an input that supports memory-mapping-style operations and cannot be a socket ([Linux sendfile(2)](https://man7.org/linux/man-pages/man2/sendfile.2.html)); correctness depends on the source not changing mid-transfer.
- **Expected effect:** Less CPU and memory bandwidth per byte forwarded; benefits grow with data size and are small for small payloads.
- **Cost and complexity:** Platform-specific paths, a fallback for unsupported cases, and restrictions that complicate code and testing.
- **Consistency and concurrency risks:** If a file is modified while being sent, the recipient may receive inconsistent content; views into shared buffers can be mutated by another owner.
- **Failure modes:** Silent fallback to copying on unsupported paths so no gain appears; partial transfers not handled; data exposure when a shared buffer view outlives its owner; a transformation added later invalidating the design.
- **Alternatives:** Streaming in chunks bounds memory but still copies. Passing slices or views reduces in-process copies. Changing what is sent (data-processing, communication) can beat changing how it is copied. If transformation or encryption is needed, restrict zero-copy to the untouched segments only.
- **Implementation:** Use the platform's direct-transfer facility only on paths with no transformation; handle partial transfers by looping on the returned count; fall back to chunked copy when unsupported; keep the source stable or documented as such; confine view lifetimes to the owner.
- **Stack lookup:** Does the web server, proxy, framework, or I/O library already use direct transfer for static or proxied content, and is it enabled in this version? Does TLS or compression in the stack force a copy anyway?
- **Verification:** Compare CPU time per transferred byte, copy count (STRUCTURAL), and throughput under the same payload sizes (MEASURED); confirm transferred content matches byte for byte; test the fallback path.
- **Sources:** [Linux sendfile(2) manual page](https://man7.org/linux/man-pages/man2/sendfile.2.html) — supports: in-kernel copying is more efficient than read and write, and the input must support memory-mapping-style operations (one operating system's call, not a general rule).

## Resource Lifecycle Management

- **Concept:** Give every acquired resource a clear owner and guarantee release on all exit paths, including errors, timeouts, and cancellation.
- **Inefficiency:** Resources held longer than needed or never released consume handles, memory, and connections and eventually cause failures that look like performance problems.
- **Signals:** Open-handle, connection, or memory counts that climb over time; pool exhaustion after errors; cleanup code only on the success path; scarce resources released by finalizers or garbage collection.
- **Preconditions:** Each acquisition has one identifiable owner; release can be placed on all exit paths; acquisition and release are visible in the same scope or through a defined owner.
- **Use when:** Leaks or exhaustion are observed, or the code acquires scarce resources (connections, handles, locks, threads).
- **Avoid when:** Release is left to garbage collection for scarce non-memory resources; ownership is shared across components with no single releaser; cleanup code can fail and mask the original error without handling.
- **Expected effect:** Stable handle and memory counts over time and fewer exhaustion failures; little direct throughput change unless leaks were degrading the system.
- **Cost and complexity:** Discipline in code structure, tests for error paths, and refactoring to make ownership explicit.
- **Consistency and concurrency risks:** Double release or release while another thread still uses the resource; release-order mistakes when resources depend on one another; cancellation arriving mid-acquisition.
- **Failure modes:** Leaks on exception paths exhaust the resource, and a leaked connection can drain a pool until other users are denied access ([CWE-772](https://cwe.mitre.org/data/definitions/772.html)); cleanup exceptions hide the root cause; resources kept alive by references in caches or listeners.
- **Alternatives:** Use the language's scoped-release construct instead of manual release; shorten lifetimes instead of tracking long ones; timeouts and maximum lifetimes bound leaks that cannot be fixed immediately. Pool leak detection (Connection Pooling) reports offenders rather than preventing them.
- **Implementation:** Acquire and release in the same scope where possible; release in reverse order of acquisition; handle failure inside release; put maximum lifetimes and leak detection on pooled resources; stop and drain on shutdown.
- **Stack lookup:** Does the language or framework provide scoped release or managed lifetimes, and does the project use them for these resources? Do pools or servers already report leaks or enforce lifetimes, and with what defaults in this version?
- **Verification:** Monitor open handles, connections, threads, and memory over a long soak test with injected failures and cancellations (MEASURED); count unreleased resources after error-path tests (STRUCTURAL); confirm the pool in-use count returns to baseline.
- **Sources:** [CWE-772: Missing Release of Resource after Effective Lifetime](https://cwe.mitre.org/data/definitions/772.html) — supports: leaked database connections can exhaust the pool and deny other users.

## Lock Granularity

- **Concept:** Choose how much data one lock protects: coarse locks are simple, fine-grained locks allow more concurrency.
- **Inefficiency:** An overly broad lock serializes work that could run in parallel and holds other threads while slow work happens inside it.
- **Signals:** One lock guards unrelated fields or a whole collection; high lock wait time; I/O, network calls, or heavy computation inside a critical section; throughput fails to scale with threads.
- **Preconditions:** Contention on the lock is measured as the bottleneck; the guarded data can be partitioned along invariants; if several locks are needed, a global acquisition order can be defined.
- **Use when:** Profiling shows threads waiting on one lock and the protected data splits into independent parts.
- **Avoid when:** An invariant spans the data that would be split; several locks must be taken and no consistent order can be enforced; contention is not the measured bottleneck; a shorter critical section would solve it.
- **Expected effect:** Lower lock wait time and better throughput scaling with thread count when contention was the limit; no effect otherwise.
- **Cost and complexity:** More locks to reason about, ordering rules, harder review and testing, and a larger risk of subtle races.
- **Consistency and concurrency risks:** With several locks, threads acquiring them in different orders can deadlock; the best defense is to acquire locks on multiple objects in a consistent order ([PostgreSQL explicit locking](https://www.postgresql.org/docs/current/explicit-locking.html)); finer locks can miss invariants that span partitions.
- **Failure modes:** Deadlock from inconsistent order; lost atomicity of multi-field updates; lock overhead exceeding the saving; contention moving to another lock.
- **Alternatives:** Shorten the critical section and move I/O out of it before splitting locks. Lock Striping splits one keyed collection into fixed stripes. Immutable data, per-thread data, or message passing remove sharing. Read-write locks help when reads dominate.
- **Implementation:** Keep critical sections free of I/O and blocking calls; split only along independent invariants; document and enforce one acquisition order; use acquisition timeouts where supported; export lock wait and hold times.
- **Stack lookup:** Does the runtime or library provide concurrent structures or lock-free primitives that already fit? What contention diagnostics does the platform offer (lock profiling, thread dumps)? Are there version-specific lock implementations or fairness defaults?
- **Verification:** Compare lock wait time, throughput by thread count, and P95/P99 latency before and after under concurrent load (MEASURED); run stress tests for deadlock and invariants; count calls made while holding the lock (STRUCTURAL).
- **Sources:** [PostgreSQL: Explicit Locking, Deadlocks](https://www.postgresql.org/docs/current/explicit-locking.html) — supports: acquiring locks on multiple objects in a consistent order is the best defense against deadlock (database locks; the principle is general).

## Lock Striping

- **Concept:** Split one lock over a keyed collection into a fixed number of locks, each guarding a subset of keys chosen by hashing.
- **Inefficiency:** A single lock on a large collection makes independent per-key operations wait for each other.
- **Signals:** One lock on a large map or table shows high contention; operations touch single keys independently; throughput does not rise with more threads.
- **Preconditions:** Operations are per key; keys hash evenly across stripes; the number of stripes can be chosen up front; operations that span keys can be redesigned or accept weaker guarantees.
- **Use when:** Measured contention is on one collection lock and most operations touch one key.
- **Avoid when:** Operations span several keys or need a consistent whole-collection view (total size, iteration, snapshot); keys concentrate on a few hot entries so one stripe stays contended; contention is low; a ready concurrent collection already provides this.
- **Expected effect:** Lower lock wait and better throughput scaling when keys are spread evenly; no gain for a hot key.
- **Cost and complexity:** Stripe count tuning, multi-stripe operations that need ordered acquisition, and harder reasoning than with one lock.
- **Consistency and concurrency risks:** Whole-collection operations (size, iteration, clear) either lock all stripes in a fixed order or return results that are not a consistent snapshot; multi-key updates across stripes can deadlock without ordering or break invariants.
- **Failure modes:** Hot-key skew defeating the split; deadlock on multi-stripe acquisition; approximate size or iteration results used as exact; memory overhead from many locks.
- **Alternatives:** Lock Granularity covers the general choice of lock scope and is the first step. A concurrent collection from the runtime is simpler than a custom striped structure. Sharding data across processes or instances generalizes the idea. Per-thread accumulation with periodic merge removes shared writes.
- **Implementation:** Choose the stripe from a hash of the key; set a fixed stripe count from expected concurrency; acquire several stripes in index order for multi-key operations; document that size and iteration are approximate or lock everything; export per-stripe contention.
- **Stack lookup:** Does the standard library or framework offer a concurrent map or cache that already partitions locking, and what consistency does it document for size and iteration in this version? Where is the concurrency level configured?
- **Verification:** Compare lock wait time and throughput by thread count with a realistic key distribution, including hot keys (MEASURED); test multi-key operations for deadlock and invariants; check that whole-collection results meet the documented guarantee.
- **Sources:** None — general principle; no decision-driving external claim.
