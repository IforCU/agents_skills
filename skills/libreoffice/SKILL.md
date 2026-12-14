---
name: libreoffice
description: "Convert Word, Excel, PowerPoint, and other Office documents, or render them to PDF with their page layout. For Markdown sources use pandoc; for Marp decks use marp. 문서, 스프레드시트, 발표 자료의 형식을 변환하거나 페이지 배치를 살려 PDF로 만들 때 사용한다."
metadata:
  routing: "purpose=convert,render; target=office-document; output=pdf,document"
---

# LibreOffice

## When to use

Use for visually rendering Office documents to PDF or converting between Office formats. Use other tools to extract PDF layout data, OCR scans, or convert document structure to Markdown.

## Environment and approval

Reuse a compatible project-local, virtual-environment, or global installation, and leave unrelated versions and settings alone. If something is missing, report what is needed and why, the version, official source, install scope, and admin needs, then wait for explicit approval. A task or skill request is not approval. Until approved, do not install, download, update, remove, elevate privileges, or change system or global settings. A connection failure does not prove an air-gapped network. Keep proxy, firewall, and certificate checks in place, and report the blocker if no approved alternative exists.

Check `soffice --version`, source fonts, conversion filters, and the output directory. Use a task-specific user profile if the running GUI profile conflicts.

## Run and verify

Check the installed version and help before adapting the example. Use the real input, an unused output path, and the minimum scope, and keep internal data local.

```text
soffice --headless --convert-to pdf --outdir out report.docx
```

Check the exit status, stderr, and generated artifacts. Confirm that a PDF was created and compare page count, table breaks, font substitutions, and headers with the source.

## Troubleshooting and alternatives

For missing output, check running processes, profile locks, file format, and name collisions. Resolve write errors within the task scope. Use Pandoc for document structure conversion or Docling for PDF extraction.

## Report results

Report the outcome as success, partial success, failure, unable to run, or awaiting approval, with the tool version, installation or environment changes, artifacts, verification evidence, and limits. Mark anything not run as unverified.

For usage and distribution, see the [official documentation](https://help.libreoffice.org/latest/en-US/text/shared/guide/start_parameters.html) and [repository](https://github.com/LibreOffice/core).
