---
name: k6
description: "Run JavaScript load scenarios in approved test environments and check response time, latency percentiles, error rates, and thresholds. 승인된 시험 환경에서 부하 시나리오를 실행하고 응답 시간, 지연 백분위수, 오류율과 기준 충족 여부를 확인할 때 사용한다."
metadata:
  routing: "purpose=test; target=load; output=results"
---

# k6

## When to use

Use fixed scenarios to verify response-time and error-rate thresholds in approved test environments. Keep unauthorized load against production or third-party services and browser UI checks out of scope.

## Environment and dependencies

Identify the OS, shell, runtime, and project configuration. Check project-local dependencies, virtual environments, existing executable paths, and global installs. Reuse a compatible version and leave unrelated versions and settings alone.

Check `k6 version`. Review target URLs, scenarios, VUs, duration, thresholds, and external imports in the existing script. Run against a local fixture.

## Installation approval and restricted networks

- If a tool or dependency is missing, identify what is needed and why, its target version, official source and install method, scope and environment impact, admin requirements, and any existing alternative. Wait for explicit approval. A task or skill request alone does not grant permission to install.
- Before approval, do not install, download, update, remove, elevate privileges, or change system environment variables or global settings. Check network and security policy and look for an approved internal repository or local package. Offline installation also requires approval.
- A connection failure alone does not establish that the environment is air-gapped. Keep proxy, firewall, and certificate validation controls in place. If the current environment has no viable alternative, report the blocker and prerequisites.

## Run and verify

Check the installed version and help before adapting the documented example. Choose the actual input and an unused output path. Use the minimum required access and scope, and keep internal data local.

```text
k6 run tests/local-smoke.js
```

Check the exit status, stdout, stderr, and generated artifacts. Review load limits and thresholds before running. Report actual iterations and requests, failure rates, latency percentiles, and threshold results.

## Troubleshooting and alternatives

Diagnose the cause before rerunning the same command. For a failed threshold, distinguish runner errors from degraded service metrics. Investigate the cause before increasing load. Use JMeter for existing JMX or JVM-based protocol scenarios and Schemathesis for API contract checks.

## Report results

Classify the outcome as success, partial success, failure, unable to run, or awaiting user approval. Report the tool and version, why it was selected, whether an existing installation was reused, any installation or environment changes, work performed, artifacts, verification evidence, failures or limits, and alternatives used, as relevant. Mark work that was not run as unverified.

For usage and distribution, see the [official documentation](https://grafana.com/docs/k6/latest/using-k6/thresholds/) and [repository](https://github.com/grafana/k6).
