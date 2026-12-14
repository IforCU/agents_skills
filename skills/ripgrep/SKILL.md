---
name: ripgrep
description: "Find literal strings, symbols, references, and paths in source files and report matching filenames and line numbers. For matches by syntax structure, use ast-grep. 코드에서 특정 문자열이나 함수 이름이 등장하는 파일과 위치를 찾을 때 사용한다."
metadata:
  routing: "purpose=search; target=code,text; output=matches"
---

# ripgrep

## When to use

Use for fast text search for symbols, strings, references, and paths. Use syntax-aware matching for structural patterns and semantic analysis for actual call relationships.

## Environment and approval

Reuse a compatible project-local, virtual-environment, or global installation, and leave unrelated versions and settings alone. If something is missing, report what is needed and why, the version, official source, install scope, and admin needs, then wait for explicit approval. A task or skill request is not approval. Until approved, do not install, download, update, remove, elevate privileges, or change system or global settings. A connection failure does not prove an air-gapped network. Keep proxy, firewall, and certificate checks in place, and report the blocker if no approved alternative exists.

Check `rg --version`, files excluded by default ignore rules, and the target language. Avoid broad searches that include secrets or generated artifacts.

## Run and verify

Check the installed version and help before adapting the example. Use the real input, an unused output path, and the minimum scope, and keep internal data local.

```text
rg -n -F -t py 'create_report' src tests
```

Exit status 1 means no matches and 2 means an error; see stderr for details. Read nearby lines to distinguish definitions, calls, and strings.

## Troubleshooting and alternatives

For no matches, check paths, ignore rules, case, and file type before narrowing the search. Use ast-grep for syntax patterns and Tree-sitter for actual parser nodes.

## Report results

Report the outcome as success, partial success, failure, unable to run, or awaiting approval, with the tool version, installation or environment changes, artifacts, verification evidence, and limits. Mark anything not run as unverified.

For usage and distribution, see the [official documentation](https://github.com/BurntSushi/ripgrep/blob/master/GUIDE.md) and [repository](https://github.com/BurntSushi/ripgrep).
