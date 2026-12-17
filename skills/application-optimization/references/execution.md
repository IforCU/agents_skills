# Execution Optimization

Read the decision table first and open only the sections of candidate techniques. Implementation guidance is language-neutral; confirm the project's stack with each card's Stack lookup (SKILL.md §4).

Links verified on 2026-12-17 by fetching each page and confirming the cited statement.

## Decision table

| Technique | Signals | Preconditions | Avoid when | Try first |
| --- | --- | --- | --- | --- |
| [Asynchronous Processing](#asynchronous-processing) | Threads or workers parked waiting on I/O or remote calls; request path waits for work whose result is not needed to respond | Work is wait-dominated or deferrable; a completion, error and cancellation path exists; the program structure can carry results back | Work is CPU-bound; strict sequential semantics needed; result needed before any further step | Remove the unneeded call; batch or cache the call; use the runtime's existing async support |
| [Non-blocking I/O](#non-blocking-io) | Many concurrent connections each holding a thread while idle; thread count tracks connection count | Runtime or library offers readiness- or completion-based I/O; handlers do not block the event or I/O threads | Few connections; handlers do CPU-heavy or blocking work on I/O threads; the stack already multiplexes I/O | Raise a thread or connection cap only after measuring; adopt the runtime's built-in multiplexing |
| [Parallel Processing](#parallel-processing) | Independent items processed one by one; one core busy while others idle; CPU-bound batch with no cross-item dependency | Items are independent; shared state is immutable or safely partitioned; downstream capacity can absorb the concurrency | Tiny work per item; shared mutable state; ordering required; backend already near its limit | Fix the algorithm or remove redundant work; batch; then bounded parallelism |
| [Coroutine](#coroutine) | Callback chains or state machines hand-written to avoid blocking; sequential-looking code needed over many waits | Language or runtime provides coroutines with a scheduler; blocking calls can be avoided inside them | Runtime offers cheaper alternatives already in use; code is CPU-bound; blocking libraries cannot be wrapped | Keep plain blocking code if concurrency is modest; use existing async facilities |
| [Virtual Thread](#virtual-thread) | Thread-per-request code limited by platform thread count; many tasks that mostly wait | Runtime provides lightweight threads; blocking calls cooperate with the runtime scheduler; each task is short or independent | CPU-bound work; code that pins carriers or holds locks across blocking calls; pooling of lightweight threads | Tune platform thread pool only if measured; adopt non-blocking I/O if lightweight threads are unavailable |
| [Pipeline Processing](#pipeline-processing) | Multi-stage processing done item by item with idle stages; stages with different speeds or resources | Stages are separable; item order policy defined; per-stage capacity and queue bounds can be set | One stage dominates; stages share mutable state; total latency of one item is the only goal | Merge or remove stages; batch the slow stage; parallelize the slowest stage |
| [Background Processing](#background-processing) | Slow work (email, reports, indexing) inside the request path; response does not need the result | Result not needed to answer; durable hand-off exists; status or completion mechanism defined | Caller needs the result or atomicity; work cannot be retried safely; no durable queue or failure handling | Make the work faster; defer only the non-critical part; use a synchronous call with a timeout |
| [Event-driven Processing](#event-driven-processing) | Producers call many consumers directly; polling for changes; fan-out coupling between services | Producers and consumers can be decoupled; consumers tolerate delay, duplicates and reordering; event schema owned | Interactions are simple request-response; strong consistency required across parts; team cannot operate asynchronous flows | Direct call or shared database read; scheduled batch if latency is not critical |
| [Task Scheduling](#task-scheduling) | Bursts of work compete at peak; low-priority work delays latency-critical work; fixed-time jobs collide | Tasks have known cost, priority or deadline; there is a controllable executor or queue; run-time windows tolerated | Uniform tiny tasks; no spare off-peak capacity; ordering semantics conflict with reordering | Move heavy jobs off-peak by configuration; separate pools by class of work |
| [Speculative Execution](#speculative-execution) | High tail latency from occasional slow replicas; independent replicas serve the same read | Request is idempotent and side-effect free; replicas are independent; spare capacity and a cancellation path exist | Writes or side effects; backend already saturated or overloaded; slow replicas share a common cause | Fix the cause of the slow tail; timeout and bounded retry; load balancing |

## Asynchronous Processing

- **Concept:** Structure a program so work that waits (I/O, remote calls, deferred results) is started and later resumed on completion instead of holding an execution resource while it waits.
- **Inefficiency:** Threads or workers sit idle during waits, or the response is delayed by work that could finish later or overlap other waits.
- **Signals:** Thread or worker count grows with the number of in-flight remote calls; time is spent blocked rather than computing; independent remote calls issued one after another; slow side work executed before the response is sent.
- **Preconditions:** The work is wait-dominated or deferrable; a completion path, error propagation and cancellation exist; later steps either do not need the result or can be resumed when it arrives.
- **Use when:** Waiting dominates the elapsed time, concurrency is high enough that blocked workers limit capacity, or independent waits can overlap.
- **Avoid when:** The work is CPU-bound, because asynchrony does not make computation faster; execution order or transactional semantics must be strictly sequential; the added control flow makes errors and cancellation harder to reason about than the saving justifies.
- **Expected effect:** Fewer idle execution resources and higher concurrency per worker for wait-heavy work; latency of one request falls only where independent waits now overlap; no gain for computation.
- **Cost and complexity:** Harder control flow, error handling, tracing and testing; context and request scope must be carried across resume points.
- **Consistency and concurrency risks:** Completions can arrive in any order; shared state touched across resume points needs safe access; a caller may finish while its work is still running.
- **Failure modes:** Lost errors from work nobody awaits; unbounded outstanding work; blocking calls inside asynchronous paths that stall the scheduler; cancellation leaving partial effects.
- **Alternatives:** Non-blocking I/O is the same goal at the I/O layer, Coroutine and Virtual Thread are ways to write it in code, and Parallel Processing uses several cores for computation instead of freeing resources during waits. Removing or batching the call is cheaper than any of them. Asynchronous work that must outlive the request becomes Background Processing.
- **Implementation:** Start independent waits together, then join; set a maximum number of in-flight operations, a timeout per operation and a cancellation signal; define partial-failure policy (fail all, collect errors, or degrade); keep blocking calls off the scheduling threads.
- **Stack lookup:** Does the runtime or framework already provide an asynchronous or event-loop model in use here, and where is it configured? What is the default concurrency or thread-pool limit? Which version-specific constraints apply to blocking calls?
- **Verification:** Compare thread count, in-flight operations, throughput and P95/P99 latency under the same load (MEASURED); count sequential waits removed (STRUCTURAL); test timeout, cancellation and partial failure.
- **Sources:** None — general principle; no decision-driving external claim.

## Non-blocking I/O

- **Concept:** Issue I/O so the calling thread is not parked until the operation completes; a small number of threads multiplex many connections via readiness or completion notification.
- **Inefficiency:** One thread per idle connection wastes memory and scheduling capacity.
- **Signals:** Thread count scales with open connections; many threads in a waiting state on sockets or files; thread pool exhaustion while CPU is low.
- **Preconditions:** The runtime or library supports readiness- or completion-based I/O; handlers run short and do not block the I/O threads; backpressure is possible when the peer is slow.
- **Use when:** Connection count is high relative to useful work and threads are the limiting resource.
- **Avoid when:** Concurrency is modest and blocking code is adequate; handlers perform CPU-heavy or blocking work on the I/O threads, which stalls all multiplexed connections; the stack already multiplexes I/O for you.
- **Expected effect:** Lower thread count and memory for many idle connections and higher connection capacity; no change in the speed of a single operation.
- **Cost and complexity:** Different programming model, careful buffer handling, harder debugging, partial reads and writes handled explicitly.
- **Consistency and concurrency risks:** Handlers share a few threads, so a single blocking call delays unrelated requests; per-connection state must not be shared unsafely across callbacks.
- **Failure modes:** Event-loop stalls from blocking or long computation; unbounded write buffers for slow peers; missing timeouts leaving connections open; file descriptor exhaustion.
- **Alternatives:** Asynchronous Processing is the program-level structure built on top, Coroutine and Virtual Thread let the code look sequential over the same mechanism. A larger thread pool is simpler when connection counts are modest. I/O Pipelining (communication) reduces round trips instead of waits.
- **Implementation:** Keep I/O threads for I/O only and hand heavy work to a separate bounded pool; bound write buffers and apply backpressure; set read, write and idle timeouts; cap connections; handle partial reads and writes explicitly.
- **Stack lookup:** Does the server, HTTP client or driver already use non-blocking I/O, and is it the default for the project's version? Where are event-thread counts and connection limits set? Which calls in use are blocking?
- **Verification:** Compare thread count, memory and connection capacity under the same connection load (MEASURED); measure event-loop or I/O-thread delay; check P99 latency and error rate; test slow-peer and timeout behavior.
- **Sources:** None — general principle; no decision-driving external claim.

## Parallel Processing

- **Concept:** Execute independent pieces of work simultaneously on multiple cores, workers or machines.
- **Inefficiency:** Independent work runs serially, leaving available compute idle.
- **Signals:** A loop over independent items with idle cores; CPU-bound batch where one core is saturated; elapsed time scales linearly with item count.
- **Preconditions:** Items have no data dependency or ordering requirement; shared state is immutable or partitioned; per-item work is large enough to outweigh coordination cost; the resources used downstream (database, remote service) can absorb the concurrency.
- **Use when:** CPU-bound or independent I/O work dominates, the serial algorithm is already reasonable, and spare capacity exists.
- **Avoid when:** Work per item is tiny so coordination exceeds the gain; items share mutable state or require ordering; a downstream dependency is already near its limit, so more concurrency only adds contention; a better algorithm or less work would remove the need.
- **Expected effect:** Elapsed time for the parallel portion falls with usable cores, bounded by the serial portion and by contention; CPU use and peak load on shared dependencies rise.
- **Cost and complexity:** Partitioning, result merging, error aggregation, thread-safety review, harder reproducibility and debugging.
- **Consistency and concurrency risks:** Data races on shared state; non-deterministic result ordering; lock contention can erase the gain; partial failure leaves some items done.
- **Failure modes:** Slower than serial because of contention or false sharing; resource exhaustion from unbounded fan-out; one slow item delaying the join; overload of a downstream system.
- **Alternatives:** Asynchronous Processing frees resources while waiting and does not speed up computation; use Parallel Processing for computation and for overlapping independent I/O under a cap. Pipeline Processing overlaps stages instead of items. Reducing work first (Early Exit, Pruning, Incremental Processing in workload) is cheaper and comes first by SKILL.md §3 priority.
- **Implementation:** Partition into independent chunks sized well above coordination cost; cap concurrency at cores for CPU work or at downstream capacity for I/O; give each task a timeout and cancellation; define partial-failure and result-ordering policy; avoid shared mutable state or guard it.
- **Stack lookup:** Does the runtime or framework already offer parallel collections, worker pools or job schedulers in use here? What are their default pool sizes and where are they configured? Are pools shared with other work?
- **Verification:** Compare elapsed time, CPU use and throughput on the same input at several worker counts (MEASURED); check lock contention, downstream load and error rate; verify results equal the serial version (STRUCTURAL for work partitioning).
- **Sources:** None — general principle; no decision-driving external claim.

## Coroutine

- **Concept:** A language-level construct for functions that can suspend at wait points and resume later, scheduled cooperatively on a small number of threads.
- **Inefficiency:** Callback chains or hand-built state machines obscure code written to avoid blocking threads.
- **Signals:** Nested callbacks or chained completions; manual state machines for multistep I/O; code duplicated into blocking and non-blocking versions.
- **Preconditions:** The language or runtime provides coroutines and a scheduler; the libraries used expose suspending or non-blocking operations; blocking calls can be kept out of coroutine threads.
- **Use when:** Many concurrent waits must be expressed in sequential-looking code and the runtime has no cheaper equivalent.
- **Avoid when:** Work is CPU-bound, since suspension does not speed computation; blocking libraries cannot be wrapped and would stall the scheduler; the runtime already provides lightweight threads or the team already runs another model.
- **Expected effect:** Lower thread count and memory per concurrent wait and simpler control flow than callbacks; no speedup for computation.
- **Cost and complexity:** Suspending versus blocking code split in the codebase, scheduler and context semantics, harder stack traces.
- **Consistency and concurrency risks:** Code between suspension points runs atomically only under a single-threaded scheduler; cancellation delivery and thread-local or request context may not follow the coroutine across threads.
- **Failure modes:** Blocking call inside a coroutine starves the scheduler; swallowed cancellation; leaked unstarted or abandoned coroutines; lost context across resume.
- **Alternatives:** Virtual Thread achieves sequential-looking code through runtime-managed lightweight threads without a new function color; Non-blocking I/O is the underlying mechanism; Asynchronous Processing is the program structure. Plain threads are enough when concurrency is low.
- **Implementation:** Bound the number of concurrently running coroutines; scope their lifetime to a parent so cancellation and errors propagate; set timeouts at wait points; run blocking work on a separate bounded pool.
- **Stack lookup:** Does the language or runtime offer coroutines, and which scheduler and thread settings are in use? Which libraries in the project are suspending-friendly and which block? What are the version-specific cancellation and context rules?
- **Verification:** Compare thread count, memory and throughput against the existing model under the same load (MEASURED); detect scheduler stalls and blocked-thread warnings; test cancellation and error propagation.
- **Sources:** None — general principle; no decision-driving external claim.

## Virtual Thread

- **Concept:** Runtime-managed lightweight threads, as offered by some managed runtimes, that are cheap to create and release the underlying OS thread while blocked.
- **Inefficiency:** Thread-per-request code is capped by the number of OS threads, so wait-heavy services must adopt asynchronous styles to scale.
- **Signals:** Thread pool exhaustion with low CPU; requests mostly waiting on I/O; asynchronous rewrites considered only to escape the thread limit.
- **Preconditions:** The runtime provides lightweight threads; blocking operations in use cooperate with the runtime scheduler; tasks are independent and short- or medium-lived; concurrency is high.
- **Use when:** Many concurrent tasks mostly wait and sequential blocking code is preferred.
- **Avoid when:** The work is CPU-bound, since lightweight threads provide scale (throughput) and not speed, and more threads than cores do not help CPU-bound work. Also avoid when code pins the underlying thread during blocking calls (for example by holding a lock or in native calls), which can hurt scalability; and do not pool them, because each is meant to run one task ([JEP 444](https://openjdk.org/jeps/444); one runtime, concept applies to others in similar form). Pinning conditions belong to a specific runtime release and can differ in other versions, so confirm them for the project's version before rejecting on that ground.
- **Expected effect:** Higher throughput at high concurrency for wait-dominated work with code kept sequential; latency of an individual task is unchanged.
- **Cost and complexity:** Runtime version requirement, review of locks and thread-local use, new diagnostic habits for large thread counts.
- **Consistency and concurrency risks:** Much higher concurrency reaches downstream systems and shared resources, which need their own limits; code that assumed a bounded pool for protection loses that protection.
- **Failure modes:** Pinning limiting scalability; downstream overload from unbounded concurrency; thread-local state multiplied across many threads; assuming a pool size limited concurrency.
- **Alternatives:** Coroutine (language construct) and Non-blocking I/O with Asynchronous Processing reach the same goal of not holding an OS thread while waiting, at the cost of changing the code style. A tuned thread pool suffices at modest concurrency. Backpressure (load-control) limits downstream concurrency whatever model is chosen.
- **Implementation:** Create one lightweight thread per task rather than pooling them; limit concurrent use of scarce resources (connections, downstream calls) with an explicit semaphore-like cap, timeouts and cancellation; avoid holding locks across blocking operations; minimize thread-local data.
- **Stack lookup:** Does the project's runtime version offer lightweight threads, and are they enabled for the server or executor in use? Which operations pin the carrier thread in this exact version? Which libraries pin threads or block on native calls? What diagnostics report pinning? Where are downstream limits set?
- **Verification:** Compare throughput, P95/P99 latency, thread count and memory under the same high-concurrency load (MEASURED); check pinning diagnostics and downstream error rate; confirm results unchanged by functional tests.
- **Sources:** [JEP 444: Virtual Threads](https://openjdk.org/jeps/444) — supports: not faster threads, exist for scale not speed; no help for CPU-bound work; pinning when holding monitors or in native calls; should not be pooled.

## Pipeline Processing

- **Concept:** Split processing into stages connected by queues so different items occupy different stages at the same time.
- **Inefficiency:** Items traverse all stages one at a time, leaving stages and their resources idle.
- **Signals:** A multi-step transformation applied item by item; stages use different resources (network, CPU, disk) that sit idle in turn; per-item latency is acceptable but throughput is not.
- **Preconditions:** Stages are separable with a defined item format; ordering policy is defined; per-stage concurrency and queue limits can be set; stages do not need to share mutable state.
- **Use when:** Throughput of a stream or batch matters, stages have comparable cost or distinct resource profiles, and one-item latency is secondary.
- **Avoid when:** A single stage dominates the time, so overlapping others gains little; the system already runs near a shared resource limit; stages need strong shared state or transactions. Throughput is limited by the stage, queue or shared resource with the lowest capacity, and a queue grows without bound if work arrives faster than a stage processes it ([Azure Pipes and Filters](https://learn.microsoft.com/en-us/azure/architecture/patterns/pipes-and-filters)).
- **Expected effect:** Throughput approaches that of the slowest stage; latency of a single item does not improve and may rise because of queueing.
- **Cost and complexity:** Inter-stage queues, bounded buffers, stage-level monitoring, failure and retry handling per stage, harder end-to-end debugging.
- **Consistency and concurrency risks:** Item order can change when a stage runs concurrently; a failed late stage may require undoing effects of earlier stages; each queue is another place for duplicates or loss.
- **Failure modes:** Unbounded queues before a slow stage; one poison item blocking a stage; mismatched stage speeds causing head-of-line blocking; lost items on crash between stages.
- **Alternatives:** Parallel Processing splits across items rather than across stages and combines with a pipeline for the slow stage. I/O Pipelining (communication) overlaps requests on one connection, a different mechanism. Merging cheap stages avoids queue overhead. Background Processing moves the whole chain off the request path.
- **Implementation:** Bound every inter-stage queue and decide the full policy (block, reject, drop); set per-stage concurrency from its cost; define order guarantees; give each stage a timeout, retry limit and dead-letter path; add backpressure to the producer.
- **Stack lookup:** Does the framework already offer stream, pipeline or batch-step abstractions with built-in queues? What are their default buffer sizes and concurrency, and where are they configured? Which version-specific ordering rules apply?
- **Verification:** Compare throughput, per-stage utilization, queue depth and end-to-end P95 latency under the same input (MEASURED); confirm output equals sequential processing; test slow-stage and failure paths.
- **Sources:** [Azure Pipes and Filters pattern](https://learn.microsoft.com/en-us/azure/architecture/patterns/pipes-and-filters) — supports: throughput limited by lowest-capacity stage; queue grows when arrival exceeds processing.

## Background Processing

- **Concept:** Accept a request, hand slow or non-critical work to a separate worker, and respond or continue without waiting for it.
- **Inefficiency:** The response path is delayed by work whose result the caller does not need immediately.
- **Signals:** Email, report generation, indexing or thumbnail work inside the request handler; requests timing out on long operations; peak load causing slow responses for everything.
- **Preconditions:** The caller does not need the result to answer; the hand-off is durable; a status or completion mechanism exists if the caller needs one; the work can be retried safely.
- **Use when:** The slow part is separable from the response and eventual completion is acceptable.
- **Avoid when:** The caller needs the result or atomicity with the request; the work cannot be repeated safely; there is no durable queue, failure handling or monitoring. A message queue is a one-way mechanism, so a task that expects a reply needs a separate response channel ([Azure Queue-Based Load Leveling](https://learn.microsoft.com/en-us/azure/architecture/patterns/queue-based-load-leveling)); and scaling consumers without bounding their combined downstream rate only moves the overload downstream (same source).
- **Expected effect:** Request latency falls by the removed work; peak load is smoothed into the worker's pace; total work and resource use are unchanged and completion is delayed.
- **Cost and complexity:** Queue and worker infrastructure, status tracking, retries, dead-letter handling, monitoring of backlog and age.
- **Consistency and concurrency risks:** The response can report success before the work succeeds; duplicate delivery requires idempotent handlers; consumer instances do not guarantee processing order ([Azure Competing Consumers](https://learn.microsoft.com/en-us/azure/architecture/patterns/competing-consumers)).
- **Failure modes:** Unbounded backlog; poison messages retried forever; lost jobs on crash before durable hand-off; callers polling without limits; silent failures nobody sees.
- **Alternatives:** Event-driven Processing notifies several consumers about a fact rather than handing one job to a worker. Task Scheduling decides when queued or periodic work runs. Asynchronous Processing without durability suits work that does not outlive the request. Making the work itself cheaper, for example with Selective Processing (workload), avoids the hand-off.
- **Implementation:** Persist the job before acknowledging; return an accepted response with a way to check status; bound queue size with an overflow policy; cap worker concurrency to downstream capacity; set retry limit with backoff and jitter, a dead-letter path, idempotent handlers, and a total time budget.
- **Stack lookup:** Does the platform already provide a job queue, scheduler or worker framework, and what are its default retry, visibility-timeout and concurrency settings? Where are they configured? What delivery guarantee does the queue give for the project's version?
- **Verification:** Compare request P95/P99 latency before and after (MEASURED); watch queue depth, job age and failure rate over time; test crash between accept and process, duplicate delivery and poison messages.
- **Sources:** [Azure Queue-Based Load Leveling pattern](https://learn.microsoft.com/en-us/azure/architecture/patterns/queue-based-load-leveling) — supports: queues are one-way, replies need another mechanism; autoscaling consumers without bounding downstream rate moves overload downstream; [Azure Competing Consumers pattern](https://learn.microsoft.com/en-us/azure/architecture/patterns/competing-consumers) — supports: processing order is not guaranteed, handlers should be idempotent, use dead-letter queues.

## Event-driven Processing

- **Concept:** Components communicate by publishing events about things that happened; interested consumers react independently.
- **Inefficiency:** Direct calls or polling couple producers to many consumers and waste work checking for changes.
- **Signals:** A producer calls a growing list of downstream services synchronously; consumers poll for changes; adding a consumer requires changing the producer.
- **Preconditions:** Consumers can act later and independently; they tolerate duplicates, delay and reordering; event schema and ownership are defined; a broker or log with delivery guarantees exists.
- **Use when:** Several independent consumers react to one fact, producers should not wait for them, and eventual consistency is acceptable.
- **Avoid when:** The interaction is a simple request and response, since the overhead of brokers, asynchronous error handling and eventual consistency is not justified; business transactions need strong consistency across parts; the team cannot operate and debug distributed asynchronous flows ([Azure event-driven architecture style](https://learn.microsoft.com/en-us/azure/architecture/guide/architecture-styles/event-driven)).
- **Expected effect:** Producer latency and coupling fall; polling work disappears; end-to-end completion becomes asynchronous and harder to bound.
- **Cost and complexity:** Broker operations, schema evolution, observability across components, replay and ordering handling.
- **Consistency and concurrency risks:** Parts of the system disagree on state until events are processed; consumers see duplicates and out-of-order events; failures in one consumer are invisible to the producer.
- **Failure modes:** Event storms; poison events blocking a consumer; lost events without durable delivery; consumers that depend on undocumented event order; unbounded consumer lag.
- **Alternatives:** Background Processing hands one job to one worker group, while events announce a fact to many consumers. Task Scheduling triggers by time, not by occurrence. A direct call or shared read is simpler for few consumers. Backpressure (load-control) limits consumer overload.
- **Implementation:** Define event contents and versioning; make consumers idempotent and order-tolerant; bound consumer concurrency and queue depth; use retry with backoff, a dead-letter path and replay; monitor lag and failure rate.
- **Stack lookup:** Does the project already use a broker, event bus or framework-level event mechanism, and what delivery guarantee and retention are configured? Where are consumer concurrency and retry set? Which version-specific limits apply?
- **Verification:** Compare producer latency, polling request count (STRUCTURAL) and consumer lag under the same load (MEASURED); test duplicate, out-of-order and failed-consumer scenarios; check end-to-end delay against the requirement.
- **Sources:** [Azure Event-driven architecture style](https://learn.microsoft.com/en-us/azure/architecture/guide/architecture-styles/event-driven) — supports: overhead not justified for simple interactions; poor fit when strong consistency is needed or the team lacks experience operating asynchronous systems.

## Task Scheduling

- **Concept:** Decide when and in what order work runs, using priority, deadline, resource class or time windows, to protect critical work and use spare capacity.
- **Inefficiency:** Work runs at arbitrary times or in arrival order, so heavy or low-priority tasks compete with latency-critical work.
- **Signals:** Periodic jobs colliding at the same minute; batch work slowing interactive traffic; low-priority jobs delaying urgent ones in one queue; idle capacity off-peak.
- **Preconditions:** Tasks have known cost, priority or deadline; a controllable executor, queue or scheduler exists; delayed or reordered execution is acceptable to the business.
- **Use when:** Load varies over time or by class, and moving or prioritizing work reduces interference at acceptable delay.
- **Avoid when:** Tasks are uniform and cheap; no spare off-peak capacity exists; the task order carries meaning that reordering would break; jobs must run at fixed times by contract.
- **Expected effect:** Lower peak load and less interference for critical work; delayed completion for deferred classes; total work is unchanged.
- **Cost and complexity:** Priority and window definitions to maintain, scheduler configuration, monitoring of wait time per class.
- **Consistency and concurrency risks:** Reordering breaks assumptions about sequence; overlapping runs of the same periodic job can double-process; consumer instances do not guarantee order ([Azure Competing Consumers](https://learn.microsoft.com/en-us/azure/architecture/patterns/competing-consumers)); in a multi-instance deployment each instance may fire the same schedule.
- **Failure modes:** Starvation of low-priority classes; priority inversion; missed runs after downtime; thundering start at round times; stale deferred work executed after it is no longer relevant.
- **Alternatives:** Background Processing moves work off the request path, Task Scheduling orders and times it. Event-driven Processing triggers on occurrence rather than time. Separate pools by class of work or Backpressure (load-control) protect critical work without a scheduler.
- **Implementation:** Classify work and give each class its own bounded queue or pool; add jitter to start times; prevent concurrent runs of the same job (lock or lease with expiry); define catch-up policy for missed runs; give deferred tasks a deadline or expiry; limit aging-based starvation.
- **Stack lookup:** Does the platform or framework already provide a scheduler, priority queue or resource classes, and where are cron expressions and pool sizes configured? How are schedules coordinated across instances? Which version-specific defaults apply?
- **Verification:** Compare peak load, critical-path P95/P99 latency and wait time per class before and after under the same workload (MEASURED); check missed and overlapping runs; confirm deferred work completes within its allowed delay.
- **Sources:** [Azure Competing Consumers pattern](https://learn.microsoft.com/en-us/azure/architecture/patterns/competing-consumers) — supports: instances do not guarantee processing order.

## Speculative Execution

- **Concept:** Start extra work before it is known to be needed, such as sending a duplicate request to another replica, and use whichever finishes first.
- **Inefficiency:** Tail latency is dominated by occasional slow replicas or steps, and waiting for the slow one wastes the caller's time.
- **Signals:** P99 far above P50 for calls to replicated services; slowness concentrated on a few random instances; reads of the same data servable from several replicas.
- **Preconditions:** The operation is idempotent and free of side effects; replicas are independent and interchangeable; spare capacity exists; cancellation of the losing request is possible.
- **Use when:** Tail latency matters, the operation is a safe read, and a small, controlled increase in load is acceptable.
- **Avoid when:** The operation has side effects, because hedged requests may execute more than once and hedging is only suitable for methods safe to execute multiple times; naive implementations can add significant load ([gRPC request hedging](https://grpc.io/docs/guides/request-hedging/); one framework, the principle is general). Also avoid when the backend is saturated, because extra requests can worsen an overload ([AWS Builders' Library](https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/)), or when slowness has a common cause shared by all replicas.
- **Expected effect:** Lower P99 latency for the hedged operation; total request count and backend load rise by the fraction of requests that trigger a duplicate.
- **Cost and complexity:** Delay tuning, cancellation plumbing, duplicate-load budgeting, and distinguishing which operations may be hedged.
- **Consistency and concurrency risks:** Duplicate execution of anything with an effect; two replicas may return different versions of data; results arriving after the first must be discarded cleanly.
- **Failure modes:** Retry-like amplification during overload; duplicates on non-idempotent operations; cancellation not honored so both requests run to completion; hedging on every request doubling load.
- **Alternatives:** A timeout with bounded retry is simpler and more conservative. Fixing the cause of slow replicas (garbage collection pauses, hot partitions, noisy neighbors) beats masking it. Load balancing away from slow instances avoids duplicates. Parallel Processing runs different work simultaneously, while speculation runs the same work redundantly.
- **Implementation:** Hedge only idempotent reads; send the duplicate after a delay near a high percentile of normal latency; cap the number of extra requests and enforce a global hedge budget or throttle on failure ratio; cancel losers when a response arrives; stop hedging when the backend signals overload.
- **Stack lookup:** Does the client library, service mesh or gateway already support hedging or tied requests, and is it enabled? Where are hedging delay, attempt cap and throttle configured? Which operations are marked idempotent?
- **Verification:** Compare P95/P99 latency and total backend request count under the same load (MEASURED); measure the extra-request ratio and backend utilization; run an overload test to confirm hedging throttles; test that duplicates never cause a second effect.
- **Sources:**
  - [gRPC: Request hedging](https://grpc.io/docs/guides/request-hedging/) — supports: hedging is a tail-latency technique; naive implementations can add significant load.
  - [gRPC proposal A6: client retries](https://raw.githubusercontent.com/grpc/proposal/master/A6-client-retries.md) — supports: hedged RPCs may execute multiple times and should be enabled only for methods safe to execute multiple times; throttling when the failure ratio grows.
  - [AWS Builders' Library: Timeouts, retries and backoff with jitter](https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/) — supports: a retry can increase load on a system already approaching overload.
