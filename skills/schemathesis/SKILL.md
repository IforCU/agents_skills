---
name: schemathesis
description: "Check fixed example responses from a read-only local development API against its OpenAPI status codes and response schemas. 로컬 개발 API의 정해진 읽기 요청 결과가 명세의 상태 코드와 응답 구조에 맞는지 확인할 때 사용한다."
metadata:
  routing: "purpose=test; target=api-schema; output=results"
---

# Schemathesis

## When to use

Use to compare fixed example responses from a read-only local development API with its OpenAPI contract. Keep mutation requests, stateful exploration, and vulnerability discovery against production or third-party APIs out of scope.

## Environment and dependencies

Identify the OS, shell, runtime, and project configuration. Check project-local dependencies, virtual environments, existing executable paths, and global installs. Reuse a compatible version and leave unrelated versions and settings alone.

Check options with `schemathesis --version` and `schemathesis run --help`. Confirm the `GET /health` example and actual address in the local fixture's OpenAPI document.

## Installation approval and restricted networks

- If a tool or dependency is missing, identify what is needed and why, its target version, official source and install method, scope and environment impact, admin requirements, and any existing alternative. Wait for explicit approval. A task or skill request alone does not grant permission to install.
- Before approval, do not install, download, update, remove, elevate privileges, or change system environment variables or global settings. Check network and security policy and look for an approved internal repository or local package. Offline installation also requires approval.
- A connection failure alone does not establish that the environment is air-gapped. Keep proxy, firewall, and certificate validation controls in place. If the current environment has no viable alternative, report the blocker and prerequisites.

## Run and verify

Check the installed version and help before adapting the documented example. Choose the actual input and an unused output path. Use the minimum required access and scope, and keep internal data local.

```text
schemathesis run openapi.yaml --url http://127.0.0.1:8000 --include-method GET --include-path /health --phases examples --checks status_code_conformance,response_schema_conformance
```

Check the exit status, stdout, stderr, and generated artifacts. Run only the specified path and examples. Report zero executed cases as unverified. For status or schema mismatches, check whether the local fixture or contract is incorrect.

## Troubleshooting and alternatives

Diagnose the cause before rerunning the same command. If examples are missing, write a fixed request in the project's test framework. For connection errors, check the local URL and fixture. Use project tests or cURL for a single fixed request, or k6 for performance thresholds.

## Report results

Classify the outcome as success, partial success, failure, unable to run, or awaiting user approval. Report the tool and version, why it was selected, whether an existing installation was reused, any installation or environment changes, work performed, artifacts, verification evidence, failures or limits, and alternatives used, as relevant. Mark work that was not run as unverified.

For usage and distribution, see the [official documentation](https://schemathesis.readthedocs.io/en/stable/reference/cli/) and [repository](https://github.com/schemathesis/schemathesis).
