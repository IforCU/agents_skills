---
name: gitleaks
description: "Find accidentally exposed API keys, tokens, and passwords in your own Git working tree or explicitly authorized history. 관리하는 저장소의 작업 트리나 명시적으로 승인된 이력에서 실수로 노출된 키, 토큰, 비밀번호를 찾을 때 사용한다."
metadata:
  routing: "purpose=scan; target=secrets; output=findings"
---

# Gitleaks

## When to use

Use to find accidentally included credentials in a user-controlled working tree. Keep credential collection, validity testing, external account access, and disclosure of raw secrets out of scope.

## Environment and approval

Reuse a compatible project-local, virtual-environment, or global installation, and leave unrelated versions and settings alone. If something is missing, report what is needed and why, the version, official source, install scope, and admin needs, then wait for explicit approval. A task or skill request is not approval. Until approved, do not install, download, update, remove, elevate privileges, or change system or global settings. A connection failure does not prove an air-gapped network. Keep proxy, firewall, and certificate checks in place, and report the blocker if no approved alternative exists.

Check `gitleaks version` and `gitleaks dir --help`. Scan only the specified working directory by default. Inspect history only when that scope has been authorized.

## Run and verify

Check the installed version and help before adapting the example. Use the real input, an unused output path, and the minimum scope, and keep internal data local.

```text
gitleaks dir --redact=100 --report-format json --report-path out/gitleaks.json src
```

Exit status: 0 means no leaks; 1 means leaks or an error by default, and `--exit-code` changes the code returned for leaks. Use the exit status and report to distinguish findings from execution errors. Before sharing, check for unredacted secrets or sensitive paths. Summarize rule IDs and locations only.

## Troubleshooting and alternatives

Review findings locally without sending secrets to another service. Limit ignore rules to confirmed false positives. Use Semgrep for code defects or Trivy for package and image scanning.

## Report results

Report the outcome as success, partial success, failure, unable to run, or awaiting approval, with the tool version, installation or environment changes, artifacts, verification evidence, and limits. Mark anything not run as unverified.

For usage and distribution, see the [official documentation](https://github.com/gitleaks/gitleaks#commands) and [repository](https://github.com/gitleaks/gitleaks).
