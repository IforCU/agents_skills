---
name: ast-grep
description: "Find code with the same syntax pattern despite different names or whitespace. Use for structural search, refactoring candidates, and previewing edits. For plain text search use ripgrep; to inspect parse trees use tree-sitter. 이름이나 공백이 달라도 같은 코드 구조를 찾거나 리팩터링 후보와 수정 결과를 미리 확인할 때 사용한다."
metadata:
  routing: "purpose=search,refactor; target=code; output=matches"
---

# ast-grep

## When to use

Use for structural matches and refactoring candidates across naming or whitespace differences. Use type-aware analysis to establish semantics, and review the scope before applying edits.

## Environment and approval

Reuse a compatible project-local, virtual-environment, or global installation, and leave unrelated versions and settings alone. If something is missing, report what is needed and why, the version, official source, install scope, and admin needs, then wait for explicit approval. A task or skill request is not approval. Until approved, do not install, download, update, remove, elevate privileges, or change system or global settings. A connection failure does not prove an air-gapped network. Keep proxy, firewall, and certificate checks in place, and report the blocker if no approved alternative exists.

Check `ast-grep --version`. If using the `sg` alias, confirm it points to ast-grep. Specify the target language and search path.

## Run and verify

Check the installed version and help before adapting the example. Use the real input, an unused output path, and the minimum scope, and keep internal data local.

```text
ast-grep run --lang javascript --pattern 'console.log($A)' src
```

Exit status: `ast-grep run` exits 0 when at least one match is found and 1 when none is found. Spot-check the matched syntax and captures. For requested replacements, review the preview and diff, confirm the edit scope, and run the relevant project checks.

## Troubleshooting and alternatives

For too few matches, check the language and node structure. For too many, narrow the context and file scope. Use ripgrep for literal text or Tree-sitter to inspect raw syntax trees and develop queries.

## Report results

Report the outcome as success, partial success, failure, unable to run, or awaiting approval, with the tool version, installation or environment changes, artifacts, verification evidence, and limits. Mark anything not run as unverified.

For usage and distribution, see the [official documentation](https://ast-grep.github.io/reference/cli/run.html) and [repository](https://github.com/ast-grep/ast-grep).
