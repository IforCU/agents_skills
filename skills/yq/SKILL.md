---
name: yq
description: "Use Mike Farah’s yq to query YAML manifests or configuration keys and preview or verify value changes. YAML 설정 파일의 값을 조회하거나 변경 내용을 미리 보고 확인할 때 사용한다."
metadata:
  routing: "purpose=query,transform; target=yaml; output=data"
---

# yq (Mike Farah)

## When to use

Use for structured queries and edits in YAML configuration or manifests. Apply these command examples only to Mike Farah's implementation and use a text editor when it is sufficient.

## Environment and dependencies

Identify the OS, shell, runtime, and project configuration. Check project-local dependencies, virtual environments, existing executable paths, and global installs. Reuse a compatible version and leave unrelated versions and settings alone.

Check the implementation and version with `yq --version`. If there are multiple YAML documents or anchors, confirm expected behavior and output format.

## Installation approval and restricted networks

- If a tool or dependency is missing, identify what is needed and why, its target version, official source and install method, scope and environment impact, admin requirements, and any existing alternative. Wait for explicit approval. A task or skill request alone does not grant permission to install.
- Before approval, do not install, download, update, remove, elevate privileges, or change system environment variables or global settings. Check network and security policy and look for an approved internal repository or local package. Offline installation also requires approval.
- A connection failure alone does not establish that the environment is air-gapped. Keep proxy, firewall, and certificate validation controls in place. If the current environment has no viable alternative, report the blocker and prerequisites.

## Run and verify

Check the installed version and help before adapting the documented example. Choose the actual input and an unused output path. Use the minimum required access and scope, and keep internal data local.

```text
yq eval '.spec.replicas' manifest.yaml
yq eval '.spec.replicas = 3' manifest.yaml
```

Check the exit status, stdout, stderr, and generated artifacts. Compare the query result and change preview. Save updates in a new file and check parsing, the intended diff, and preservation of comments and anchors.

## Troubleshooting and alternatives

Diagnose the cause before rerunning the same command. If the command syntax differs, check for another tool named yq. For null results, inspect the key or document selector. Use jq for JSON-only processing or an existing data tool and safe YAML parser for dataframe analysis.

## Report results

Classify the outcome as success, partial success, failure, unable to run, or awaiting user approval. Report the tool and version, why it was selected, whether an existing installation was reused, any installation or environment changes, work performed, artifacts, verification evidence, failures or limits, and alternatives used, as relevant. Mark work that was not run as unverified.

For usage and distribution, see the [official documentation](https://mikefarah.gitbook.io/yq/commands/evaluate) and [repository](https://github.com/mikefarah/yq).
