---
name: manim
description: "Create animated technical explainers or MP4s for algorithm steps, data flow, and changes in mathematical expressions using Manim Community Edition. 알고리즘 단계, 데이터 흐름이나 수식의 변화를 움직이는 기술 설명 영상으로 만들 때 사용한다."
metadata:
  routing: "purpose=create; target=animation; output=video"
---

# Manim Community Edition

## When to use

Use scenes to explain technical concepts that change over time, such as cache flows, algorithm state, or derivations. Choose a lighter tool for a static diagram, slide deck, or simple edit of existing video.

## Environment and approval

Reuse a compatible project-local, virtual-environment, or global installation, and leave unrelated versions and settings alone. If something is missing, report what is needed and why, the version, official source, install scope, and admin needs, then wait for explicit approval. A task or skill request is not approval. Until approved, do not install, download, update, remove, elevate privileges, or change system or global settings. A connection failure does not prove an air-gapped network. Keep proxy, firewall, and certificate checks in place, and report the blocker if no approved alternative exists.

Check `python -m manim --version` and `python -m manim render --help` in the selected environment. Verify the project's Cairo or OpenGL renderer and local support. Check local Pango fonts for Korean `Text`, and local LaTeX and its packages for `MathTex`. Manim CE 0.19 and later use PyAV. Check the FFmpeg CLI when needed for separate validation or post-processing.

## Run and verify

Check the installed version and help before adapting the example. Use the real input, an unused output path, and the minimum scope, and keep internal data local.

```text
python -m manim -ql --media_dir out/manim scene.py RequestFlow
```

Check the exit status, stderr, and generated artifacts. Define the concept, inputs and outputs, and timing for each scene. Render a low-resolution preview first. Check MP4 playback, the first, middle, and last states, arrow directions, clipping, Korean text, and duration before the final render.

## Troubleshooting and alternatives

For text errors, check fonts and Pango. For formula errors, check local LaTeX logs. For render failures, start with the scene and backend. First verify an example that runs without external audio or images. Consider Mermaid or Graphviz for static diagrams, Marp for slides, or FFmpeg for voiceover mixing and encoding.

## Report results

Report the outcome as success, partial success, failure, unable to run, or awaiting approval, with the tool version, installation or environment changes, artifacts, verification evidence, and limits. Mark anything not run as unverified.

For usage and distribution, see the [official documentation](https://docs.manim.community/en/stable/tutorials/quickstart.html) and [repository](https://github.com/ManimCommunity/manim). For scene planning or a local example, read the [technical explainer example](references/request-flow.md).
