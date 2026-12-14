---
name: pandoc
description: "Convert authored Markdown, HTML, or DOCX documents while preserving structure such as headings, tables, links, and footnotes. 문서의 제목과 표, 각주를 유지하며 마크다운이나 워드 문서 형식을 변환할 때 사용한다."
metadata:
  routing: "purpose=convert; target=document; output=document"
---

# Pandoc

## When to use

Use to convert the structure of authored documents such as Markdown, HTML, and DOCX. Use other tools to OCR scans or reconstruct a PDF's original visual layout.

## Environment and dependencies

Identify the OS, shell, runtime, and project configuration. Check project-local dependencies, virtual environments, existing executable paths, and global installs. Reuse a compatible version and leave unrelated versions and settings alone.

Check `pandoc --version`, `--list-input-formats`, and `--list-output-formats`. Check PDF engines, templates, and filters only when the requested format needs them.

## Installation approval and restricted networks

- If a tool or dependency is missing, identify what is needed and why, its target version, official source and install method, scope and environment impact, admin requirements, and any existing alternative. Wait for explicit approval. A task or skill request alone does not grant permission to install.
- Before approval, do not install, download, update, remove, elevate privileges, or change system environment variables or global settings. Check network and security policy and look for an approved internal repository or local package. Offline installation also requires approval.
- A connection failure alone does not establish that the environment is air-gapped. Keep proxy, firewall, and certificate validation controls in place. If the current environment has no viable alternative, report the blocker and prerequisites.

## Run and verify

Check the installed version and help before adapting the documented example. Choose the actual input and an unused output path. Use the minimum required access and scope, and keep internal data local.

```text
pandoc --from=gfm --to=docx --output=out/report.docx report.md
```

Check the exit status, stdout, stderr, and generated artifacts. Confirm headings, tables, footnotes, and links survive conversion. If needed, read the generated DOCX back with Pandoc to compare its structure and inspect a sample in a viewer.

## Troubleshooting and alternatives

Diagnose the cause before rerunning the same command. For missing assets, check relative paths and the working directory. If the PDF engine is missing, follow the approval procedure or offer an available output format. Use LibreOffice for visual Office rendering or Docling for layout-aware PDF extraction.

## Report results

Classify the outcome as success, partial success, failure, unable to run, or awaiting user approval. Report the tool and version, why it was selected, whether an existing installation was reused, any installation or environment changes, work performed, artifacts, verification evidence, failures or limits, and alternatives used, as relevant. Mark work that was not run as unverified.

For usage and distribution, see the [official documentation](https://pandoc.org/MANUAL.html) and [repository](https://github.com/jgm/pandoc).
