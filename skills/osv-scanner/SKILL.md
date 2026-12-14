---
name: osv-scanner
description: "Match your own project's lockfiles, SBOMs, or directories against OSV vulnerability data with OSV-Scanner and report affected packages with installed and fixed versions. Prefer it over trivy when the user names OSV or OSV-Scanner or wants specific lockfiles or SBOMs checked against OSV data. 사용자가 OSV나 OSV-Scanner를 지정했거나 잠금 파일·SBOM을 OSV 데이터와 대조해 의존성 취약점 후보를 확인할 때 사용한다."
metadata:
  routing: "purpose=scan; target=dependencies; output=findings"
---

# OSV-Scanner

## When to use

Use to find candidate known vulnerabilities in the dependencies of a local project with OSV-Scanner, which matches packages from lockfiles, SBOMs, and project directories against the OSV database. Keep external target reconnaissance and attack reproduction out of scope. Make no clean bill of health without database evidence, and never from exit status 0 alone.

Choose between this skill and Trivy by the situation, not by habit:

- Use OSV-Scanner when the user names OSV or OSV-Scanner, wants individual lockfiles or SBOMs (SPDX, CycloneDX) matched against OSV data, or wants OSV advisory IDs in the report.
- Use Trivy when the user names Trivy or a Trivy database cache is already prepared and approved. If the user has no preference, use the tool that is already installed with an approved, prepared database. Run both only when asked to cross-check.
- Use Semgrep for source code patterns and Gitleaks for exposed secrets.

Not covered by this skill unless the user asks for it and approves it: container image scanning (`scan image`), guided remediation (`fix`, experimental, can run package manager scripts and change manifests), call analysis (Go needs the Go toolchain, Rust is experimental and runs build scripts), license scanning (`--licenses` uses deps.dev and does not work with `--offline`), and any other subcommand.

## Environment and approval

Reuse a compatible project-local, virtual-environment, or global installation, and leave unrelated versions and settings alone. If something is missing, report what is needed and why, the version, official source, install scope, and admin needs, then wait for explicit approval. A task or skill request is not approval. Until approved, do not install, download, update, remove, elevate privileges, or change system or global settings. A connection failure does not prove an air-gapped network. Keep proxy, firewall, and certificate checks in place, and report the blocker if no approved alternative exists.

Check `osv-scanner --version` and `osv-scanner scan source --help`.

Pin the version. Take the exact version from the user or the project. If neither gives one, propose v2.7.1, the latest stable release when this skill was written (published 2026-11-09; confirm on the releases page before proposing a newer one). Prefer the official release binary for the platform (for example `osv-scanner_windows_amd64.exe` or `osv-scanner_linux_amd64`, each about 55 to 60 MB) over a package manager that cannot pin the version, and never use `go install ...@latest` or the `latest` container tag. After approval, download the binary and `osv-scanner_SHA256SUMS` from the same release page, compare the SHA-256 digest of the binary with the matching line, and stop if it differs. Each release also carries SLSA provenance (`multiple.intoto.jsonl`) that `slsa-verifier` can check. Put the binary in a user-scope or project-local folder and report the path.

The vulnerability database is a separate download. Offline mode needs one `all.zip` per package ecosystem (for example `npm`, `PyPI`) from the OSV bucket, and the database size is not documented, so report that to the user before requesting approval. Downloading is allowed only after approval, from `https://osv-vulnerabilities.storage.googleapis.com/<ECOSYSTEM>/all.zip` or with `--offline --download-offline-databases`. The documented layout is `<cache>/osv-scalibr/<ECOSYSTEM>/all.zip`, and `<cache>` is set by the environment variable `OSV_SCANNER_LOCAL_DB_CACHE_DIRECTORY` (without it the tool looks in the user cache directory, then the temp directory). Set the variable to a project or approved folder so that results do not depend on stray caches (`export` in POSIX shells, `$env:NAME = "..."` in PowerShell).

## Privacy: offline by default

Default to offline mode with the `--offline` flag. It uses only the local database, downloads nothing, sends no project or dependency information, and fails with an error if the local database is missing. It also turns off transitive dependency resolution (`--no-resolve`).

Online mode is what `osv-scanner` does without `--offline`. Do not use it unless the user approves after being told this: the dependency list leaves the machine. Per the OSV-Scalibr source (`enricher/vulnmatch/osvdev`), each package is queried at the OSV.dev API by package name, ecosystem, and version, or by commit hash for Git or C/C++ sources, so internal package names and versions are disclosed. Maven `pom.xml` transitive resolution queries deps.dev (or Maven Central or a configured registry), and vendored C/C++ version estimation uses the OSV determineversion API. This is source and documentation reading, not an observed network capture. `--offline-vulnerabilities` alone makes only the vulnerability lookup local and still allows those other requests, so do not use it as a privacy measure.

## Run and verify

Check the installed version and help before adapting the examples. Use the real input, an unused output path in an existing folder (a missing parent folder is not created and the run fails with exit 127), and the minimum scope, and keep internal data local. Prefer a resolved lockfile. Versions read from manifests such as `requirements.txt` or `pom.xml` are best effort and may differ from what is installed.

```text
osv-scanner scan source --offline --no-call-analysis=go --all-packages --format json --output-file out/osv.json -r project
osv-scanner scan source --offline --no-call-analysis=go --all-packages --format json --output-file out/osv-lock.json -L project/package-lock.json
osv-scanner scan source --offline --no-call-analysis=go --all-packages --format json --output-file out/osv-sbom.json -L project/bom.cdx.json
osv-scanner scan source --offline --no-call-analysis=go --format sarif --output-file out/osv.sarif -L project/package-lock.json
```

- Directory scan: `-r` also searches subdirectories. It finds lockfiles, SBOMs, and Git directories, and skips files ignored by `.gitignore` unless `--no-ignore` is set, so confirm that no lockfile was skipped.
- Lockfile or SBOM scan: `-L <path>` (long form `--lockfile`) may be repeated. SBOM files are recognized by name (for example `*.cdx.json`, `bom.json`, `*.spdx.json`), and `--sbom` is deprecated. Supported lockfile formats are listed in the official documentation.
- `--no-call-analysis=go` stops the default Go call analysis, which needs the `go` toolchain and may make network requests.
- `--all-packages` adds every scanned package to JSON, SPDX, and CycloneDX output, which is the evidence of what was covered. `--format` also accepts `table` (default), `markdown`, `vertical`, `html`, `spdx-2-3`, and `cyclonedx-1-5`.
- Online mode, only after approval and the notice above, is the same command without `--offline`.
- Database download, only after approval: `osv-scanner scan source --offline --download-offline-databases -L project/package-lock.json`. The official example pairs the download flag with `--offline-vulnerabilities`, which allows other network requests, so use `--offline` when privacy matters.

Exit status (documented return codes): 0 means packages were found and nothing matched; 1 means packages were found and there are vulnerabilities or other findings, so do not treat it as a tool failure; 127 is a general error; 128 means no packages were found, so the target was not checked and is not clean (do not hide it with `--allow-no-lockfiles`). Exit 1 also follows SPDX and CycloneDX output when vulnerabilities exist, although those formats list packages only.

Open the report and compare the package count and names in `--all-packages` output with the lockfile. Report the database date: v2.7.1 prints only the path of each loaded `all.zip` and no database date (checked in an offline run), and a downloaded file's own timestamp may not show when the data was published, so use the `Last-Modified` header of the bucket object (for example from a HEAD request, which is network access that needs approval) and the download date. Treat the findings as candidates to review. Fixed versions come from OSV data, and `--` means no fix is listed.

## False positives

Review each finding against the actual package version and how the project uses it. To suppress a confirmed false positive, add an `osv-scanner.toml` next to the scanned lockfile (it does not apply to child directories, and `--config` replaces all such files). Use `[[IgnoredVulns]]` with the specific `id`, a `reason` that cites the evidence, and an `effectiveUntil` date, and report every ignore rule added. Ignoring an ID also ignores its aliases. Do not add broad rules such as an empty `[[PackageOverrides]]` with `ignore = true`, whole-ecosystem or whole-group ignores, or `--x-exclude` and `--all-vulns` changes that hide findings, and do not lower the scan scope or switch to a weaker output just to get exit status 0.

## Troubleshooting and alternatives

- Local database missing: the offline scan reports an error and exits 127, but it still prints a summary such as `Total 0 packages affected by 0 known vulnerabilities`. Do not read that summary as a clean result. Request an approved database, and report the scan as unverified in the meantime.
- Exit 128: no supported lockfile or SBOM was found. Check the path, `.gitignore` effects, and the file name against the supported list.
- `--licenses` with `--offline` is rejected. License scanning needs online access to deps.dev and an approval.
- Do not fall back to online mode to get past an error. Report the blocker instead.
- Use Trivy when its database is ready, Semgrep for source patterns, or Gitleaks for repository secrets.

## Report results

Report the outcome as success, partial success, failure, unable to run, or awaiting approval, with the tool version and checksum result, offline or online mode, database files and dates, installation or environment changes, artifacts, verification evidence (exit status, package coverage), ignore rules added, and limits. Mark anything not run as unverified.

For usage and distribution, see the [official documentation](https://google.github.io/osv-scanner/) and [repository](https://github.com/google/osv-scanner).
