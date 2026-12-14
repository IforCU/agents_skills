---
name: libreoffice
description: "Convert Word, Excel, PowerPoint, and other Office documents, or render them to PDF with their page layout. 문서, 스프레드시트, 발표 자료의 형식을 변환하거나 페이지 배치를 살려 PDF로 만들 때 사용한다."
metadata:
  routing: "purpose=convert,render; target=office-document; output=pdf,document"
---

# LibreOffice

## When to use

Use for visually rendering Office documents to PDF or converting between Office formats. Use other tools to extract PDF layout data, OCR scans, or convert document structure to Markdown.

## Environment and dependencies

Identify the OS, shell, runtime, and project configuration. Check project-local dependencies, virtual environments, existing executable paths, and global installs. Reuse a compatible version and leave unrelated versions and settings alone.

Check `soffice --version`, source fonts, conversion filters, and the output directory. Use a task-specific user profile if the running GUI profile conflicts.

## Installation approval and restricted networks

- If a tool or dependency is missing, identify what is needed and why, its target version, official source and install method, scope and environment impact, admin requirements, and any existing alternative. Wait for explicit approval. A task or skill request alone does not grant permission to install.
- Before approval, do not install, download, update, remove, elevate privileges, or change system environment variables or global settings. Check network and security policy and look for an approved internal repository or local package. Offline installation also requires approval.
- A connection failure alone does not establish that the environment is air-gapped. Keep proxy, firewall, and certificate validation controls in place. If the current environment has no viable alternative, report the blocker and prerequisites.

## Run and verify

Check the installed version and help before adapting the documented example. Choose the actual input and an unused output path. Use the minimum required access and scope, and keep internal data local.

```text
soffice --headless --convert-to pdf --outdir out report.docx
```

Check the exit status, stdout, stderr, and generated artifacts. Confirm that a PDF was created and compare page count, table breaks, font substitutions, and headers with the source.

## Troubleshooting and alternatives

Diagnose the cause before rerunning the same command. For missing output, check running processes, profile locks, file format, and name collisions. Resolve write errors within the task scope. Use Pandoc for document structure conversion or Docling for PDF extraction.

## Report results

Classify the outcome as success, partial success, failure, unable to run, or awaiting user approval. Report the tool and version, why it was selected, whether an existing installation was reused, any installation or environment changes, work performed, artifacts, verification evidence, failures or limits, and alternatives used, as relevant. Mark work that was not run as unverified.

For usage and distribution, see the [official documentation](https://help.libreoffice.org/latest/en-US/text/shared/guide/start_parameters.html) and [repository](https://github.com/LibreOffice/core).
