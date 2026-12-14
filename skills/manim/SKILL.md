---
name: manim
description: "Create animated technical explainers or MP4s for algorithm steps, data flow, and changes in mathematical expressions using Manim Community Edition. 알고리즘 단계, 데이터 흐름이나 수식의 변화를 움직이는 기술 설명 영상으로 만들 때 사용한다."
metadata:
  routing: "purpose=create; target=animation; output=video"
---

# Manim Community Edition

## When to use

Use scenes to explain technical concepts that change over time, such as cache flows, algorithm state, or derivations. Choose a lighter tool for a static diagram, slide deck, or simple edit of existing video.

## Environment and dependencies

Identify the OS, shell, runtime, and project configuration. Check project-local dependencies, virtual environments, existing executable paths, and global installs. Reuse a compatible version and leave unrelated versions and settings alone.

Check `python -m manim --version` and `python -m manim render --help` in the selected environment. Verify the project's Cairo or OpenGL renderer and local support. Check local Pango fonts for Korean `Text`, and local LaTeX and its packages for `MathTex`. Manim CE 0.19 and later use PyAV. Check the FFmpeg CLI when needed for separate validation or post-processing.

## Installation approval and restricted networks

- If a tool or dependency is missing, identify what is needed and why, its target version, official source and install method, scope and environment impact, admin requirements, and any existing alternative. Wait for explicit approval. A task or skill request alone does not grant permission to install.
- Before approval, do not install, download, update, remove, elevate privileges, or change system environment variables or global settings. Check network and security policy and look for an approved internal repository or local package. Offline installation also requires approval.
- A connection failure alone does not establish that the environment is air-gapped. Keep proxy, firewall, and certificate validation controls in place. If the current environment has no viable alternative, report the blocker and prerequisites.

## Run and verify

Check the installed version and help before adapting the documented example. Choose the actual input and an unused output path. Use the minimum required access and scope, and keep internal data local.

```text
python -m manim -ql --media_dir out/manim scene.py RequestFlow
```

Check the exit status, stdout, stderr, and generated artifacts. Define the concept, inputs and outputs, and timing for each scene. Render a low-resolution preview first. Check MP4 playback, the first, middle, and last states, arrow directions, clipping, Korean text, and duration before the final render.

## Troubleshooting and alternatives

Diagnose the cause before rerunning the same command. For text errors, check fonts and Pango. For formula errors, check local LaTeX logs. For render failures, start with the scene and backend. First verify an example that runs without external audio or images. Consider Mermaid or Graphviz for static diagrams, Marp for slides, or FFmpeg for voiceover mixing and encoding.

## Report results

Classify the outcome as success, partial success, failure, unable to run, or awaiting user approval. Report the tool and version, why it was selected, whether an existing installation was reused, any installation or environment changes, work performed, artifacts, verification evidence, failures or limits, and alternatives used, as relevant. Mark work that was not run as unverified.

For usage and distribution, see the [official documentation](https://docs.manim.community/en/stable/tutorials/quickstart.html) and [repository](https://github.com/ManimCommunity/manim). For scene planning or a local example, read the [technical explainer example](references/request-flow.md).
