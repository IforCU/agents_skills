---
name: tesseract
description: "Extract OCR text, word positions, and confidence scores from scanned images, including Korean and English text. For PDFs with tables and layout, use docling. 스캔한 이미지에서 한글이나 영문 글자와 단어 위치, 인식 신뢰도를 추출할 때 사용한다."
metadata:
  routing: "purpose=extract; target=scanned-image; output=text"
---

# Tesseract

## When to use

Use to produce verifiable OCR text or TSV from scanned images. Prefer other extraction tools for PDFs with embedded text or when only complex table structure is required.

## Environment and approval

Reuse a compatible project-local, virtual-environment, or global installation, and leave unrelated versions and settings alone. If something is missing, report what is needed and why, the version, official source, install scope, and admin needs, then wait for explicit approval. A task or skill request is not approval. Until approved, do not install, download, update, remove, elevate privileges, or change system or global settings. A connection failure does not prove an air-gapped network. Keep proxy, firewall, and certificate checks in place, and report the blocker if no approved alternative exists.

Check `tesseract --version` and `tesseract --list-langs`. For mixed Korean input, check the existing `kor` and `eng` data, image resolution, and skew.

## Run and verify

Check the installed version and help before adapting the example. Use the real input, an unused output path, and the minimum scope, and keep internal data local.

```text
tesseract scan.png out/page -l kor+eng tsv
```

Check the exit status, stderr, and generated artifacts. Check TSV text, positions, and confidence. Compare numbers and Korean characters with the source. For multiple layouts, record recognition errors by region.

## Troubleshooting and alternatives

For language errors, check the actual `traineddata` path. If characters merge, check resolution, rotation, and page segmentation mode. Use Docling for multi-page tables and reading order or OpenCV for image correction.

## Report results

Report the outcome as success, partial success, failure, unable to run, or awaiting approval, with the tool version, installation or environment changes, artifacts, verification evidence, and limits. Mark anything not run as unverified.

For usage and distribution, see the [official documentation](https://tesseract-ocr.github.io/tessdoc/Command-Line-Usage.html) and [repository](https://github.com/tesseract-ocr/tesseract).
