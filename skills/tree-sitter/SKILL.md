---
name: tree-sitter
description: "Inspect source code syntax trees, node types, syntax errors, and query captures, including partly invalid source. 코드의 구문 트리와 노드, 문법 오류를 확인하거나 특정 구문을 찾아볼 때 사용한다."
metadata:
  routing: "purpose=inspect,search; target=syntax-tree; output=matches"
---

# Tree-sitter

## When to use

Use to inspect syntax trees even for partly invalid source or query nodes from a language grammar. Use other tools for text matching, type inference, or runtime behavior.

## Environment and dependencies

Identify the OS, shell, runtime, and project configuration. Check project-local dependencies, virtual environments, existing executable paths, and global installs. Reuse a compatible version and leave unrelated versions and settings alone.

Check `tree-sitter --version`, local grammar paths, configuration, and ABI. If a grammar checkout or parser build is needed, first look for artifacts within the approved scope.

## Installation approval and restricted networks

- If a tool or dependency is missing, identify what is needed and why, its target version, official source and install method, scope and environment impact, admin requirements, and any existing alternative. Wait for explicit approval. A task or skill request alone does not grant permission to install.
- Before approval, do not install, download, update, remove, elevate privileges, or change system environment variables or global settings. Check network and security policy and look for an approved internal repository or local package. Offline installation also requires approval.
- A connection failure alone does not establish that the environment is air-gapped. Keep proxy, firewall, and certificate validation controls in place. If the current environment has no viable alternative, report the blocker and prerequisites.

## Run and verify

Check the installed version and help before adapting the documented example. Choose the actual input and an unused output path. Use the minimum required access and scope, and keep internal data local.

```text
tree-sitter parse sample.js
tree-sitter query query.scm sample.js
```

Check the exit status, stdout, stderr, and generated artifacts. Confirm JavaScript grammar is configured and use the workspace's real query file. Check node types, capture spans, and `ERROR` or `MISSING` nodes.

## Troubleshooting and alternatives

Diagnose the cause before rerunning the same command. If the language is missing, check grammar registration and file extensions. For query errors, compare against the grammar's `node-types`. Use ast-grep for pattern-based search or ripgrep for exact text.

## Report results

Classify the outcome as success, partial success, failure, unable to run, or awaiting user approval. Report the tool and version, why it was selected, whether an existing installation was reused, any installation or environment changes, work performed, artifacts, verification evidence, failures or limits, and alternatives used, as relevant. Mark work that was not run as unverified.

For usage and distribution, see the [official documentation](https://tree-sitter.github.io/tree-sitter/cli/parse.html) and [repository](https://github.com/tree-sitter/tree-sitter).
