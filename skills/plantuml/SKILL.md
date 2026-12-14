---
name: plantuml
description: "Write version-controlled UML class, component, and sequence diagrams as text or render existing files locally. 클래스 관계나 시스템 구성, 메시지 순서를 UML 텍스트로 작성하거나 다이어그램 이미지로 만들 때 사용한다."
metadata:
  routing: "purpose=author,render; target=uml; output=diagram"
---

# PlantUML

## When to use

Use for version-controlled text diagrams in UML. Keep arbitrary remote includes, video production, and complete slide authoring out of scope.

## Environment and dependencies

Identify the OS, shell, runtime, and project configuration. Check project-local dependencies, virtual environments, existing executable paths, and global installs. Reuse a compatible version and leave unrelated versions and settings alone.

Check `java -version` and the JAR's `-version`. Confirm the requested diagram's Graphviz dependency. Use local rendering and omit remote includes.

## Installation approval and restricted networks

- If a tool or dependency is missing, identify what is needed and why, its target version, official source and install method, scope and environment impact, admin requirements, and any existing alternative. Wait for explicit approval. A task or skill request alone does not grant permission to install.
- Before approval, do not install, download, update, remove, elevate privileges, or change system environment variables or global settings. Check network and security policy and look for an approved internal repository or local package. Offline installation also requires approval.
- A connection failure alone does not establish that the environment is air-gapped. Keep proxy, firewall, and certificate validation controls in place. If the current environment has no viable alternative, report the blocker and prerequisites.

## Run and verify

Check the installed version and help before adapting the documented example. Choose the actual input and an unused output path. Use the minimum required access and scope, and keep internal data local.

```text
java -jar plantuml.jar -tsvg -o out diagram.puml
```

Check the exit status, stdout, stderr, and generated artifacts. Confirm the output path relative to the input directory. Compare message order and class relationships with the source. Open the result to rule out a rendered error image.

## Troubleshooting and alternatives

Diagnose the cause before rerunning the same command. If certain graph types fail, check Graphviz and fonts. For syntax errors, isolate the failing source line. Use Mermaid for web-friendly flowcharts or Graphviz for DOT graphs.

## Report results

Classify the outcome as success, partial success, failure, unable to run, or awaiting user approval. Report the tool and version, why it was selected, whether an existing installation was reused, any installation or environment changes, work performed, artifacts, verification evidence, failures or limits, and alternatives used, as relevant. Mark work that was not run as unverified.

For usage and distribution, see the [official documentation](https://plantuml.com/command-line) and [repository](https://github.com/plantuml/plantuml).
