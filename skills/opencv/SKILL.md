---
name: opencv
description: "Process images or video frames at the pixel level for color conversion, feature detection, and geometric measurements. 이미지 색상을 변환하거나 특징과 크기를 측정하고 영상 프레임을 분석할 때 사용한다."
metadata:
  routing: "purpose=process,measure; target=image,video; output=measurements,image"
---

# OpenCV

## When to use

Use for image preprocessing, color-space conversion, feature or geometric measurement, and frame-level algorithms. Use simpler tools for resizing alone and validate any model before making accuracy claims.

## Environment and dependencies

Identify the OS, shell, runtime, and project configuration. Check project-local dependencies, virtual environments, existing executable paths, and global installs. Reuse a compatible version and leave unrelated versions and settings alone.

Check `import cv2` and `cv2.__version__` in the project Python. Use file I/O in headless environments. Check the required video backend or local model weights separately.

## Installation approval and restricted networks

- If a tool or dependency is missing, identify what is needed and why, its target version, official source and install method, scope and environment impact, admin requirements, and any existing alternative. Wait for explicit approval. A task or skill request alone does not grant permission to install.
- Before approval, do not install, download, update, remove, elevate privileges, or change system environment variables or global settings. Check network and security policy and look for an approved internal repository or local package. Offline installation also requires approval.
- A connection failure alone does not establish that the environment is air-gapped. Keep proxy, firewall, and certificate validation controls in place. If the current environment has no viable alternative, report the blocker and prerequisites.

## Run and verify

Check the installed version and help before adapting the documented example. Choose the actual input and an unused output path. Use the minimum required access and scope, and keep internal data local.

```python
import cv2

image = cv2.imread('input.png')
assert image is not None
result = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
assert cv2.imwrite('out/grayscale.png', result)
```

Check the exit status, stdout, stderr, and generated artifacts. Compare input and output dimensions, channels, and data types. Check representative pixels or results from a known fixture.

## Troubleshooting and alternatives

Diagnose the cause before rerunning the same command. If `imread` returns `None`, check the path and decoder. For unexpected colors, check BGR and RGB conventions. Use ImageMagick for simple conversion or FFmpeg for multiple streams.

## Report results

Classify the outcome as success, partial success, failure, unable to run, or awaiting user approval. Report the tool and version, why it was selected, whether an existing installation was reused, any installation or environment changes, work performed, artifacts, verification evidence, failures or limits, and alternatives used, as relevant. Mark work that was not run as unverified.

For usage and distribution, see the [official documentation](https://docs.opencv.org/4.x/db/deb/tutorial_display_image.html) and [repository](https://github.com/opencv/opencv).
