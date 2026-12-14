---
name: docling
description: "Extract PDF text and tables as Markdown or structured data while preserving reading order and table structure. PDFFor OCR of standalone scanned images, use tesseract. 의 읽기 순서와 표 구조를 유지해 텍스트와 표를 마크다운이나 구조화된 데이터로 추출할 때 사용한다."
metadata:
  routing: "purpose=extract; target=pdf; output=text,table"
---

# Docling

## When to use

Use for layout-aware extraction of PDF text, tables, and reading order. Use a different tool for faithful visual rendering or format-only conversion of authored text.

## Environment and approval

Reuse a compatible project-local, virtual-environment, or global installation, and leave unrelated versions and settings alone. If something is missing, report what is needed and why, the version, official source, install scope, and admin needs, then wait for explicit approval. A task or skill request is not approval. Until approved, do not install, download, update, remove, elevate privileges, or change system or global settings. A connection failure does not prove an air-gapped network. Keep proxy, firewall, and certificate checks in place, and report the blocker if no approved alternative exists.

Check `docling convert --help` and the package version in the virtual environment. Confirm the pipeline and OCR models are in the local artifacts path. Keep remote services and automatic downloads disabled.

## Run and verify

Check the installed version and help before adapting the example. Use the real input, an unused output path, and the minimum scope, and keep internal data local.

```text
docling convert --artifacts-path models --to md --output out input.pdf
```

Check the exit status, stderr, and generated artifacts. Compare the document and tables in the new output directory with sample pages from the source. Record omitted pages or captions and any reading-order errors.

## Troubleshooting and alternatives

For cache errors, identify the missing pipeline files. For poor table extraction, inspect the source page and assess whether it needs OCR. Use Tesseract for scan-only OCR, Pandoc for authored text conversion, or LibreOffice for visual Office rendering.

## Report results

Report the outcome as success, partial success, failure, unable to run, or awaiting approval, with the tool version, installation or environment changes, artifacts, verification evidence, and limits. Mark anything not run as unverified.

For usage and distribution, see the [official documentation](https://docling-project.github.io/docling/reference/cli/) and [repository](https://github.com/docling-project/docling). Check local model cache and pipeline options in the [offline guide](https://docling-project.github.io/docling/usage/advanced_options/).
