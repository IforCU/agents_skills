---
name: ffmpeg
description: "Convert or trim existing video, extract audio, and inspect codecs, resolution, and duration with FFmpeg and ffprobe. 기존 영상을 변환하거나 자르고 음성을 추출하거나 코덱, 해상도, 재생 시간을 확인할 때 사용한다."
metadata:
  routing: "purpose=convert,inspect; target=video,audio; output=video,audio,metadata"
---

# FFmpeg

## When to use

Use for video conversion and trimming, audio extraction, stream inspection, and preparing final video deliverables. Use a scene authoring tool for new explainer footage or a computer vision tool for object detection.

## Environment and approval

Reuse a compatible project-local, virtual-environment, or global installation, and leave unrelated versions and settings alone. If something is missing, report what is needed and why, the version, official source, install scope, and admin needs, then wait for explicit approval. A task or skill request is not approval. Until approved, do not install, download, update, remove, elevate privileges, or change system or global settings. A connection failure does not prove an air-gapped network. Keep proxy, firewall, and certificate checks in place, and report the blocker if no approved alternative exists.

Check `ffmpeg -version`, `ffprobe -version`, `ffmpeg -encoders`, and `ffmpeg -filters` for build capabilities.

## Run and verify

Check the installed version and help before adapting the example. Use the real input, an unused output path, and the minimum scope, and keep internal data local.

```text
ffmpeg -n -i input.mov -map 0:v:0 -map '0:a?' -c:v libx264 -c:a aac out/video.mp4
ffprobe -v error -show_streams -show_format -of json out/video.mp4
```

Check the exit status, stderr, and generated artifacts. Run the example only if the build supports `libx264` and `aac`. Verify dimensions, codecs, duration, and the presence of audio with ffprobe, then play a short sample.

## Troubleshooting and alternatives

If an encoder is missing, look for a codec in the existing build that meets the output requirements. For irregular timestamps, inspect the source stream first. Use Manim for original scenes or ImageMagick for still-image conversion.

## Report results

Report the outcome as success, partial success, failure, unable to run, or awaiting approval, with the tool version, installation or environment changes, artifacts, verification evidence, and limits. Mark anything not run as unverified.

For usage and distribution, see the [official documentation](https://ffmpeg.org/ffmpeg.html) and [repository](https://github.com/FFmpeg/FFmpeg).
