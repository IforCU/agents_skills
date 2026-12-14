---
name: ffmpeg
description: "Convert or trim existing video, extract audio, and inspect codecs, resolution, and duration with FFmpeg and ffprobe. 기존 영상을 변환하거나 자르고 음성을 추출하거나 코덱, 해상도, 재생 시간을 확인할 때 사용한다."
metadata:
  routing: "purpose=convert,inspect; target=video,audio; output=video,audio,metadata"
---

# FFmpeg

## When to use

Use for video conversion and trimming, audio extraction, stream inspection, and preparing final video deliverables. Use a scene authoring tool for new explainer footage or a computer vision tool for object detection.

## Environment and dependencies

Identify the OS, shell, runtime, and project configuration. Check project-local dependencies, virtual environments, existing executable paths, and global installs. Reuse a compatible version and leave unrelated versions and settings alone.

Check `ffmpeg -version`, `ffprobe -version`, `ffmpeg -encoders`, and `ffmpeg -filters` for build capabilities.

## Installation approval and restricted networks

- If a tool or dependency is missing, identify what is needed and why, its target version, official source and install method, scope and environment impact, admin requirements, and any existing alternative. Wait for explicit approval. A task or skill request alone does not grant permission to install.
- Before approval, do not install, download, update, remove, elevate privileges, or change system environment variables or global settings. Check network and security policy and look for an approved internal repository or local package. Offline installation also requires approval.
- A connection failure alone does not establish that the environment is air-gapped. Keep proxy, firewall, and certificate validation controls in place. If the current environment has no viable alternative, report the blocker and prerequisites.

## Run and verify

Check the installed version and help before adapting the documented example. Choose the actual input and an unused output path. Use the minimum required access and scope, and keep internal data local.

```text
ffmpeg -n -i input.mov -map 0:v:0 -map '0:a?' -c:v libx264 -c:a aac out/video.mp4
ffprobe -v error -show_streams -show_format -of json out/video.mp4
```

Check the exit status, stdout, stderr, and generated artifacts. Run the example only if the build supports `libx264` and `aac`. Verify dimensions, codecs, duration, and the presence of audio with ffprobe, then play a short sample.

## Troubleshooting and alternatives

Diagnose the cause before rerunning the same command. If an encoder is missing, look for a codec in the existing build that meets the output requirements. For irregular timestamps, inspect the source stream first. Use Manim for original scenes or ImageMagick for still-image conversion.

## Report results

Classify the outcome as success, partial success, failure, unable to run, or awaiting user approval. Report the tool and version, why it was selected, whether an existing installation was reused, any installation or environment changes, work performed, artifacts, verification evidence, failures or limits, and alternatives used, as relevant. Mark work that was not run as unverified.

For usage and distribution, see the [official documentation](https://ffmpeg.org/ffmpeg.html) and [repository](https://github.com/FFmpeg/FFmpeg).
