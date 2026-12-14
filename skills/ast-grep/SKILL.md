---
name: ast-grep
description: "Find code with the same syntax pattern despite different names or whitespace. Use for structural search, refactoring candidates, and previewing edits. 이름이나 공백이 달라도 같은 코드 구조를 찾거나 리팩터링 후보와 수정 결과를 미리 확인할 때 사용한다."
metadata:
  routing: "purpose=search,refactor; target=code; output=matches"
---

# ast-grep

## When to use

Use for structural matches and refactoring candidates across naming or whitespace differences. Use type-aware analysis to establish semantics, and review the scope before applying edits.

## Environment and dependencies

Identify the OS, shell, runtime, and project configuration. Check project-local dependencies, virtual environments, existing executable paths, and global installs. Reuse a compatible version and leave unrelated versions and settings alone.

Check `ast-grep --version`. If using the `sg` alias, confirm it points to ast-grep. Specify the target language and search path.

## Installation approval and restricted networks

- If a tool or dependency is missing, identify what is needed and why, its target version, official source and install method, scope and environment impact, admin requirements, and any existing alternative. Wait for explicit approval. A task or skill request alone does not grant permission to install.
- Before approval, do not install, download, update, remove, elevate privileges, or change system environment variables or global settings. Check network and security policy and look for an approved internal repository or local package. Offline installation also requires approval.
- A connection failure alone does not establish that the environment is air-gapped. Keep proxy, firewall, and certificate validation controls in place. If the current environment has no viable alternative, report the blocker and prerequisites.

## Run and verify

Check the installed version and help before adapting the documented example. Choose the actual input and an unused output path. Use the minimum required access and scope, and keep internal data local.

```text
ast-grep run --lang javascript --pattern 'console.log($A)' src
```

Check the exit status, stdout, stderr, and generated artifacts. Spot-check the matched syntax and captures. For requested replacements, review the preview and diff, confirm the edit scope, and run the relevant project checks.

## Troubleshooting and alternatives

Diagnose the cause before rerunning the same command. For too few matches, check the language and node structure. For too many, narrow the context and file scope. Use ripgrep for literal text or Tree-sitter to inspect raw syntax trees and develop queries.

## Report results

Classify the outcome as success, partial success, failure, unable to run, or awaiting user approval. Report the tool and version, why it was selected, whether an existing installation was reused, any installation or environment changes, work performed, artifacts, verification evidence, failures or limits, and alternatives used, as relevant. Mark work that was not run as unverified.

For usage and distribution, see the [official documentation](https://ast-grep.github.io/reference/cli/run.html) and [repository](https://github.com/ast-grep/ast-grep).
