---
name: hyperfine
description: "Repeatedly time local CLI commands or scripts on the same input and compare their timing variability. 같은 입력에서 로컬 명령이나 스크립트를 반복 실행해 소요 시간과 편차를 비교할 때 사용한다."
metadata:
  routing: "purpose=benchmark; target=command; output=timings"
---

# Hyperfine

## When to use

Use for repeated comparisons of two local commands on the same data and environment. Use a request timing or load-test tool for single-request latency or remote service load.

## Environment and dependencies

Identify the OS, shell, runtime, and project configuration. Check project-local dependencies, virtual environments, existing executable paths, and global installs. Reuse a compatible version and leave unrelated versions and settings alone.

Check `hyperfine --version`. Verify that both commands produce equivalent results. Benchmark only operations that are safe to repeat.

## Installation approval and restricted networks

- If a tool or dependency is missing, identify what is needed and why, its target version, official source and install method, scope and environment impact, admin requirements, and any existing alternative. Wait for explicit approval. A task or skill request alone does not grant permission to install.
- Before approval, do not install, download, update, remove, elevate privileges, or change system environment variables or global settings. Check network and security policy and look for an approved internal repository or local package. Offline installation also requires approval.
- A connection failure alone does not establish that the environment is air-gapped. Keep proxy, firewall, and certificate validation controls in place. If the current environment has no viable alternative, report the blocker and prerequisites.

## Run and verify

Check the installed version and help before adapting the documented example. Choose the actual input and an unused output path. Use the minimum required access and scope, and keep internal data local.

```text
hyperfine --warmup 2 --runs 10 --export-json out/bench.json 'python baseline.py fixture.json' 'python candidate.py fixture.json'
```

Check the exit status, stdout, stderr, and generated artifacts. Compare mean, variance, run count, and outliers with the same input and runtime. Record the commands and any cache or background activity differences.

## Troubleshooting and alternatives

Diagnose the cause before rerunning the same command. For high variance, check cache and CPU conditions and reduce unrelated parallel work. Investigate command failures. Use k6 or JMeter for service load and TShark for protocol analysis.

## Report results

Classify the outcome as success, partial success, failure, unable to run, or awaiting user approval. Report the tool and version, why it was selected, whether an existing installation was reused, any installation or environment changes, work performed, artifacts, verification evidence, failures or limits, and alternatives used, as relevant. Mark work that was not run as unverified.

For usage and distribution, see the [official documentation](https://github.com/sharkdp/hyperfine#usage) and [repository](https://github.com/sharkdp/hyperfine).
