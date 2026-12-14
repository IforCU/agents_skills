---
name: mermaid
description: "Write Markdown-friendly flowcharts, request flows, and sequence diagrams as text and render them to SVG or other formats. For UML models kept as .puml files, use plantuml. 마크다운과 함께 관리할 순서도, 요청 흐름도나 시퀀스 다이어그램을 텍스트로 작성하고 이미지로 만들 때 사용한다."
metadata:
  routing: "purpose=author,render; target=diagram; output=diagram"
---

# Mermaid CLI

## When to use

Use for flowcharts and sequence diagrams versioned with Markdown. Use dedicated tools for timed animation or complete slide decks.

## Environment and approval

Reuse a compatible project-local, virtual-environment, or global installation, and leave unrelated versions and settings alone. If something is missing, report what is needed and why, the version, official source, install scope, and admin needs, then wait for explicit approval. A task or skill request is not approval. Until approved, do not install, download, update, remove, elevate privileges, or change system or global settings. A connection failure does not prove an air-gapped network. Keep proxy, firewall, and certificate checks in place, and report the blocker if no approved alternative exists.

Check `mmdc --version` and the project's install path. Confirm a compatible local browser and keep renderer permission settings enforced.

## Run and verify

Check the installed version and help before adapting the example. Use the real input, an unused output path, and the minimum scope, and keep internal data local.

```text
mmdc -i flow.mmd -o out/flow.svg
```

Check the exit status, stderr, and generated artifacts. Check that the SVG parses and that nodes, connection directions, and labels match the source. Inspect fonts and clipping in the render.

## Troubleshooting and alternatives

For parse errors, check the line and diagram type. If no browser is available, use an approved local setup or deliver the diagram source. Use Graphviz for layout control, PlantUML for UML, or Manim for animated video.

## Report results

Report the outcome as success, partial success, failure, unable to run, or awaiting approval, with the tool version, installation or environment changes, artifacts, verification evidence, and limits. Mark anything not run as unverified.

For usage and distribution, see the [official documentation](https://github.com/mermaid-js/mermaid-cli#usage) and [repository](https://github.com/mermaid-js/mermaid-cli).
