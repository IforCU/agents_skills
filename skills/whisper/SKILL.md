---
name: whisper
description: "Transcribe speech from local audio or video or create a timestamped draft SRT using Whisper. 녹음이나 영상의 음성을 글로 옮기거나 시간 정보가 있는 자막 초안을 만들 때 사용한다."
metadata:
  routing: "purpose=transcribe; target=audio,video; output=text,subtitles"
---

# Whisper

## When to use

Use for draft transcripts and subtitles from local audio. Arrange separate review for speaker separation, precision with technical terminology, or evidence-grade transcripts.

## Environment and dependencies

Identify the OS, shell, runtime, and project configuration. Check project-local dependencies, virtual environments, existing executable paths, and global installs. Reuse a compatible version and leave unrelated versions and settings alone.

Confirm `openai-whisper` in the selected virtual environment, CLI help, FFmpeg, the checkpoint file, memory, and device. Specify a local checkpoint path because a model name can trigger a download if it is absent from cache.

## Installation approval and restricted networks

- If a tool or dependency is missing, identify what is needed and why, its target version, official source and install method, scope and environment impact, admin requirements, and any existing alternative. Wait for explicit approval. A task or skill request alone does not grant permission to install.
- Before approval, do not install, download, update, remove, elevate privileges, or change system environment variables or global settings. Check network and security policy and look for an approved internal repository or local package. Offline installation also requires approval.
- A connection failure alone does not establish that the environment is air-gapped. Keep proxy, firewall, and certificate validation controls in place. If the current environment has no viable alternative, report the blocker and prerequisites.

## Run and verify

Check the installed version and help before adapting the documented example. Choose the actual input and an unused output path. Use the minimum required access and scope, and keep internal data local.

```text
whisper audio.wav --model models/small.pt --language ko --task transcribe --device cpu --output_format srt --output_dir out
```

Check the exit status, stdout, stderr, and generated artifacts. Use the example for Korean input with an existing local checkpoint. Compare timestamp order, video duration, proper names, numbers, and silent intervals with the audio.

## Troubleshooting and alternatives

Diagnose the cause before rerunning the same command. For FP16 limitations on CPU, check the installed CLI's CPU options. If memory is insufficient, consider an approved smaller model or split input. Review existing subtitles before transcribing again. Use FFmpeg if only audio extraction is needed.

## Report results

Classify the outcome as success, partial success, failure, unable to run, or awaiting user approval. Report the tool and version, why it was selected, whether an existing installation was reused, any installation or environment changes, work performed, artifacts, verification evidence, failures or limits, and alternatives used, as relevant. Mark work that was not run as unverified.

For usage and distribution, see the [official documentation](https://github.com/openai/whisper#command-line-usage) and [repository](https://github.com/openai/whisper).
