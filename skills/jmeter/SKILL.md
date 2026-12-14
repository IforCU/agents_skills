---
name: jmeter
description: "Run existing JMX load tests in an approved environment and check per-request success and response time in the JTL. 승인된 환경에서 기존 부하 시험을 실행하고 요청별 성공 여부와 응답 시간을 결과 파일에서 확인할 때 사용한다."
metadata:
  routing: "purpose=test; target=load; output=results"
---

# JMeter

## When to use

Use for local smoke runs of existing JMX scenarios and performance checks. Keep production targets without defined load limits and UI automation out of scope.

## Environment and dependencies

Identify the OS, shell, runtime, and project configuration. Check project-local dependencies, virtual environments, existing executable paths, and global installs. Reuse a compatible version and leave unrelated versions and settings alone.

Check `jmeter --version` and Java. Review targets, threads, ramp-up, loops, and plugins in the JMX. Choose a plan with low limits.

## Installation approval and restricted networks

- If a tool or dependency is missing, identify what is needed and why, its target version, official source and install method, scope and environment impact, admin requirements, and any existing alternative. Wait for explicit approval. A task or skill request alone does not grant permission to install.
- Before approval, do not install, download, update, remove, elevate privileges, or change system environment variables or global settings. Check network and security policy and look for an approved internal repository or local package. Offline installation also requires approval.
- A connection failure alone does not establish that the environment is air-gapped. Keep proxy, firewall, and certificate validation controls in place. If the current environment has no viable alternative, report the blocker and prerequisites.

## Run and verify

Check the installed version and help before adapting the documented example. Choose the actual input and an unused output path. Use the minimum required access and scope, and keep internal data local.

```text
jmeter -n -t tests/local-smoke.jmx -l out/results.jtl
```

Check the exit status, stdout, stderr, and generated artifacts. Check sample counts, success flags, response times, and errors in the JTL. Evaluate sample results separately from the process exit status.

## Troubleshooting and alternatives

Diagnose the cause before rerunning the same command. For missing classes, check Java and plugin versions. For connection failures, inspect the local service and target in the plan properties. Use k6 for JavaScript performance scenarios or Schemathesis for API schema conformance.

## Report results

Classify the outcome as success, partial success, failure, unable to run, or awaiting user approval. Report the tool and version, why it was selected, whether an existing installation was reused, any installation or environment changes, work performed, artifacts, verification evidence, failures or limits, and alternatives used, as relevant. Mark work that was not run as unverified.

For usage and distribution, see the [official documentation](https://jmeter.apache.org/usermanual/get-started.html) and [repository](https://github.com/apache/jmeter).
