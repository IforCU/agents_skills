---
name: semgrep
description: "Scan your own source code with approved local rules to identify candidate defects and their files and lines for review. 승인된 로컬 규칙으로 프로젝트 코드의 결함 후보와 해당 위치를 찾아 검토할 때 사용한다."
metadata:
  routing: "purpose=scan; target=code; output=findings"
---

# Semgrep Community Edition

## When to use

Use approved rules to identify candidate defects in development code and prioritize fixes. Keep exploit development, automated attacks on external systems, and unverified vulnerability verdicts out of scope.

## Environment and dependencies

Identify the OS, shell, runtime, and project configuration. Check project-local dependencies, virtual environments, existing executable paths, and global installs. Reuse a compatible version and leave unrelated versions and settings alone.

Check `semgrep --version` and `semgrep scan --help`. Avoid auto configuration that fetches rules. Specify reviewed local rules and target paths.

## Installation approval and restricted networks

- If a tool or dependency is missing, identify what is needed and why, its target version, official source and install method, scope and environment impact, admin requirements, and any existing alternative. Wait for explicit approval. A task or skill request alone does not grant permission to install.
- Before approval, do not install, download, update, remove, elevate privileges, or change system environment variables or global settings. Check network and security policy and look for an approved internal repository or local package. Offline installation also requires approval.
- A connection failure alone does not establish that the environment is air-gapped. Keep proxy, firewall, and certificate validation controls in place. If the current environment has no viable alternative, report the blocker and prerequisites.

## Run and verify

Check the installed version and help before adapting the documented example. Choose the actual input and an unused output path. Use the minimum required access and scope, and keep internal data local.

```text
semgrep scan --config rules/project.yml --metrics off --disable-version-check --json src
```

Check the exit status, stdout, stderr, and generated artifacts. Check rule IDs, files, lines, and rule coverage. Read the actual implementation to distinguish false positives. Report paths outside the review even if there are zero findings.

## Troubleshooting and alternatives

Diagnose the cause before rerunning the same command. Distinguish rule parse errors from source parse errors. If no rules are available, consider manual code review. Use Trivy for dependencies and images or Gitleaks for exposed secrets.

## Report results

Classify the outcome as success, partial success, failure, unable to run, or awaiting user approval. Report the tool and version, why it was selected, whether an existing installation was reused, any installation or environment changes, work performed, artifacts, verification evidence, failures or limits, and alternatives used, as relevant. Mark work that was not run as unverified.

For usage and distribution, see the [official documentation](https://semgrep.dev/docs/cli-reference) and [repository](https://github.com/semgrep/semgrep).
