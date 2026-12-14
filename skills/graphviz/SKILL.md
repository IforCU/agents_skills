---
name: graphviz
description: "Render module dependencies, directed graphs, and hierarchies from DOT to SVG or another format. Use when node layout needs precise control. For flowcharts embedded in Markdown, use mermaid. 노드 배치를 세밀하게 제어하며 모듈 의존성, 방향 그래프 또는 계층 구조를 이미지로 만들 때 사용한다."
metadata:
  routing: "purpose=render; target=graph; output=diagram"
---

# Graphviz

## When to use

Use when DOT needs to control graph layout precisely, such as for directed dependencies. Use dedicated tools for timed animation or slide authoring.

## Environment and approval

Reuse a compatible project-local, virtual-environment, or global installation, and leave unrelated versions and settings alone. If something is missing, report what is needed and why, the version, official source, install scope, and admin needs, then wait for explicit approval. A task or skill request is not approval. Until approved, do not install, download, update, remove, elevate privileges, or change system or global settings. A connection failure does not prove an air-gapped network. Keep proxy, firewall, and certificate checks in place, and report the blocker if no approved alternative exists.

Check `dot -V` and supported output formats. Confirm fonts, diagram size in nodes, and graph direction.

## Run and verify

Check the installed version and help before adapting the example. Use the real input, an unused output path, and the minimum scope, and keep internal data local.

```text
dot -Tsvg graph.dot -o out/graph.svg
```

Check the exit status, stderr, and generated artifacts. Open the SVG and check the expected nodes, edges and directions, overlaps, and clipping.

## Troubleshooting and alternatives

For renderer errors, check the format plugin. For cluttered layouts, adjust clusters and graph direction, then compare a sample. Use Mermaid for Markdown flowcharts or PlantUML for UML models.

## Report results

Report the outcome as success, partial success, failure, unable to run, or awaiting approval, with the tool version, installation or environment changes, artifacts, verification evidence, and limits. Mark anything not run as unverified.

For usage and distribution, see the [official documentation](https://graphviz.org/doc/info/command.html) and [repository](https://gitlab.com/graphviz/graphviz).
