# Finding Validation

Use this file in Phase 4 (deep verification) and Phase 5 (report). A tool result is a candidate, not a vulnerability. Each candidate gets a status, an evidence label, and a risk rating, each with its reason.

## Validation questions

Answer every question that applies, citing the file, line, configuration value, or run output that answers it. "Unknown" is a valid answer and keeps the finding below Confirmed.

| Question | What to check |
| --- | --- |
| Is the code reachable on a real execution path? | Call path from an entry point (route, command, job, message handler) to the flagged line; dead code, test-only code, feature flags, build exclusions |
| Can untrusted input reach it? | Who controls each value on the path: remote user, authenticated user, operator, configuration, constant |
| What preconditions are needed? | Authentication level, role, configuration, platform, timing, prior state |
| Does an existing control block it? | Validation, encoding, parameterization, authorization middleware, sandbox, network policy; where the control is enforced and whether every path passes through it |
| Is exploitation realistic? | Attacker position, complexity, need for user interaction, whether a public technique exists |
| What is affected? | Confidentiality, integrity, availability of named data and functions; blast radius (one user, one tenant, all users, host) |
| Does it combine with another finding? | Chains such as information disclosure enabling authentication bypass, or SSRF reaching an internal admin interface |
| How far does the impact extend? | Other components, tenants, environments, or credentials reachable from the affected one |
| Would the fix affect function or performance? | Callers that rely on current behavior, compatibility, migration, cost of the control |

## Status

| Status | Required evidence | Not enough |
| --- | --- | --- |
| Confirmed | VERIFIED: a reproduction in the isolated environment, or a direct reading of code or configuration that shows the path from untrusted input to the impact with no blocking control | A tool result alone; a matching pattern without a path |
| Potential | The path or impact is plausible but at least one validation question is unknown; state which | — |
| False Positive | VERIFIED evidence that the tool is wrong: the flagged pattern is not what it looks like, the code is never built or shipped, the input is a constant, or the advisory does not apply to the installed version or platform | Absence of evidence; "looks fine" |
| Mitigated | The weakness exists, but a named control blocks the path; give the control, where it is enforced, and that every path passes through it | A control that exists somewhere but is not shown on this path |
| Unverified | A planned check could not run or could not decide (tool missing, approval declined, no isolated environment); name the blocker | — |
| Fixed | A Confirmed, Potential, or Mitigated finding was changed with approval and the same check (tool rerun, reproduction test) no longer shows it | A code change without rerunning the check |

Transitions:
- Normalized tool results start with an empty status. Every finding in the report has a status.
- Potential moves to Confirmed, False Positive, or Mitigated only when the missing answer is found. It moves to Unverified when the check that would answer it cannot run.
- Fixed is only set in Phase 7. A fix that changes the finding into a different weakness creates a new finding.
- Status and risk are separate. A Potential finding can be rated High; a Confirmed finding can be Low.

## Evidence labels

| Label | Meaning | Example |
| --- | --- | --- |
| VERIFIED | Reproduced, or seen directly in code, configuration, or run output | "Route `/export` calls `build_query(user_input)` with string concatenation; no ORM or parameter binding on that path (`src/export.py:41`)" |
| TOOL | Reported by a tool and not yet checked | "SAST rule `sql-injection` at `src/export.py:41`" |
| INFERENCE | The agent's reasoning without direct confirmation | "The same helper is probably used by the import job" |

Label each statement in the finding, not only the finding as a whole. Do not upgrade TOOL or INFERENCE to VERIFIED by restating it.

## Risk rating

Rate each finding with impact and likelihood, then adjust for exposure and controls. Write the reason in one or two lines. This matrix is this skill's convention, following the likelihood-and-impact structure (Risk = Likelihood × Impact) and the severity matrix of the [OWASP Risk Rating Methodology](https://community.owasp.org/OWASP_Risk_Rating_Methodology); deviate when the reason is stated.

| Impact \ Likelihood | High | Medium | Low |
| --- | --- | --- | --- |
| High | Critical or High | High | Medium |
| Medium | High | Medium | Low |
| Low | Medium | Low | Low |

- **Impact:** High when it exposes or alters sensitive data at scale, gives control of the system or other users' accounts, or stops a core function. Medium when it is limited to one user, partial data, or degraded service. Low when the effect is minor or needs another flaw to matter.
- **Likelihood:** High when an unauthenticated remote attacker can trigger it with low complexity. Medium when it needs an account, a specific configuration, or user interaction. Low when it needs local or privileged access, rare conditions, or insider knowledge.
- **Critical** is reserved for high impact with high likelihood and broad exposure (internet-facing, no authentication, many users or the whole system affected).
- **Informational** is for hardening gaps with no direct security impact on their own. Record them; do not inflate them.
- Lower the rating when a control limits the path (and the status is Mitigated), and say so. Raise it when findings combine.

### CVSS

Use CVSS only as an input. When an advisory provides a score, record the CVSS version and vector with it. The [FIRST CVSS v4.0 specification](https://www.first.org/cvss/v4.0/specification-document) says the Base Score reflects a vulnerability's severity from its intrinsic characteristics, and that Threat and Environmental metrics are needed to make it an input to an organization's own risk assessment. An advisory's base score therefore does not include this project's exposure or controls; the project's rating comes from the matrix above and may differ from it. When you calculate a score yourself, state the version and the vector string.

## Dependency findings

- A vulnerable version in a lockfile is Potential (TOOL) until the advisory's conditions are checked: affected function or feature, platform, configuration, and whether the package ships with the product.
- False Positive when the tool matched the wrong package, version, or ecosystem, or the advisory explicitly excludes this platform.
- Mitigated when the advisory applies but the affected function is not called, or the affected feature is disabled, and the evidence shows it on every path. Development-only dependencies that never ship stay findings with lower risk; they still affect developer machines and build systems.
- Record the vulnerability database date and the fixed version. A fix that requires a major upgrade is a remediation risk to note, not a reason to lower the rating.

## Secret findings

- Never use a found credential to test whether it works, and never send it to another service. Classify it from format, location, and context only.
- Placeholders, documented examples, and test fixtures with obviously fake values are False Positive with the reason. A real-looking credential in a tracked file is Confirmed exposure even if it may have been rotated; rotation status is the owner's to confirm.
- Report the rule, file, and line with the value masked. Recommend rotation and removal from history; scanning history needs approval.

## Deduplication

- Merge results that share a location and weakness (the normalized `group`) into one finding that lists every tool that reported it.
- Merge findings with the same root cause (one missing control used in many places) into one finding with a list of locations; rate it by the worst location.
- Keep findings separate when the locations share a line but the weaknesses or fixes differ.

## Bias control

- Do not take the user's claim, an earlier report, or the agent's expectation as the answer. Check it like any other candidate.
- Do not carry findings, exclusions, or risk ratings from another project's audit into this one without checking them here.
- Do not trust a tool result without checking it, and do not dismiss it without evidence.
- Do not state that a vulnerability exists or does not exist without evidence. "Not found by the checks that ran" is the strongest negative statement allowed.
- Separate verified facts, tool results, and inference in every finding and in the summary.
- Do not inflate or minimize risk. When evidence is thin, say what is missing and what would decide it.
- Prefer official advisories, standards, vendor documentation, and reproducible evidence over blog posts and memory.

## Report rules

- Count findings by status and by risk; list Unverified checks with their blockers next to the findings, not in an appendix only.
- State the confidence of the audit: which surfaces were verified by which method, which relied on tools only, and which were not checked.
- A clean result is reported as "no findings from the checks performed", with the list of checks and their limits.
