---
name: graphviz
description: "Render module dependencies, directed graphs, and hierarchies from DOT to SVG or another format. Use when node layout needs precise control. 노드 배치를 세밀하게 제어하며 모듈 의존성, 방향 그래프 또는 계층 구조를 이미지로 만들 때 사용한다."
metadata:
  routing: "purpose=render; target=graph; output=diagram"
---

# Graphviz

## When to use

Use when DOT needs to control graph layout precisely, such as for directed dependencies. Use dedicated tools for timed animation or slide authoring.

## Environment and dependencies

Identify the OS, shell, runtime, and project configuration. Check project-local dependencies, virtual environments, existing executable paths, and global installs. Reuse a compatible version and leave unrelated versions and settings alone.

Check `dot -V` and supported output formats. Confirm fonts, diagram size in nodes, and graph direction.

## Installation approval and restricted networks

- If a tool or dependency is missing, identify what is needed and why, its target version, official source and install method, scope and environment impact, admin requirements, and any existing alternative. Wait for explicit approval. A task or skill request alone does not grant permission to install.
- Before approval, do not install, download, update, remove, elevate privileges, or change system environment variables or global settings. Check network and security policy and look for an approved internal repository or local package. Offline installation also requires approval.
- A connection failure alone does not establish that the environment is air-gapped. Keep proxy, firewall, and certificate validation controls in place. If the current environment has no viable alternative, report the blocker and prerequisites.

## Run and verify

Check the installed version and help before adapting the documented example. Choose the actual input and an unused output path. Use the minimum required access and scope, and keep internal data local.

```text
dot -Tsvg graph.dot -o out/graph.svg
```

Check the exit status, stdout, stderr, and generated artifacts. Open the SVG and check the expected nodes, edges and directions, overlaps, and clipping.

## Troubleshooting and alternatives

Diagnose the cause before rerunning the same command. For renderer errors, check the format plugin. For cluttered layouts, adjust clusters and graph direction, then compare a sample. Use Mermaid for Markdown flowcharts or PlantUML for UML models.

## Report results

Classify the outcome as success, partial success, failure, unable to run, or awaiting user approval. Report the tool and version, why it was selected, whether an existing installation was reused, any installation or environment changes, work performed, artifacts, verification evidence, failures or limits, and alternatives used, as relevant. Mark work that was not run as unverified.

For usage and distribution, see the [official documentation](https://graphviz.org/doc/info/command.html) and [repository](https://gitlab.com/graphviz/graphviz).
