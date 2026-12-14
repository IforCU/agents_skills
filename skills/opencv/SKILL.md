---
name: opencv
description: "Process images or video frames at the pixel level for color conversion, feature detection, and geometric measurements. For simple resizing or format conversion, use imagemagick. 이미지 색상을 변환하거나 특징과 크기를 측정하고 영상 프레임을 분석할 때 사용한다."
metadata:
  routing: "purpose=process,measure; target=image,video; output=measurements,image"
---

# OpenCV

## When to use

Use for image preprocessing, color-space conversion, feature or geometric measurement, and frame-level algorithms. Use simpler tools for resizing alone and validate any model before making accuracy claims.

## Environment and approval

Reuse a compatible project-local, virtual-environment, or global installation, and leave unrelated versions and settings alone. If something is missing, report what is needed and why, the version, official source, install scope, and admin needs, then wait for explicit approval. A task or skill request is not approval. Until approved, do not install, download, update, remove, elevate privileges, or change system or global settings. A connection failure does not prove an air-gapped network. Keep proxy, firewall, and certificate checks in place, and report the blocker if no approved alternative exists.

Check `import cv2` and `cv2.__version__` in the project Python. Use file I/O in headless environments. Check the required video backend or local model weights separately.

## Run and verify

Check the installed version and help before adapting the example. Use the real input, an unused output path, and the minimum scope, and keep internal data local.

```python
import cv2

image = cv2.imread('input.png')
assert image is not None
result = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
assert cv2.imwrite('out/grayscale.png', result)
```

Check the exit status, stderr, and generated artifacts. Compare input and output dimensions, channels, and data types. Check representative pixels or results from a known fixture.

## Troubleshooting and alternatives

If `imread` returns `None`, check the path and decoder. For unexpected colors, check BGR and RGB conventions. Use ImageMagick for simple conversion or FFmpeg for multiple streams.

## Report results

Report the outcome as success, partial success, failure, unable to run, or awaiting approval, with the tool version, installation or environment changes, artifacts, verification evidence, and limits. Mark anything not run as unverified.

For usage and distribution, see the [official documentation](https://docs.opencv.org/4.x/db/deb/tutorial_display_image.html) and [repository](https://github.com/opencv/opencv).
