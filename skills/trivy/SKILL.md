---
name: trivy
description: "Check your own project's package dependencies against a local vulnerability database and report possible matches with installed and fixed versions. 프로젝트 의존성의 알려진 취약점 후보와 현재 설치된 버전, 수정된 버전을 확인할 때 사용한다."
metadata:
  routing: "purpose=scan; target=dependencies; output=findings"
---

# Trivy

## When to use

Use for candidate known vulnerabilities in local dependencies and check installed versions and fixes. Keep external target reconnaissance and attack reproduction out of scope. Make no clean bill of health without database evidence.

## Environment and approval

Reuse a compatible project-local, virtual-environment, or global installation, and leave unrelated versions and settings alone. If something is missing, report what is needed and why, the version, official source, install scope, and admin needs, then wait for explicit approval. A task or skill request is not approval. Until approved, do not install, download, update, remove, elevate privileges, or change system or global settings. A connection failure does not prove an air-gapped network. Keep proxy, firewall, and certificate checks in place, and report the blocker if no approved alternative exists.

Check `trivy --version`, `trivy fs --help`, and the database cache date. Check any required Java database separately. For restricted networks, prevent online lookups and updates.

## Run and verify

Check the installed version and help before adapting the example. Use the real input, an unused output path, and the minimum scope, and keep internal data local.

```text
trivy fs --scanners vuln --skip-db-update --skip-java-db-update --offline-scan --skip-version-check --disable-telemetry --format json --output out/trivy.json project
```

Exit status: the `--exit-code` option sets the code returned when security issues are found; its default was not verified, so do not read the status alone as a clean result. Use the example only with a prepared cached database. `--skip-db-update` and `--skip-java-db-update` only skip database updates and download nothing, so a prepared cache is required. `--offline-scan` only stops the API requests used to identify dependencies and does not skip or supply the database. `--skip-version-check` and `--disable-telemetry` stop the update-check and telemetry connections. Open the report and compare target, packages, installed and fixed versions, and omissions with the lockfile. Report the database date.

## Troubleshooting and alternatives

If the database is missing or older than required, request an approved current cache and report the scan as unverified in the meantime. Verify report content and scan status in addition to the presence of JSON. Use Semgrep for source patterns or Gitleaks for repository secrets.

## Report results

Report the outcome as success, partial success, failure, unable to run, or awaiting approval, with the tool version, installation or environment changes, artifacts, verification evidence, and limits. Mark anything not run as unverified.

For usage and distribution, see the [official documentation](https://trivy.dev/docs/latest/guide/advanced/air-gap/) and [repository](https://github.com/aquasecurity/trivy).
