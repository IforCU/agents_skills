---
name: plantuml
description: "Write version-controlled UML class, component, and sequence diagrams as text or render existing files locally. For simple flowcharts embedded in Markdown, use mermaid. 클래스 관계나 시스템 구성, 메시지 순서를 UML 텍스트로 작성하거나 다이어그램 이미지로 만들 때 사용한다."
metadata:
  routing: "purpose=author,render; target=uml; output=diagram"
---

# PlantUML

## When to use

Use for version-controlled text diagrams in UML. Keep arbitrary remote includes, video production, and complete slide authoring out of scope.

## Environment and approval

Reuse a compatible project-local, virtual-environment, or global installation, and leave unrelated versions and settings alone. If something is missing, report what is needed and why, the version, official source, install scope, and admin needs, then wait for explicit approval. A task or skill request is not approval. Until approved, do not install, download, update, remove, elevate privileges, or change system or global settings. A connection failure does not prove an air-gapped network. Keep proxy, firewall, and certificate checks in place, and report the blocker if no approved alternative exists.

Check `java -version` and the JAR's `-version`. Confirm the requested diagram's Graphviz dependency. Use local rendering and omit remote includes.

## Run and verify

Check the installed version and help before adapting the example. Use the real input, an unused output path, and the minimum scope, and keep internal data local.

```text
java -jar plantuml.jar -tsvg -o out diagram.puml
```

Exit status: 0 means success and a nonzero status means an error such as a syntax error; the exact codes differ by version, so check the installed help. Confirm the output path relative to the input directory. Compare message order and class relationships with the source. Open the result to rule out a rendered error image.

## Troubleshooting and alternatives

If certain graph types fail, check Graphviz and fonts. For syntax errors, isolate the failing source line. Use Mermaid for web-friendly flowcharts or Graphviz for DOT graphs.

## Report results

Report the outcome as success, partial success, failure, unable to run, or awaiting approval, with the tool version, installation or environment changes, artifacts, verification evidence, and limits. Mark anything not run as unverified.

For usage and distribution, see the [official documentation](https://plantuml.com/command-line) and [repository](https://github.com/plantuml/plantuml).
