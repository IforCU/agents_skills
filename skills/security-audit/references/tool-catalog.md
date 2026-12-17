# Tool Catalog

Criteria and tables for choosing tools per verification area. This is a reference for choosing, not a list that must be run. Full commands are deliberately not written here, and the only options named are those that control outbound traffic and output format, each with its source; confirm all of them at use time with `--version`, `--help` and the official documentation (SKILL.md §4). Facts in the tables were read from the linked official pages; a cell marked `Unverified` means no statement was found and nothing is assumed.

Links verified on 2026-12-17 by fetching each page and confirming the cited statement.

## Selection criteria

- Fit to the technology stack and the attack surface in scope; a tool that does not understand the language, framework or runtime adds noise, not coverage.
- Supported languages, frameworks and execution environments, checked against the project (`scripts/detect_environment.py` output).
- Prefer a tool that is already installed and approved over a new one.
- Do not run two tools for the same purpose; use several only when their detection methods complement each other (for example pattern-based and data-flow analysis).
- Detection scope, known limits and run cost (time, memory, build requirement).
- Official distribution source, license, maintenance status and supply-chain safety; some licenses restrict use on private or commercial code.
- Closed-network and offline operation: whether rules, queries or databases can be prepared in advance, and what is sent out by default.
- Using a tool is never the goal. A surface with no suitable tool is covered by manual analysis and custom tests, recorded as such.

## Use-time verification

1. Check whether the tool is installed and its version.
2. Check the options with `--help` and the official documentation; do not rely on remembered flags.
3. Install tools and download databases, rules or query packs only after the audit plan is approved, stating name, version, official source, location, size and whether administrator rights are needed.
4. Pin the version and verify the checksum or signature.
5. Apply the offline mode and the options that block telemetry, update checks and remote lookups (see the Tools table), and turn off any live verification of found secrets (SKILL.md §6).
6. Run through `scripts/run_tool.py` so the command, version, exit code and output hash are recorded; record the database or rule date.
7. Output SARIF when the tool supports it and normalize it with `scripts/normalize_results.py`; otherwise keep the original output and record detections with the finding template.
8. Report an execution failure with its reason and the unverified scope; never describe a tool as run when it was not.

## Categories

| Category | Finds | Misses | Typical tools |
| --- | --- | --- | --- |
| SAST | Insecure code patterns, dangerous API use, hardcoded credentials, unsafe data flows in supported languages | Missing authorization and business rules, deployment configuration, vulnerable dependencies, behavior that depends on runtime state | semgrep, CodeQL, Bandit |
| SCA | Known vulnerabilities in dependencies matched by name and version from lockfiles, manifests or SBOMs; some tools add reachability | Unknown vulnerabilities, vendored or copied code, flaws in the project's own code, whether the vulnerable function is used (unless the tool analyzes reachability) | osv-scanner, trivy, pip-audit, govulncheck |
| Secret scanning | Committed keys, tokens and passwords matched by patterns or entropy | Secrets in unusual or encoded forms, secrets outside the scanned scope, whether a secret is still valid (validity checks are disabled, SKILL.md §6) | gitleaks, TruffleHog |
| DAST | Behavior of a running instance: missing headers, error and injection responses, exposed endpoints | Code paths no request reaches, authenticated and multi-step flows unless scripted, business rules; sends attack traffic so it needs SKILL.md §6 | OWASP ZAP |
| API testing | Contract mismatches between a specification and responses, status and schema errors, differences between accounts when scripted | Rules and endpoints that are not in the specification, logic nobody wrote a case for | schemathesis, curl |
| Fuzzing | Crashes, hangs and memory errors from malformed input in parsers and native code, given a harness | Logic and authorization flaws, code the harness never reaches; needs a harness and an isolated, resource-limited environment | Atheris, AFL++ |
| Property-based testing | Violations of written invariants over generated inputs, with a minimal failing example | Invariants nobody wrote down; it checks the rules you give it | Hypothesis |
| Configuration scanning | Misconfiguration in infrastructure-as-code, container and orchestration files, policies and settings | The deployed state if it differs from the files, application logic | Checkov, KICS, trivy |
| SBOM and signing | A component inventory; integrity and provenance of artifacts through signature verification | Vulnerabilities by themselves, whether a valid signer is trustworthy | Syft, Cosign |
| Load testing | Behavior under load: latency, error rates, threshold breaches, resource exhaustion symptoms | Security flaws unrelated to load; results are valid only for the tested environment and limits | k6, jmeter |
| Runtime inspection | Runtime facts: process privileges, open ports, mounted paths, container and host settings of a running system | Code-level flaws; only what is observable on the inspected instance | Operating-system and container-runtime built-in inspection commands, confirmed at use time |

## Existing tool skills

These skills are in this repository. Delegate the default scope to them; do not edit them for the audit. Anything in the last column goes into the audit plan for approval first (SKILL.md §4).

| Skill | Category | Default scope (delegate) | Extended use (needs approval in the audit plan) |
| --- | --- | --- | --- |
| semgrep | SAST | Approved local rules on the project's own source, telemetry and version check off, results as candidates | Rules fetched from a registry or auto configuration (a download and a network access); exploit development and unverified verdicts stay out of scope |
| trivy | SCA | Dependency vulnerabilities from a prepared local database with database updates, version check and telemetry off | Database download or update; image, configuration, secret or license scanning, which the skill's example (`fs --scanners vuln`) does not cover |
| osv-scanner | SCA | `scan source` in offline mode on lockfiles, SBOMs or directories with a prepared local database | Online mode (sends package names and versions to the OSV service), database download, image scanning, guided remediation, call analysis, license scanning and other subcommands, which the skill lists as not covered |
| gitleaks | Secret scanning | Working tree of the project (`dir`) with findings redacted | Git history scanning, only when that scope is authorized in the plan; validity testing and external account access stay out of scope |
| schemathesis | API testing | Fixed example requests (read-only, local development API) checked against the OpenAPI status codes and schemas | Mutating requests, stateful exploration, generated or negative-data testing and vulnerability discovery, only on an isolated test instance with test data under SKILL.md §6; never production or third-party APIs |
| k6 | Load testing | Local smoke test against a local fixture, at most 5 virtual users for at most 60 seconds | A named target environment with approved limits for virtual users, duration and request rate; never production or third-party systems without them |
| jmeter | Load testing | Local smoke run of an existing JMX plan against a local fixture, at most 5 threads for at most 60 seconds | A named target environment with approved limits for threads, duration and request rate; never production or third-party systems without them |
| curl | API testing | Status, header and body inspection of a local endpoint | A minimal request that reproduces a finding on an isolated instance under SKILL.md §6; transfers to or from anything other than the local test instance; multi-target discovery and attack workflows remain out of scope |

## Tools

Tools with no skill in this repository. Install and run only after approval and the use-time verification above.

| Tool | Category | Targets | Offline run | Outbound data and how to disable | SARIF output | License | Docs |
| --- | --- | --- | --- | --- | --- | --- | --- |
| CodeQL | SAST | Source code in supported languages, analyzed through a CodeQL database (the CLI is documented as incompatible with non-glibc Linux such as Alpine) | Yes after preparation: the CLI bundle includes the standard queries; other query packs must be fetched beforehand with the pack download command | `database analyze` can download missing query packs; `--no-download` stops it. Uploading results to GitHub is a separate command (`github upload-results`), do not run it. Telemetry: Unverified | `--format=sarifv2.1.0` (`sarif-latest` yields different SARIF versions between CodeQL releases) | GitHub CodeQL Terms and Conditions, not an open-source license: academic research, demonstration and analysis of codebases released under an OSI-approved license are allowed; other code needs a paid license (the terms name GitHub Advanced Security, the CLI page GitHub Code Security), so check before using it on private or commercial code | [CodeQL database analyze](https://docs.github.com/en/code-security/reference/code-scanning/codeql/codeql-cli-manual/database-analyze) |
| Bandit | SAST | Python source | Unverified (no rule download step found; no explicit offline statement) | Unverified (no telemetry or update-check statement found) | SARIF formatter `sarif`; requires the `sarif` extra of the package | Apache-2.0 | [Bandit SARIF formatter](https://bandit.readthedocs.io/en/latest/formatters/sarif.html) |
| OWASP ZAP | DAST | Running web applications and APIs; the scan itself sends attack traffic to the target | Unverified as a mode; add-ons are installed from the ZAP Marketplace (`-addoninstall`), so install them beforehand | `-silent` makes ZAP not "make any unsolicited requests, including check for updates"; requests to the target are the scan itself and fall under SKILL.md §6. Telemetry: Unverified | Report template `sarif-json` | Apache-2.0 | [ZAP command line](https://www.zaproxy.org/docs/desktop/cmdline/) |
| Checkov | Configuration scanning | Infrastructure-as-code and configuration files (framework list in the docs) | Unverified as a mode; `--skip-download` skips downloading data from Prisma Cloud (doc links, severities, custom policies) | Platform features are tied to `--bc-api-key` (do not set it); `--skip-results-upload` and `--skip-download` exist; `--download-external-modules` fetches Terraform modules from public git repositories and the registry (leave it off; its default is Unverified). Telemetry: Unverified | `-o sarif` | Apache-2.0 | [Checkov CLI reference](https://www.checkov.io/2.Basics/CLI%20Command%20Reference.html) |
| KICS | Configuration scanning | Infrastructure-as-code and configuration files (platform list in the docs) | Queries are read from a local directory (`--queries-path`, default `./assets/queries`), so keep a local copy of the queries; explicit offline statement: Unverified | Unverified (no network, update-check or telemetry statement found on the commands page) | `--report-formats sarif` | Apache-2.0 | [KICS commands](https://docs.kics.io/latest/commands/) |
| Syft | SBOM and signing | Container images, filesystems and archives | Unverified as a mode; scanning a local directory needs no registry, pulling an image does | Update check on start-up is on by default: set `check-for-app-update` to false (environment variable `SYFT_CHECK_FOR_APP_UPDATE`). Telemetry: Unverified | None; the output format list has CycloneDX, SPDX, Syft JSON, GitHub JSON and others, no SARIF | Apache-2.0 | [Syft configuration](https://oss.anchore.com/docs/reference/syft/configuration/) |
| Cosign | SBOM and signing | Signatures of container images and blobs | Blob verification works from local files: `verify-blob --bundle` with a local `--trusted-root` (otherwise the trusted root is fetched from TUF) or with a public key; a locally saved image is verified with `verify --local-image`; other image verification needs registry access | Without `--trusted-root` the trusted root comes from TUF; image verification contacts the registry. `--rekor-threshold 0` skips transparency-log verification, which weakens the result and must be reported as a limit. Do not sign anything during an audit. Telemetry: Unverified | None (verification tool) | Apache-2.0 | [cosign verify-blob](https://github.com/sigstore/cosign/blob/main/doc/cosign_verify-blob.md) |
| TruffleHog | Secret scanning | Git repositories, filesystems, container images, cloud storage and other sources | Unverified as a mode; filesystem and git sources exist, and the network parts are credential verification and the update check, both switchable | Credential verification against the issuing service's API is part of the tool and is described as done for every detected credential; always pass `--no-verification` (SKILL.md §6, never validate found credentials against live services). `--no-update` skips the update check. Telemetry: Unverified | `--sarif` | AGPL-3.0 | [TruffleHog README](https://github.com/trufflesecurity/trufflehog/blob/main/README.md) |
| pip-audit | SCA | Python environments and requirements files | No offline mode documented; it queries a vulnerability service (PyPI JSON API by default, OSV with `--vulnerability-service`, `--cache-dir` sets an HTTP cache) | Dependency lookups go to the selected service and no option turns that off; what exactly is sent is Unverified, so assume package names and versions leave the machine and use osv-scanner offline instead unless the plan approves it | None; formats are columns, json, cyclonedx-json, cyclonedx-xml and markdown | Apache-2.0 | [pip-audit README](https://github.com/pypa/pip-audit/blob/main/README.md) |
| Hypothesis | Property-based testing | Python code under test, through tests you write | Unverified (a local library; no network statement found) | Unverified | None documented | MPL-2.0 | [Hypothesis documentation](https://hypothesis.readthedocs.io/en/latest/) |
| Atheris | Fuzzing | Python code and CPython native extensions through a harness; README lists Linux and macOS, Python 3.11 to 3.14 | Unverified (a local engine built on libFuzzer; no network statement found) | Unverified | None documented | Apache-2.0 | [Atheris README](https://github.com/google/atheris/blob/master/README.md) |
| AFL++ | Fuzzing | Programs built with its compiler wrappers, binary-only targets and network services (see its docs) | Unverified (a local fuzzer; no network statement found) | Unverified | None documented | AGPL-3.0-or-later for `afl-fuzz`, Apache-2.0 for the runtime linked into instrumented targets; an optional commercial license exists | [AFL++ README](https://github.com/AFLplusplus/AFLplusplus/blob/stable/README.md) |
| govulncheck | SCA | Go source and binaries; reports only vulnerabilities that could affect the application, with call stacks for source | Needs a vulnerability database: the default is `https://vuln.go.dev`; `-db` selects another database that implements the Go vulnerability database specification (a local mirror enables offline use; a local-path form is Unverified) | Default requests to vuln.go.dev "contain only module paths with vulnerabilities already known to the database, not code or other properties of your program"; use `-db` to point to an approved mirror. Telemetry: Unverified | `-format sarif` | BSD-3-Clause | [govulncheck](https://pkg.go.dev/golang.org/x/vuln/cmd/govulncheck) |

## Tools without SARIF

Syft, Cosign, pip-audit, Hypothesis, Atheris, AFL++ and the JSON, text or load-test outputs of the existing skills do not produce SARIF. For these:

- Keep the original output unchanged in the work folder (and the run record from `scripts/run_tool.py`) as the evidence; do not edit it.
- Judge each detection with the validation questions, then record only the ones that survive as items in [the finding template](../templates/finding.md), with the evidence label TOOL until verified by hand.
- Copy identifiers and locations, not content: rule or advisory ID, package and version, file and line, a masked message. Do not copy secret values or source snippets.
- For fuzzing and property-based testing, keep the failing input (or minimal example), the harness or test and the crash output as the reproduction, stored outside tracked paths because inputs can contain sensitive data.
- Do not convert results to SARIF by hand; `scripts/normalize_results.py` expects SARIF 2.1.0 produced by the tool.

## Adding or replacing a tool

1. Check the candidate against Selection criteria and the official documentation, and record the source of every fact.
2. Add one row to the Tools table (or, for a new skill, to Existing tool skills) with the same columns; write `Unverified` for anything not confirmed.
3. Verification files refer to tools only by category, so they need no change when a tool is added or replaced. Add a category only if no existing one fits, and then add its row to Categories first.
4. Add the new links to Sources, and follow Use-time verification when the tool is first used.

## Sources

- [CodeQL database analyze manual](https://docs.github.com/en/code-security/reference/code-scanning/codeql/codeql-cli-manual/database-analyze) — supports: `--format` options `sarif-latest` and `sarifv2.1.0` and the version caveat; `--[no-]download` for missing query packs
- [Analyzing your code with CodeQL queries](https://docs.github.com/en/code-security/tutorials/customize-code-scanning/analyze-code) — supports: standard queries are included in the CodeQL CLI bundle; `database analyze` optionally downloads referenced packages not available locally
- [About the CodeQL CLI](https://docs.github.com/en/code-security/concepts/code-scanning/codeql/codeql-cli) — supports: availability for public repositories and for organizations with GitHub Code Security; not compatible with non-glibc Linux
- [GitHub CodeQL Terms and Conditions](https://github.com/github/codeql-cli-binaries/blob/main/LICENSE.md) — supports: use rights for academic research, demonstration and Open Source Codebases (OSI-approved license); exception under a paid GitHub Advanced Security license
- [Bandit SARIF formatter](https://bandit.readthedocs.io/en/latest/formatters/sarif.html) — supports: a SARIF formatter exists
- [Bandit setup.cfg](https://github.com/PyCQA/bandit/blob/main/setup.cfg) — supports: `sarif` extra requiring sarif-om and jschema-to-python; `sarif` formatter entry point
- [Bandit license](https://github.com/PyCQA/bandit/blob/main/LICENSE) — supports: Apache License 2.0
- [ZAP command line](https://www.zaproxy.org/docs/desktop/cmdline/) — supports: `-silent` makes no unsolicited requests including update checks; `-addoninstall` installs from the Marketplace
- [ZAP report templates](https://www.zaproxy.org/docs/desktop/addons/report-generation/templates/) — supports: SARIF JSON report template `sarif-json`
- [ZAP license](https://github.com/zaproxy/zaproxy/blob/main/LICENSE) — supports: Apache License 2.0
- [Checkov CLI reference](https://www.checkov.io/2.Basics/CLI%20Command%20Reference.html) — supports: `-o sarif`; `--skip-download`; `--skip-results-upload`; `--bc-api-key`; `--download-external-modules`
- [Checkov license](https://github.com/bridgecrewio/checkov/blob/main/LICENSE) — supports: Apache License 2.0
- [KICS commands](https://docs.kics.io/latest/commands/) — supports: `--queries-path` default `./assets/queries`; `--report-formats` includes sarif
- [KICS results](https://docs.kics.io/latest/results/) — supports: SARIF export by `--report-formats "sarif"` following SARIF 2.1.0
- [KICS license](https://github.com/Checkmarx/kics/blob/master/LICENSE) — supports: Apache License 2.0
- [Syft configuration](https://oss.anchore.com/docs/reference/syft/configuration/) — supports: `check-for-app-update` option and `SYFT_CHECK_FOR_APP_UPDATE`, default true
- [Syft output formats](https://oss.anchore.com/docs/guides/sbom/formats/) — supports: the list of output formats, which has no SARIF
- [Syft license](https://github.com/anchore/syft/blob/main/LICENSE) — supports: Apache License 2.0
- [cosign verify-blob](https://github.com/sigstore/cosign/blob/main/doc/cosign_verify-blob.md) — supports: `--bundle`, `--trusted-root`, TUF fetch when no trusted root is given, `--rekor-threshold 0` skips transparency-log verification
- [cosign verify](https://github.com/sigstore/cosign/blob/main/doc/cosign_verify.md) — supports: `--local-image` verifies an image saved locally; `--trusted-root`
- [Cosign license](https://github.com/sigstore/cosign/blob/main/LICENSE) — supports: Apache License 2.0
- [TruffleHog README](https://github.com/trufflesecurity/trufflehog/blob/main/README.md) — supports: `--sarif`; `--no-verification` ("Don't verify the results"); `--no-update` ("Don't check for updates"); credential verification against the service API; filesystem source; AGPL-3.0 badge
- [TruffleHog license](https://github.com/trufflesecurity/trufflehog/blob/main/LICENSE) — supports: GNU Affero General Public License version 3
- [pip-audit README](https://github.com/pypa/pip-audit/blob/main/README.md) — supports: PyPI JSON API or OSV as vulnerability services; output formats without SARIF; `--cache-dir`; Apache 2.0 license
- [Hypothesis documentation](https://hypothesis.readthedocs.io/en/latest/) — supports: Hypothesis is a property-based testing library for Python
- [Hypothesis license](https://github.com/HypothesisWorks/hypothesis/blob/master/LICENSE.txt) — supports: Mozilla Public License v2.0
- [Atheris README](https://github.com/google/atheris/blob/master/README.md) — supports: coverage-guided Python fuzzer based on libFuzzer; Linux and macOS, Python 3.11 to 3.14
- [Atheris license](https://github.com/google/atheris/blob/master/LICENSE) — supports: Apache License 2.0
- [AFL++ README](https://github.com/AFLplusplus/AFLplusplus/blob/stable/README.md) — supports: AGPL-3.0-or-later for `afl-fuzz`, Apache-2.0 for the instrumentation runtime, optional commercial license; target types
- [govulncheck](https://pkg.go.dev/golang.org/x/vuln/cmd/govulncheck) — supports: default vuln.go.dev requests contain only module paths; `-db`; BSD-3-Clause license
- [govulncheck documentation source](https://github.com/golang/vuln/blob/master/cmd/govulncheck/doc.go) — supports: SARIF output with `-format sarif`
