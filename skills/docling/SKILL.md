---
name: docling
description: "Extract PDF text and tables as Markdown or structured data while preserving reading order and table structure. PDF의 읽기 순서와 표 구조를 유지해 텍스트와 표를 마크다운이나 구조화된 데이터로 추출할 때 사용한다."
metadata:
  routing: "purpose=extract; target=pdf; output=text,table"
---

# Docling

## When to use

Use for layout-aware extraction of PDF text, tables, and reading order. Use a different tool for faithful visual rendering or format-only conversion of authored text.

## Environment and dependencies

Identify the OS, shell, runtime, and project configuration. Check project-local dependencies, virtual environments, existing executable paths, and global installs. Reuse a compatible version and leave unrelated versions and settings alone.

Check `docling convert --help` and the package version in the virtual environment. Confirm the pipeline and OCR models are in the local artifacts path. Keep remote services and automatic downloads disabled.

## Installation approval and restricted networks

- If a tool or dependency is missing, identify what is needed and why, its target version, official source and install method, scope and environment impact, admin requirements, and any existing alternative. Wait for explicit approval. A task or skill request alone does not grant permission to install.
- Before approval, do not install, download, update, remove, elevate privileges, or change system environment variables or global settings. Check network and security policy and look for an approved internal repository or local package. Offline installation also requires approval.
- A connection failure alone does not establish that the environment is air-gapped. Keep proxy, firewall, and certificate validation controls in place. If the current environment has no viable alternative, report the blocker and prerequisites.

## Run and verify

Check the installed version and help before adapting the documented example. Choose the actual input and an unused output path. Use the minimum required access and scope, and keep internal data local.

```text
docling convert --artifacts-path models --to md --output out input.pdf
```

Check the exit status, stdout, stderr, and generated artifacts. Compare the document and tables in the new output directory with sample pages from the source. Record omitted pages or captions and any reading-order errors.

## Troubleshooting and alternatives

Diagnose the cause before rerunning the same command. For cache errors, identify the missing pipeline files. For poor table extraction, inspect the source page and assess whether it needs OCR. Use Tesseract for scan-only OCR, Pandoc for authored text conversion, or LibreOffice for visual Office rendering.

## Report results

Classify the outcome as success, partial success, failure, unable to run, or awaiting user approval. Report the tool and version, why it was selected, whether an existing installation was reused, any installation or environment changes, work performed, artifacts, verification evidence, failures or limits, and alternatives used, as relevant. Mark work that was not run as unverified.

For usage and distribution, see the [official documentation](https://docling-project.github.io/docling/reference/cli/) and [repository](https://github.com/docling-project/docling). Check local model cache and pipeline options in the [offline guide](https://docling-project.github.io/docling/usage/advanced_options/).
