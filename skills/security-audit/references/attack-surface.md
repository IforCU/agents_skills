# Attack Surface Analysis

Use this file in Phase 1 (project analysis) and Phase 2 (audit plan). It turns what the project actually contains into a list of surfaces to verify and a list of surfaces excluded with reasons. Do not classify the project as a "web app" or "CLI" and apply a fixed checklist: derive the surfaces from components, data flows, privileges, and the runtime.

## Project analysis

Record each item with the file or command that shows it. Write "not found" rather than guessing.

| Item | Where to look | Record |
| --- | --- | --- |
| Purpose and main functions | README, entry points, route or command definitions | One line per function that touches data or privileges |
| Languages, frameworks, versions | Manifests, lockfiles, build and runtime config (`scripts/detect_environment.py` lists them) | Name and version with the file that states it |
| Structure and components | Top-level folders, build targets, services, packages | Component list with responsibility |
| Dependencies | Lockfiles, vendored code, container base images, CI actions | Direct and transitive sources; whether a lockfile exists |
| Data flows and trust boundaries | Entry points, handlers, queues, file and network I/O, IPC | Boundary table (below) |
| Inputs and outputs | HTTP routes, CLI arguments, files read, environment variables, messages, UI forms, deserialized data | Each input with who controls it |
| Authentication and authorization | Middleware, guards, decorators, policy files, identity provider config | Mechanism, where it is enforced, what is public |
| Data processing and storage | ORM models, queries, file writes, caches, object stores | Data classes stored and how they are protected |
| External integrations | HTTP clients, SDKs, webhooks, message brokers | Direction, credentials used, response handling |
| Sensitive data | Credentials, tokens, personal data, keys, payment data | Where it enters, is stored, logged, and leaves |
| Runtime and deployment | Dockerfiles, compose files, IaC, service units, CI/CD pipelines | User and privileges, exposed ports, environment |
| Resource use | Loops over input, uploads, parsers, pools, queues, timeouts | Unbounded inputs and missing limits |
| Existing controls | Validation layers, encoders, CSP, rate limits, WAF config, security tests, past audit reports | Control, location, what it covers |

## Protected assets

List what an attacker would want to read, change, or stop. Use these classes and drop the ones that do not apply:

- Data confidentiality, integrity, and availability (name the data, not "data")
- Credentials of users and of the system (passwords, tokens, API keys, signing keys)
- Privileges and access control decisions
- Correct operation of the application and its business functions
- The execution environment and its resources (host, container, CPU, memory, disk)
- Business rules (prices, limits, quotas, workflow order)
- Software components and release artifacts (source, builds, packages, images)

## Trust boundaries

A trust boundary is a point where data or control passes between parties with different privileges or different owners. Record every boundary in one table:

| Boundary | From (trust) | To (trust) | Data or control crossing | Control at the boundary | Evidence |
| --- | --- | --- | --- | --- | --- |
| (example) HTTP API | Internet client (untrusted) | API process (trusted) | JSON body, headers, cookies | Schema validation in middleware, session check | `src/api/middleware.py` |

Check, at each boundary:

- Where untrusted data enters and which code first touches it.
- How identity and privileges are passed onward (tokens, service accounts, ambient process rights).
- Where privilege level changes (login, role checks, `sudo`, setuid, service-to-service calls).
- Which external components are trusted without verification (dependency code, upstream responses, build actions, base images), and whether that trust is stated anywhere.

## Threat modeling

Apply STRIDE to each component and boundary in scope. The six categories come from [Microsoft's threat category list](https://learn.microsoft.com/en-us/azure/security/develop/threat-modeling-tool-threats); the violated property for each follows the STRIDE table in the [OWASP Threat Modeling Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Threat_Modeling_Cheat_Sheet.html). Keep the model at the level of the boundary table; it exists to pick what to verify, not to be a deliverable of its own.

| Category | Property violated | Question at a boundary |
| --- | --- | --- |
| Spoofing | Authentication | Can a caller claim another identity here? |
| Tampering | Integrity | Can data or code be changed in transit, at rest, or before it is used? |
| Repudiation | Accounting (non-repudiation) | Can an action happen without a trustworthy record? |
| Information disclosure | Confidentiality | Can data reach someone who should not see it, including through errors and logs? |
| Denial of service | Availability | Can input or load exhaust a resource or stop the service? |
| Elevation of privilege | Authorization | Can a caller gain rights it was not given? |

Write each threat as one line: component or boundary, STRIDE category, how it would happen, and the surface below it belongs to. A threat without a plausible path in this project is not carried forward. The same cheat sheet frames the process as four questions: what are we working on, what can go wrong, what are we going to do about it, and did we do a good enough job. In this skill the answers are the analysis table, the threat lines, the audit plan, and the report's limits section.

## Surface map

Each surface is verified in exactly one file. Open only the files whose surfaces are present.

| Surface | Guideline name | Verification file |
| --- | --- | --- |
| External Input | 외부 입력 | [input-output](verification/input-output.md) |
| External Output | 외부 출력 | [input-output](verification/input-output.md) |
| Data Processing | 데이터 처리 | [input-output](verification/input-output.md) |
| Error and Exception Handling | 오류 및 예외 처리 | [input-output](verification/input-output.md) |
| Authentication | 인증 | [access-control](verification/access-control.md) |
| Authorization | 인가 | [access-control](verification/access-control.md) |
| State Management | 상태 관리 | [access-control](verification/access-control.md) |
| Data Storage | 데이터 저장 | [data-protection](verification/data-protection.md) |
| Logging and Monitoring | 로깅 및 모니터링 | [data-protection](verification/data-protection.md) |
| Inter-component Communication | 구성 요소 간 통신 | [integration](verification/integration.md) |
| External System Integration | 외부 시스템 연동 | [integration](verification/integration.md) |
| External Dependencies | 외부 의존성 | [supply-chain](verification/supply-chain.md) |
| Software Lifecycle | 소프트웨어 생명주기 | [supply-chain](verification/supply-chain.md) |
| Execution Environment | 실행 환경 | [runtime-configuration](verification/runtime-configuration.md) |
| Configuration and Deployment | 설정 및 배포 | [runtime-configuration](verification/runtime-configuration.md) |
| System Resource Access | 시스템 자원 접근 | [runtime-configuration](verification/runtime-configuration.md) |
| Resource Consumption | 리소스 사용 | [resource-concurrency](verification/resource-concurrency.md) |
| Concurrency and State Change | 동시성 및 상태 변경 | [resource-concurrency](verification/resource-concurrency.md) |
| Business Rules | 비즈니스 규칙 | [business-logic](verification/business-logic.md) |

Secrets committed to source, configuration, or build artifacts are part of Data Storage. Technology-specific weaknesses (a framework's template engine, a database's permission model) are checked inside the surface they affect; when no reference covers the technology, build the criteria from its official security documentation and record the source in the plan.

## Verification file format

Every verification file has the same shape, so it can be read in parts:

- `## Decision table` with the columns Surface, Present when, Key threats, Automated checks, Manual focus. Each Surface cell links to its section.
- One `## <Surface>` section per surface, in the order of the surface map, with these labels in this order: Present when, Threats, Existing controls, Automated checks, Manual checks, Depth by mode, Confirm evidence, False-positive patterns, Common CWE, Sources.
- Present when ends with an "Absent when" sentence that names the evidence for excluding the surface. Threats prefix each threat with its STRIDE category. Depth by mode reads `Quick: ...; Standard: ...; Deep: ...`, and every dynamic check in it is conditional on SKILL.md §6. Manual checks may use sub-bullets.
- Tool categories are written as `Category (catalog)` and must exist in the [tool catalog](tool-catalog.md#categories). Commands are not written in verification files; they are confirmed at use time.
- A surface in another file is referred to as `Surface (file)`, for example `Resource Consumption (resource-concurrency)`.
- Common CWE lists IDs with their official names; do not use entries marked deprecated or whose Vulnerability Mapping is PROHIBITED (categories, groupings) or DISCOURAGED (broad classes); list a more specific child instead.
- Sources hold links only for claims that drive a decision, each checked on the web at its final URL after redirects, written as `[title](url) — supports: claim; claim`, or `None` with a reason. A link used in another label is listed again in Sources. CWE pages may be grouped at the end with `— supports: CWE names`.

## Scoping procedure

1. Identify the components (analysis table).
2. For each component, list inputs, outputs, and privileges.
3. Draw the trust boundaries and data flows (boundary table).
4. Derive threats per surface with STRIDE.
5. Record existing controls that address each threat.
6. Pick tools and tests for the remaining threats ([tool catalog](tool-catalog.md)) and the depth for the audit mode.
7. Record the surfaces in scope, the surfaces excluded, and the reason for each exclusion.
8. When a new surface appears during the audit, add it to the plan, verify it at the current mode's depth, and report the change.

## Scope record

Use this table in the audit plan. Every surface in the map appears once.

| Surface | Status | Reason or evidence | Verification file | Planned checks |
| --- | --- | --- | --- | --- |
| (example) Authentication | In scope | Session login in `src/auth/` | access-control | Manual review of login and reset; SAST (catalog) rules for auth |
| (example) External System Integration | Excluded | No outbound network client in code or dependencies (`detect_environment` output, grep for HTTP clients) | integration | — |
| (example) Business Rules | Out of scope by request | User limited the audit to the API package | business-logic | — |

Status values: In scope, Excluded (surface absent, with evidence), Out of scope by request, Deferred (present but not verifiable now, with the blocker). An excluded surface needs evidence of absence, not an assumption.
