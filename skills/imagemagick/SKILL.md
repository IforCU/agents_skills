---
name: imagemagick
description: "Resize or convert batches of still images, make thumbnails, and check dimensions and formats such as PNG and JPEG. 정지 이미지 여러 장의 크기나 형식을 바꾸고 썸네일을 만들거나 이미지 규격을 확인할 때 사용한다."
metadata:
  routing: "purpose=convert,resize; target=image; output=image"
---

# ImageMagick

## When to use

Use for batch changes to still-image size, format, background, and thumbnails. Use dedicated tools for video encoding or custom pixel-level detection.

## Environment and dependencies

Identify the OS, shell, runtime, and project configuration. Check project-local dependencies, virtual environments, existing executable paths, and global installs. Reuse a compatible version and leave unrelated versions and settings alone.

Check `magick -version`, `magick -list format`, and, when needed, `magick -list policy`. For restricted formats, look for an approved alternative input format before considering policy changes.

## Installation approval and restricted networks

- If a tool or dependency is missing, identify what is needed and why, its target version, official source and install method, scope and environment impact, admin requirements, and any existing alternative. Wait for explicit approval. A task or skill request alone does not grant permission to install.
- Before approval, do not install, download, update, remove, elevate privileges, or change system environment variables or global settings. Check network and security policy and look for an approved internal repository or local package. Offline installation also requires approval.
- A connection failure alone does not establish that the environment is air-gapped. Keep proxy, firewall, and certificate validation controls in place. If the current environment has no viable alternative, report the blocker and prerequisites.

## Run and verify

Check the installed version and help before adapting the documented example. Choose the actual input and an unused output path. Use the minimum required access and scope, and keep internal data local.

```text
magick input.png -resize '1280x720>' out/preview.png
magick identify out/preview.png
```

Check the exit status, stdout, stderr, and generated artifacts. Check output format and dimensions and open a sample to verify transparency, rotation, and color.

## Troubleshooting and alternatives

Diagnose the cause before rerunning the same command. For delegate errors, check format support and approved helpers. If resource limits are reached, reduce input size and page range. Use OpenCV for computer vision preprocessing or measurement, and FFmpeg for video.

## Report results

Classify the outcome as success, partial success, failure, unable to run, or awaiting user approval. Report the tool and version, why it was selected, whether an existing installation was reused, any installation or environment changes, work performed, artifacts, verification evidence, failures or limits, and alternatives used, as relevant. Mark work that was not run as unverified.

For usage and distribution, see the [official documentation](https://imagemagick.org/script/command-line-processing.php) and [repository](https://github.com/ImageMagick/ImageMagick).
