---
name: ripgrep
description: "Find literal strings, symbols, references, and paths in source files and report matching filenames and line numbers. 코드에서 특정 문자열이나 함수 이름이 등장하는 파일과 위치를 찾을 때 사용한다."
metadata:
  routing: "purpose=search; target=code,text; output=matches"
---

# ripgrep

## When to use

Use for fast text search for symbols, strings, references, and paths. Use syntax-aware matching for structural patterns and semantic analysis for actual call relationships.

## Environment and dependencies

Identify the OS, shell, runtime, and project configuration. Check project-local dependencies, virtual environments, existing executable paths, and global installs. Reuse a compatible version and leave unrelated versions and settings alone.

Check `rg --version`, files excluded by default ignore rules, and the target language. Avoid broad searches that include secrets or generated artifacts.

## Installation approval and restricted networks

- If a tool or dependency is missing, identify what is needed and why, its target version, official source and install method, scope and environment impact, admin requirements, and any existing alternative. Wait for explicit approval. A task or skill request alone does not grant permission to install.
- Before approval, do not install, download, update, remove, elevate privileges, or change system environment variables or global settings. Check network and security policy and look for an approved internal repository or local package. Offline installation also requires approval.
- A connection failure alone does not establish that the environment is air-gapped. Keep proxy, firewall, and certificate validation controls in place. If the current environment has no viable alternative, report the blocker and prerequisites.

## Run and verify

Check the installed version and help before adapting the documented example. Choose the actual input and an unused output path. Use the minimum required access and scope, and keep internal data local.

```text
rg -n -F -t py 'create_report' src tests
```

Check the exit status, stdout, stderr, and generated artifacts. Read nearby lines to distinguish definitions, calls, and strings. Interpret exit status 1 as no matches and status 2 as an error, with stderr for details.

## Troubleshooting and alternatives

Diagnose the cause before rerunning the same command. For no matches, check paths, ignore rules, case, and file type before narrowing the search. Use ast-grep for syntax patterns and Tree-sitter for actual parser nodes.

## Report results

Classify the outcome as success, partial success, failure, unable to run, or awaiting user approval. Report the tool and version, why it was selected, whether an existing installation was reused, any installation or environment changes, work performed, artifacts, verification evidence, failures or limits, and alternatives used, as relevant. Mark work that was not run as unverified.

For usage and distribution, see the [official documentation](https://github.com/BurntSushi/ripgrep/blob/master/GUIDE.md) and [repository](https://github.com/BurntSushi/ripgrep).
