---
name: tree-sitter
description: "Inspect source code syntax trees, node types, syntax errors, and query captures, including partly invalid source. To search or rewrite code by pattern, use ast-grep. 코드의 구문 트리와 노드, 문법 오류를 확인하거나 특정 구문을 찾아볼 때 사용한다."
metadata:
  routing: "purpose=inspect,search; target=syntax-tree; output=matches"
---

# Tree-sitter

## When to use

Use to inspect syntax trees even for partly invalid source or query nodes from a language grammar. Use other tools for text matching, type inference, or runtime behavior.

## Environment and approval

Reuse a compatible project-local, virtual-environment, or global installation, and leave unrelated versions and settings alone. If something is missing, report what is needed and why, the version, official source, install scope, and admin needs, then wait for explicit approval. A task or skill request is not approval. Until approved, do not install, download, update, remove, elevate privileges, or change system or global settings. A connection failure does not prove an air-gapped network. Keep proxy, firewall, and certificate checks in place, and report the blocker if no approved alternative exists.

Check `tree-sitter --version`, local grammar paths, configuration, and ABI. If a grammar checkout or parser build is needed, first look for artifacts within the approved scope.

## Run and verify

Check the installed version and help before adapting the example. Use the real input, an unused output path, and the minimum scope, and keep internal data local.

```text
tree-sitter parse sample.js
tree-sitter query query.scm sample.js
```

Exit status: `tree-sitter parse` exits nonzero if any parse errors occurred; the query exit status was not verified. Confirm JavaScript grammar is configured and use the workspace's real query file. Check node types, capture spans, and `ERROR` or `MISSING` nodes.

## Troubleshooting and alternatives

If the language is missing, check grammar registration and file extensions. For query errors, compare against the grammar's `node-types`. Use ast-grep for pattern-based search or ripgrep for exact text.

## Report results

Report the outcome as success, partial success, failure, unable to run, or awaiting approval, with the tool version, installation or environment changes, artifacts, verification evidence, and limits. Mark anything not run as unverified.

For usage and distribution, see the [official documentation](https://tree-sitter.github.io/tree-sitter/cli/parse.html) and [repository](https://github.com/tree-sitter/tree-sitter).
