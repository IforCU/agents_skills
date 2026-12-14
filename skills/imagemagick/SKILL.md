---
name: imagemagick
description: "Resize or convert batches of still images, make thumbnails, and check dimensions and formats such as PNG and JPEG. For pixel-level analysis or measurement, use opencv. 정지 이미지 여러 장의 크기나 형식을 바꾸고 썸네일을 만들거나 이미지 규격을 확인할 때 사용한다."
metadata:
  routing: "purpose=convert,resize; target=image; output=image"
---

# ImageMagick

## When to use

Use for batch changes to still-image size, format, background, and thumbnails. Use dedicated tools for video encoding or custom pixel-level detection.

## Environment and approval

Reuse a compatible project-local, virtual-environment, or global installation, and leave unrelated versions and settings alone. If something is missing, report what is needed and why, the version, official source, install scope, and admin needs, then wait for explicit approval. A task or skill request is not approval. Until approved, do not install, download, update, remove, elevate privileges, or change system or global settings. A connection failure does not prove an air-gapped network. Keep proxy, firewall, and certificate checks in place, and report the blocker if no approved alternative exists.

Check `magick -version`, `magick -list format`, and, when needed, `magick -list policy`. For restricted formats, look for an approved alternative input format before considering policy changes.

## Run and verify

Check the installed version and help before adapting the example. Use the real input, an unused output path, and the minimum scope, and keep internal data local.

```text
magick input.png -resize '1280x720>' out/preview.png
magick identify out/preview.png
```

Check the exit status, stderr, and generated artifacts. Check output format and dimensions and open a sample to verify transparency, rotation, and color.

## Troubleshooting and alternatives

For delegate errors, check format support and approved helpers. If resource limits are reached, reduce input size and page range. Use OpenCV for computer vision preprocessing or measurement, and FFmpeg for video.

## Report results

Report the outcome as success, partial success, failure, unable to run, or awaiting approval, with the tool version, installation or environment changes, artifacts, verification evidence, and limits. Mark anything not run as unverified.

For usage and distribution, see the [official documentation](https://imagemagick.org/script/command-line-processing.php) and [repository](https://github.com/ImageMagick/ImageMagick).
