---
name: jq
description: "Extract or filter fields, reshape data, and check values and types in JSON or JSON Lines. JSON이나 JSON Lines에서 필요한 필드를 골라내고 데이터 구조를 바꾸거나 값과 자료형을 확인할 때 사용한다."
metadata:
  routing: "purpose=query,transform; target=json; output=data"
---

# jq

## When to use

Use for JSON filtering, transformation, and machine-readable assertions. Use other tools for editing YAML source or large joins.

## Environment and dependencies

Identify the OS, shell, runtime, and project configuration. Check project-local dependencies, virtual environments, existing executable paths, and global installs. Reuse a compatible version and leave unrelated versions and settings alone.

Check `jq --version` and filter compatibility. If shell quoting differs, load the filter with `-f`. Check inputs for sensitive information.

## Installation approval and restricted networks

- If a tool or dependency is missing, identify what is needed and why, its target version, official source and install method, scope and environment impact, admin requirements, and any existing alternative. Wait for explicit approval. A task or skill request alone does not grant permission to install.
- Before approval, do not install, download, update, remove, elevate privileges, or change system environment variables or global settings. Check network and security policy and look for an approved internal repository or local package. Offline installation also requires approval.
- A connection failure alone does not establish that the environment is air-gapped. Keep proxy, firewall, and certificate validation controls in place. If the current environment has no viable alternative, report the blocker and prerequisites.

## Run and verify

Check the installed version and help before adapting the documented example. Choose the actual input and an unused output path. Use the minimum required access and scope, and keep internal data local.

```text
jq -e '.items | type == "array"' data.json
jq -c '.items[] | {id, status}' data.json
```

Check the exit status, stdout, stderr, and generated artifacts. Verify the actual Boolean result and exit status, output row count, and required keys. With multiple results `-e` uses the last one, so combine the assertions into a single condition.

## Troubleshooting and alternatives

Diagnose the cause before rerunning the same command. For parse errors, distinguish JSON from JSON Lines and check encoding and input structure. Distinguish a null or empty value from a wrong field path. Use Mike Farah's yq for YAML or DuckDB for SQL joins across files.

## Report results

Classify the outcome as success, partial success, failure, unable to run, or awaiting user approval. Report the tool and version, why it was selected, whether an existing installation was reused, any installation or environment changes, work performed, artifacts, verification evidence, failures or limits, and alternatives used, as relevant. Mark work that was not run as unverified.

For usage and distribution, see the [official documentation](https://jqlang.org/manual/) and [repository](https://github.com/jqlang/jq).
