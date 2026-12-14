---
name: marp
description: "Author Markdown technical slides and export them as HTML, PDF, or PPTX using Marp CLI. When slide design and visual review are the main task, use presentation-design. 마크다운으로 기술 발표 슬라이드를 만들거나 기존 원고를 HTML, PDF 또는 PPTX로 내보낼 때 사용한다."
metadata:
  routing: "purpose=author,convert; target=markdown-slides; output=html,pdf,pptx"
---

# Marp CLI

## When to use

Use to version technical presentations in Markdown and export to HTML, PDF, or PPTX. If editable native PowerPoint objects or animated technical video are required, evaluate other formats or tools first.

## Environment and approval

Reuse a compatible project-local, virtual-environment, or global installation, and leave unrelated versions and settings alone. If something is missing, report what is needed and why, the version, official source, install scope, and admin needs, then wait for explicit approval. A task or skill request is not approval. Until approved, do not install, download, update, remove, elevate privileges, or change system or global settings. A connection failure does not prove an air-gapped network. Keep proxy, firewall, and certificate checks in place, and report the blocker if no approved alternative exists.

Check `marp --version`, `marp --help`, and the project's existing `node_modules` executable. Confirm the local browser and fonts for PDF or PPTX. Avoid automatic downloads through `npx`. Replace remote images and CSS with approved local assets.

## Run and verify

Check the installed version and help before adapting the example. Use the real input, an unused output path, and the minimum scope, and keep internal data local.

```text
marp slides.md -o out/slides.html
marp slides.md --pdf -o out/slides.pdf
marp slides.md --pptx -o out/slides.pptx
```

Check the exit status, stderr, and generated artifacts. Use `marp: true` and slide separators to structure the deck. Check titles, page count, code wrapping, Korean text, images, and clipping in the exported view. The default PPTX export is image-based, so verify any editability requirement in the actual result.

## Troubleshooting and alternatives

If the browser is missing, consider local HTML output. For missing images, check allowed relative paths and render options. Consider local-file access only for a defined scope of trusted inputs. Use Manim for video or Pandoc or LibreOffice for general document or separate PPTX conversion.

## Report results

Report the outcome as success, partial success, failure, unable to run, or awaiting approval, with the tool version, installation or environment changes, artifacts, verification evidence, and limits. Mark anything not run as unverified.

For usage and distribution, see the [official documentation](https://github.com/marp-team/marp-cli#usage) and [repository](https://github.com/marp-team/marp-cli). For Markdown examples or editable PPTX requirements, read the [technical deck example](references/technical-deck.md).
