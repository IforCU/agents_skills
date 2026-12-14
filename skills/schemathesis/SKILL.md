---
name: schemathesis
description: "Check fixed example responses from a read-only local development API against its OpenAPI status codes and response schemas. For a single ad-hoc request, use curl. 로컬 개발 API의 정해진 읽기 요청 결과가 명세의 상태 코드와 응답 구조에 맞는지 확인할 때 사용한다."
metadata:
  routing: "purpose=test; target=api-schema; output=results"
---

# Schemathesis

## When to use

Use to compare fixed example responses from a read-only local development API with its OpenAPI contract. Keep mutation requests, stateful exploration, and vulnerability discovery against production or third-party APIs out of scope.

## Environment and approval

Reuse a compatible project-local, virtual-environment, or global installation, and leave unrelated versions and settings alone. If something is missing, report what is needed and why, the version, official source, install scope, and admin needs, then wait for explicit approval. A task or skill request is not approval. Until approved, do not install, download, update, remove, elevate privileges, or change system or global settings. A connection failure does not prove an air-gapped network. Keep proxy, firewall, and certificate checks in place, and report the blocker if no approved alternative exists.

Check options with `schemathesis --version` and `schemathesis run --help`. Confirm the `GET /health` example and actual address in the local fixture's OpenAPI document.

## Run and verify

Check the installed version and help before adapting the example. Use the real input, an unused output path, and the minimum scope, and keep internal data local.

```text
schemathesis run openapi.yaml --url http://127.0.0.1:8000 --include-method GET --include-path /health --phases examples --checks status_code_conformance,response_schema_conformance
```

Exit status: 0 means all configured checks passed, 1 means a check failed, 2 means Schemathesis could not do its job (invalid options, schema load failure, or a run that tested nothing), and 130 means interrupted. Run only the specified path and examples. Report zero executed cases as unverified. For status or schema mismatches, check whether the local fixture or contract is incorrect.

## Troubleshooting and alternatives

If examples are missing, write a fixed request in the project's test framework. For connection errors, check the local URL and fixture. Use project tests or cURL for a single fixed request, or k6 for performance thresholds.

## Report results

Report the outcome as success, partial success, failure, unable to run, or awaiting approval, with the tool version, installation or environment changes, artifacts, verification evidence, and limits. Mark anything not run as unverified.

For usage and distribution, see the [official documentation](https://schemathesis.readthedocs.io/en/stable/reference/cli/) and [repository](https://github.com/schemathesis/schemathesis).
