---
name: hyperfine
description: "Repeatedly time local CLI commands or scripts on the same input and compare their timing variability. Not for server load tests; use k6 or jmeter. 같은 입력에서 로컬 명령이나 스크립트를 반복 실행해 소요 시간과 편차를 비교할 때 사용한다."
metadata:
  routing: "purpose=benchmark; target=command; output=timings"
---

# Hyperfine

## When to use

Use for repeated comparisons of two local commands on the same data and environment. Use a request timing or load-test tool for single-request latency or remote service load.

## Environment and approval

Reuse a compatible project-local, virtual-environment, or global installation, and leave unrelated versions and settings alone. If something is missing, report what is needed and why, the version, official source, install scope, and admin needs, then wait for explicit approval. A task or skill request is not approval. Until approved, do not install, download, update, remove, elevate privileges, or change system or global settings. A connection failure does not prove an air-gapped network. Keep proxy, firewall, and certificate checks in place, and report the blocker if no approved alternative exists.

Check `hyperfine --version`. Verify that both commands produce equivalent results. Benchmark only operations that are safe to repeat.

## Run and verify

Check the installed version and help before adapting the example. Use the real input, an unused output path, and the minimum scope, and keep internal data local.

```text
hyperfine --warmup 2 --runs 10 --export-json out/bench.json 'python baseline.py fixture.json' 'python candidate.py fixture.json'
```

Check the exit status, stderr, and generated artifacts. Compare mean, variance, run count, and outliers with the same input and runtime. Record the commands and any cache or background activity differences.

## Troubleshooting and alternatives

For high variance, check cache and CPU conditions and reduce unrelated parallel work. Investigate command failures. Use k6 or JMeter for service load and TShark for protocol analysis.

## Report results

Report the outcome as success, partial success, failure, unable to run, or awaiting approval, with the tool version, installation or environment changes, artifacts, verification evidence, and limits. Mark anything not run as unverified.

For usage and distribution, see the [official documentation](https://github.com/sharkdp/hyperfine#usage) and [repository](https://github.com/sharkdp/hyperfine).
