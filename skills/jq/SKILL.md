---
name: jq
description: "Extract or filter fields, reshape data, and check values and types in JSON or JSON Lines. JSON이나 JSON Lines에서 필요한 필드를 골라내고 데이터 구조를 바꾸거나 값과 자료형을 확인할 때 사용한다."
metadata:
  routing: "purpose=query,transform; target=json; output=data"
---

# jq

## When to use

Use for JSON filtering, transformation, and machine-readable assertions. Use other tools for editing YAML source or large joins.

## Environment and approval

Reuse a compatible project-local, virtual-environment, or global installation, and leave unrelated versions and settings alone. If something is missing, report what is needed and why, the version, official source, install scope, and admin needs, then wait for explicit approval. A task or skill request is not approval. Until approved, do not install, download, update, remove, elevate privileges, or change system or global settings. A connection failure does not prove an air-gapped network. Keep proxy, firewall, and certificate checks in place, and report the blocker if no approved alternative exists.

Check `jq --version` and filter compatibility. If shell quoting differs, load the filter with `-f`. Check inputs for sensitive information.

## Run and verify

Check the installed version and help before adapting the example. Use the real input, an unused output path, and the minimum scope, and keep internal data local.

```text
jq -e '.items | type == "array"' data.json
jq -c '.items[] | {id, status}' data.json
```

Exit status: without `-e`, 0 means the program ran, 2 a usage or system error, and 3 a compile error; with `-e`, 1 means the last output was `false` or `null` and 4 means no valid result. Verify the actual Boolean result and exit status, output row count, and required keys. With multiple results `-e` uses the last one, so combine the assertions into a single condition.

## Troubleshooting and alternatives

For parse errors, distinguish JSON from JSON Lines and check encoding and input structure. Distinguish a null or empty value from a wrong field path. Use Mike Farah's yq for YAML or DuckDB for SQL joins across files.

## Report results

Report the outcome as success, partial success, failure, unable to run, or awaiting approval, with the tool version, installation or environment changes, artifacts, verification evidence, and limits. Mark anything not run as unverified.

For usage and distribution, see the [official documentation](https://jqlang.org/manual/) and [repository](https://github.com/jqlang/jq).
