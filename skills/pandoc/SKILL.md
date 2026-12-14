---
name: pandoc
description: "Convert authored Markdown, HTML, or DOCX documents while preserving structure such as headings, tables, links, and footnotes. For page-faithful Office-to-PDF use libreoffice; for slide decks use marp. 문서의 제목과 표, 각주를 유지하며 마크다운이나 워드 문서 형식을 변환할 때 사용한다."
metadata:
  routing: "purpose=convert; target=document; output=document"
---

# Pandoc

## When to use

Use to convert the structure of authored documents such as Markdown, HTML, and DOCX. Use other tools to OCR scans or reconstruct a PDF's original visual layout.

## Environment and approval

Reuse a compatible project-local, virtual-environment, or global installation, and leave unrelated versions and settings alone. If something is missing, report what is needed and why, the version, official source, install scope, and admin needs, then wait for explicit approval. A task or skill request is not approval. Until approved, do not install, download, update, remove, elevate privileges, or change system or global settings. A connection failure does not prove an air-gapped network. Keep proxy, firewall, and certificate checks in place, and report the blocker if no approved alternative exists.

Check `pandoc --version`, `--list-input-formats`, and `--list-output-formats`. Check PDF engines, templates, and filters only when the requested format needs them.

## Run and verify

Check the installed version and help before adapting the example. Use the real input, an unused output path, and the minimum scope, and keep internal data local.

```text
pandoc --from=gfm --to=docx --output=out/report.docx report.md
```

Exit status: 0 means success; a nonzero code names the error class (for example 43 for a PDF error, 47 for a missing PDF program, 64 for a parse error). Confirm headings, tables, footnotes, and links survive conversion. If needed, read the generated DOCX back with Pandoc to compare its structure and inspect a sample in a viewer.

## Troubleshooting and alternatives

For missing assets, check relative paths and the working directory. If the PDF engine is missing, follow the approval procedure or offer an available output format. Use LibreOffice for visual Office rendering or Docling for layout-aware PDF extraction.

## Report results

Report the outcome as success, partial success, failure, unable to run, or awaiting approval, with the tool version, installation or environment changes, artifacts, verification evidence, and limits. Mark anything not run as unverified.

For usage and distribution, see the [official documentation](https://pandoc.org/MANUAL.html) and [repository](https://github.com/jgm/pandoc).
