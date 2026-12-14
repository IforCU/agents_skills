---
name: tesseract
description: "Extract OCR text, word positions, and confidence scores from scanned images, including Korean and English text. 스캔한 이미지에서 한글이나 영문 글자와 단어 위치, 인식 신뢰도를 추출할 때 사용한다."
metadata:
  routing: "purpose=extract; target=scanned-image; output=text"
---

# Tesseract

## When to use

Use to produce verifiable OCR text or TSV from scanned images. Prefer other extraction tools for PDFs with embedded text or when only complex table structure is required.

## Environment and dependencies

Identify the OS, shell, runtime, and project configuration. Check project-local dependencies, virtual environments, existing executable paths, and global installs. Reuse a compatible version and leave unrelated versions and settings alone.

Check `tesseract --version` and `tesseract --list-langs`. For mixed Korean input, check the existing `kor` and `eng` data, image resolution, and skew.

## Installation approval and restricted networks

- If a tool or dependency is missing, identify what is needed and why, its target version, official source and install method, scope and environment impact, admin requirements, and any existing alternative. Wait for explicit approval. A task or skill request alone does not grant permission to install.
- Before approval, do not install, download, update, remove, elevate privileges, or change system environment variables or global settings. Check network and security policy and look for an approved internal repository or local package. Offline installation also requires approval.
- A connection failure alone does not establish that the environment is air-gapped. Keep proxy, firewall, and certificate validation controls in place. If the current environment has no viable alternative, report the blocker and prerequisites.

## Run and verify

Check the installed version and help before adapting the documented example. Choose the actual input and an unused output path. Use the minimum required access and scope, and keep internal data local.

```text
tesseract scan.png out/page -l kor+eng tsv
```

Check the exit status, stdout, stderr, and generated artifacts. Check TSV text, positions, and confidence. Compare numbers and Korean characters with the source. For multiple layouts, record recognition errors by region.

## Troubleshooting and alternatives

Diagnose the cause before rerunning the same command. For language errors, check the actual `traineddata` path. If characters merge, check resolution, rotation, and page segmentation mode. Use Docling for multi-page tables and reading order or OpenCV for image correction.

## Report results

Classify the outcome as success, partial success, failure, unable to run, or awaiting user approval. Report the tool and version, why it was selected, whether an existing installation was reused, any installation or environment changes, work performed, artifacts, verification evidence, failures or limits, and alternatives used, as relevant. Mark work that was not run as unverified.

For usage and distribution, see the [official documentation](https://tesseract-ocr.github.io/tessdoc/Command-Line-Usage.html) and [repository](https://github.com/tesseract-ocr/tesseract).
