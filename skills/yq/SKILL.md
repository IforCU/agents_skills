---
name: yq
description: "Use Mike Farah’s yq to query YAML manifests or configuration keys and preview or verify value changes. YAML 설정 파일의 값을 조회하거나 변경 내용을 미리 보고 확인할 때 사용한다."
metadata:
  routing: "purpose=query,transform; target=yaml; output=data"
---

# yq (Mike Farah)

## When to use

Use for structured queries and edits in YAML configuration or manifests. Apply these command examples only to Mike Farah's implementation and use a text editor when it is sufficient.

## Environment and approval

Reuse a compatible project-local, virtual-environment, or global installation, and leave unrelated versions and settings alone. If something is missing, report what is needed and why, the version, official source, install scope, and admin needs, then wait for explicit approval. A task or skill request is not approval. Until approved, do not install, download, update, remove, elevate privileges, or change system or global settings. A connection failure does not prove an air-gapped network. Keep proxy, firewall, and certificate checks in place, and report the blocker if no approved alternative exists.

Check the implementation and version with `yq --version`. If there are multiple YAML documents or anchors, confirm expected behavior and output format.

## Run and verify

Check the installed version and help before adapting the example. Use the real input, an unused output path, and the minimum scope, and keep internal data local.

```text
yq eval '.spec.replicas' manifest.yaml
yq eval '.spec.replicas = 3' manifest.yaml
```

Check the exit status, stderr, and generated artifacts. Compare the query result and change preview. Save updates in a new file and check parsing, the intended diff, and preservation of comments and anchors.

## Troubleshooting and alternatives

If the command syntax differs, check for another tool named yq. For null results, inspect the key or document selector. Use jq for JSON-only processing or an existing data tool and safe YAML parser for dataframe analysis.

## Report results

Report the outcome as success, partial success, failure, unable to run, or awaiting approval, with the tool version, installation or environment changes, artifacts, verification evidence, and limits. Mark anything not run as unverified.

For usage and distribution, see the [official documentation](https://mikefarah.gitbook.io/yq/commands/evaluate) and [repository](https://github.com/mikefarah/yq).
