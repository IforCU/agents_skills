---
name: whisper
description: "Transcribe speech from local audio or video or create a timestamped draft SRT using Whisper. 녹음이나 영상의 음성을 글로 옮기거나 시간 정보가 있는 자막 초안을 만들 때 사용한다."
metadata:
  routing: "purpose=transcribe; target=audio,video; output=text,subtitles"
---

# Whisper

## When to use

Use for draft transcripts and subtitles from local audio. Arrange separate review for speaker separation, precision with technical terminology, or evidence-grade transcripts.

## Environment and approval

Reuse a compatible project-local, virtual-environment, or global installation, and leave unrelated versions and settings alone. If something is missing, report what is needed and why, the version, official source, install scope, and admin needs, then wait for explicit approval. A task or skill request is not approval. Until approved, do not install, download, update, remove, elevate privileges, or change system or global settings. A connection failure does not prove an air-gapped network. Keep proxy, firewall, and certificate checks in place, and report the blocker if no approved alternative exists.

Confirm `openai-whisper` in the selected virtual environment, CLI help, FFmpeg, the checkpoint file, memory, and device. Specify a local checkpoint path because a model name can trigger a download if it is absent from cache.

## Run and verify

Check the installed version and help before adapting the example. Use the real input, an unused output path, and the minimum scope, and keep internal data local.

```text
whisper audio.wav --model models/small.pt --language ko --task transcribe --device cpu --output_format srt --output_dir out
```

Check the exit status, stderr, and generated artifacts. Use the example for Korean input with an existing local checkpoint. Compare timestamp order, video duration, proper names, numbers, and silent intervals with the audio.

## Troubleshooting and alternatives

For FP16 limitations on CPU, check the installed CLI's CPU options. If memory is insufficient, consider an approved smaller model or split input. Review existing subtitles before transcribing again. Use FFmpeg if only audio extraction is needed.

## Report results

Report the outcome as success, partial success, failure, unable to run, or awaiting approval, with the tool version, installation or environment changes, artifacts, verification evidence, and limits. Mark anything not run as unverified.

For usage and distribution, see the [official documentation](https://github.com/openai/whisper#command-line-usage) and [repository](https://github.com/openai/whisper).
