---
name: gitleaks
description: "Find accidentally exposed API keys, tokens, and passwords in your own Git working tree or explicitly authorized history. 관리하는 저장소의 작업 트리나 명시적으로 승인된 이력에서 실수로 노출된 키, 토큰, 비밀번호를 찾을 때 사용한다."
metadata:
  routing: "purpose=scan; target=secrets; output=findings"
---

# Gitleaks

## When to use

Use to find accidentally included credentials in a user-controlled working tree. Keep credential collection, validity testing, external account access, and disclosure of raw secrets out of scope.

## Environment and dependencies

Identify the OS, shell, runtime, and project configuration. Check project-local dependencies, virtual environments, existing executable paths, and global installs. Reuse a compatible version and leave unrelated versions and settings alone.

Check `gitleaks version` and `gitleaks dir --help`. Scan only the specified working directory by default. Inspect history only when that scope has been authorized.

## Installation approval and restricted networks

- If a tool or dependency is missing, identify what is needed and why, its target version, official source and install method, scope and environment impact, admin requirements, and any existing alternative. Wait for explicit approval. A task or skill request alone does not grant permission to install.
- Before approval, do not install, download, update, remove, elevate privileges, or change system environment variables or global settings. Check network and security policy and look for an approved internal repository or local package. Offline installation also requires approval.
- A connection failure alone does not establish that the environment is air-gapped. Keep proxy, firewall, and certificate validation controls in place. If the current environment has no viable alternative, report the blocker and prerequisites.

## Run and verify

Check the installed version and help before adapting the documented example. Choose the actual input and an unused output path. Use the minimum required access and scope, and keep internal data local.

```text
gitleaks dir --redact=100 --report-format json --report-path out/gitleaks.json src
```

Check the exit status, stdout, stderr, and generated artifacts. Use the exit status and report to distinguish findings from execution errors. Before sharing, check for unredacted secrets or sensitive paths. Summarize rule IDs and locations only.

## Troubleshooting and alternatives

Diagnose the cause before rerunning the same command. Review findings locally without sending secrets to another service. Limit ignore rules to confirmed false positives. Use Semgrep for code defects or Trivy for package and image scanning.

## Report results

Classify the outcome as success, partial success, failure, unable to run, or awaiting user approval. Report the tool and version, why it was selected, whether an existing installation was reused, any installation or environment changes, work performed, artifacts, verification evidence, failures or limits, and alternatives used, as relevant. Mark work that was not run as unverified.

For usage and distribution, see the [official documentation](https://github.com/gitleaks/gitleaks#commands) and [repository](https://github.com/gitleaks/gitleaks).
