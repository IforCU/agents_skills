---
name: semgrep
description: "Scan your own source code with approved local rules to identify candidate defects and their files and lines for review. 승인된 로컬 규칙으로 프로젝트 코드의 결함 후보와 해당 위치를 찾아 검토할 때 사용한다."
metadata:
  routing: "purpose=scan; target=code; output=findings"
---

# Semgrep Community Edition

## When to use

Use approved rules to identify candidate defects in development code and prioritize fixes. Keep exploit development, automated attacks on external systems, and unverified vulnerability verdicts out of scope.

## Environment and approval

Reuse a compatible project-local, virtual-environment, or global installation, and leave unrelated versions and settings alone. If something is missing, report what is needed and why, the version, official source, install scope, and admin needs, then wait for explicit approval. A task or skill request is not approval. Until approved, do not install, download, update, remove, elevate privileges, or change system or global settings. A connection failure does not prove an air-gapped network. Keep proxy, firewall, and certificate checks in place, and report the blocker if no approved alternative exists.

Check `semgrep --version` and `semgrep scan --help`. Avoid auto configuration that fetches rules. Specify reviewed local rules and target paths.

## Run and verify

Check the installed version and help before adapting the example. Use the real input, an unused output path, and the minimum scope, and keep internal data local.

```text
semgrep scan --config rules/project.yml --metrics off --disable-version-check --error --json src
```

Exit status: by default it is 0 even when findings exist; with `--error` it is 1 when there are findings. Check rule IDs, files, lines, and rule coverage. Read the actual implementation to distinguish false positives. Report paths outside the review even if there are zero findings.

## Troubleshooting and alternatives

Distinguish rule parse errors from source parse errors. If no rules are available, consider manual code review. Use Trivy for dependencies and images or Gitleaks for exposed secrets.

## Report results

Report the outcome as success, partial success, failure, unable to run, or awaiting approval, with the tool version, installation or environment changes, artifacts, verification evidence, and limits. Mark anything not run as unverified.

For usage and distribution, see the [official documentation](https://semgrep.dev/docs/cli-reference) and [repository](https://github.com/semgrep/semgrep).
