---
name: marp
description: "Author Markdown technical slides and export them as HTML, PDF, or PPTX using Marp CLI. 마크다운으로 기술 발표 슬라이드를 만들거나 기존 원고를 HTML, PDF 또는 PPTX로 내보낼 때 사용한다."
metadata:
  routing: "purpose=author,convert; target=markdown-slides; output=html,pdf,pptx"
---

# Marp CLI

## When to use

Use to version technical presentations in Markdown and export to HTML, PDF, or PPTX. If editable native PowerPoint objects or animated technical video are required, evaluate other formats or tools first.

## Environment and dependencies

Identify the OS, shell, runtime, and project configuration. Check project-local dependencies, virtual environments, existing executable paths, and global installs. Reuse a compatible version and leave unrelated versions and settings alone.

Check `marp --version`, `marp --help`, and the project's existing `node_modules` executable. Confirm the local browser and fonts for PDF or PPTX. Avoid automatic downloads through `npx`. Replace remote images and CSS with approved local assets.

## Installation approval and restricted networks

- If a tool or dependency is missing, identify what is needed and why, its target version, official source and install method, scope and environment impact, admin requirements, and any existing alternative. Wait for explicit approval. A task or skill request alone does not grant permission to install.
- Before approval, do not install, download, update, remove, elevate privileges, or change system environment variables or global settings. Check network and security policy and look for an approved internal repository or local package. Offline installation also requires approval.
- A connection failure alone does not establish that the environment is air-gapped. Keep proxy, firewall, and certificate validation controls in place. If the current environment has no viable alternative, report the blocker and prerequisites.

## Run and verify

Check the installed version and help before adapting the documented example. Choose the actual input and an unused output path. Use the minimum required access and scope, and keep internal data local.

```text
marp slides.md -o out/slides.html
marp slides.md --pdf -o out/slides.pdf
marp slides.md --pptx -o out/slides.pptx
```

Check the exit status, stdout, stderr, and generated artifacts. Use `marp: true` and slide separators to structure the deck. Check titles, page count, code wrapping, Korean text, images, and clipping in the exported view. The default PPTX export is image-based, so verify any editability requirement in the actual result.

## Troubleshooting and alternatives

Diagnose the cause before rerunning the same command. If the browser is missing, consider local HTML output. For missing images, check allowed relative paths and render options. Consider local-file access only for a defined scope of trusted inputs. Use Manim for video or Pandoc or LibreOffice for general document or separate PPTX conversion.

## Report results

Classify the outcome as success, partial success, failure, unable to run, or awaiting user approval. Report the tool and version, why it was selected, whether an existing installation was reused, any installation or environment changes, work performed, artifacts, verification evidence, failures or limits, and alternatives used, as relevant. Mark work that was not run as unverified.

For usage and distribution, see the [official documentation](https://github.com/marp-team/marp-cli#usage) and [repository](https://github.com/marp-team/marp-cli). For Markdown examples or editable PPTX requirements, read the [technical deck example](references/technical-deck.md).
