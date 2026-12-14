---
name: trivy
description: "Check your own project's package dependencies against a local vulnerability database and report possible matches with installed and fixed versions. 프로젝트 의존성의 알려진 취약점 후보와 현재 설치된 버전, 수정된 버전을 확인할 때 사용한다."
metadata:
  routing: "purpose=scan; target=dependencies; output=findings"
---

# Trivy

## When to use

Use for candidate known vulnerabilities in local dependencies and check installed versions and fixes. Keep external target reconnaissance and attack reproduction out of scope. Make no clean bill of health without database evidence.

## Environment and dependencies

Identify the OS, shell, runtime, and project configuration. Check project-local dependencies, virtual environments, existing executable paths, and global installs. Reuse a compatible version and leave unrelated versions and settings alone.

Check `trivy --version`, `trivy fs --help`, and the database cache date. Check any required Java database separately. For restricted networks, prevent online lookups and updates.

## Installation approval and restricted networks

- If a tool or dependency is missing, identify what is needed and why, its target version, official source and install method, scope and environment impact, admin requirements, and any existing alternative. Wait for explicit approval. A task or skill request alone does not grant permission to install.
- Before approval, do not install, download, update, remove, elevate privileges, or change system environment variables or global settings. Check network and security policy and look for an approved internal repository or local package. Offline installation also requires approval.
- A connection failure alone does not establish that the environment is air-gapped. Keep proxy, firewall, and certificate validation controls in place. If the current environment has no viable alternative, report the blocker and prerequisites.

## Run and verify

Check the installed version and help before adapting the documented example. Choose the actual input and an unused output path. Use the minimum required access and scope, and keep internal data local.

```text
trivy fs --scanners vuln --skip-db-update --skip-java-db-update --offline-scan --format json --output out/trivy.json project
```

Check the exit status, stdout, stderr, and generated artifacts. Use the example only with a prepared cached database. Open the report and compare target, packages, installed and fixed versions, and omissions with the lockfile. Report the database date.

## Troubleshooting and alternatives

Diagnose the cause before rerunning the same command. If the database is missing or older than required, request an approved current cache and report the scan as unverified in the meantime. Verify report content and scan status in addition to the presence of JSON. Use Semgrep for source patterns or Gitleaks for repository secrets.

## Report results

Classify the outcome as success, partial success, failure, unable to run, or awaiting user approval. Report the tool and version, why it was selected, whether an existing installation was reused, any installation or environment changes, work performed, artifacts, verification evidence, failures or limits, and alternatives used, as relevant. Mark work that was not run as unverified.

For usage and distribution, see the [official documentation](https://trivy.dev/docs/latest/guide/advanced/air-gap/) and [repository](https://github.com/aquasecurity/trivy).
