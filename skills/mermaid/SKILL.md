---
name: mermaid
description: "Write Markdown-friendly flowcharts, request flows, and sequence diagrams as text and render them to SVG or other formats. 마크다운과 함께 관리할 순서도, 요청 흐름도나 시퀀스 다이어그램을 텍스트로 작성하고 이미지로 만들 때 사용한다."
metadata:
  routing: "purpose=author,render; target=diagram; output=diagram"
---

# Mermaid CLI

## When to use

Use for flowcharts and sequence diagrams versioned with Markdown. Use dedicated tools for timed animation or complete slide decks.

## Environment and dependencies

Identify the OS, shell, runtime, and project configuration. Check project-local dependencies, virtual environments, existing executable paths, and global installs. Reuse a compatible version and leave unrelated versions and settings alone.

Check `mmdc --version` and the project's install path. Confirm a compatible local browser and keep renderer permission settings enforced.

## Installation approval and restricted networks

- If a tool or dependency is missing, identify what is needed and why, its target version, official source and install method, scope and environment impact, admin requirements, and any existing alternative. Wait for explicit approval. A task or skill request alone does not grant permission to install.
- Before approval, do not install, download, update, remove, elevate privileges, or change system environment variables or global settings. Check network and security policy and look for an approved internal repository or local package. Offline installation also requires approval.
- A connection failure alone does not establish that the environment is air-gapped. Keep proxy, firewall, and certificate validation controls in place. If the current environment has no viable alternative, report the blocker and prerequisites.

## Run and verify

Check the installed version and help before adapting the documented example. Choose the actual input and an unused output path. Use the minimum required access and scope, and keep internal data local.

```text
mmdc -i flow.mmd -o out/flow.svg
```

Check the exit status, stdout, stderr, and generated artifacts. Check that the SVG parses and that nodes, connection directions, and labels match the source. Inspect fonts and clipping in the render.

## Troubleshooting and alternatives

Diagnose the cause before rerunning the same command. For parse errors, check the line and diagram type. If no browser is available, use an approved local setup or deliver the diagram source. Use Graphviz for layout control, PlantUML for UML, or Manim for animated video.

## Report results

Classify the outcome as success, partial success, failure, unable to run, or awaiting user approval. Report the tool and version, why it was selected, whether an existing installation was reused, any installation or environment changes, work performed, artifacts, verification evidence, failures or limits, and alternatives used, as relevant. Mark work that was not run as unverified.

For usage and distribution, see the [official documentation](https://github.com/mermaid-js/mermaid-cli#usage) and [repository](https://github.com/mermaid-js/mermaid-cli).
