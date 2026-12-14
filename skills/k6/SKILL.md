---
name: k6
description: "Run JavaScript load scenarios in approved test environments and check response time, latency percentiles, error rates, and thresholds. To rerun existing JMX plans, use jmeter. 승인된 시험 환경에서 부하 시나리오를 실행하고 응답 시간, 지연 백분위수, 오류율과 기준 충족 여부를 확인할 때 사용한다."
metadata:
  routing: "purpose=test; target=load; output=results"
---

# k6

## When to use

Use fixed scenarios to verify response-time and error-rate thresholds in approved test environments. Keep load against production or third-party services without that approval, and browser UI checks, out of scope.

Approval means the user named, for this task or in project configuration, the target environment and the load limits: virtual users or threads, duration, and request rate. Without approval, run only a smoke test against a local fixture with at most 5 virtual users or threads for at most 60 seconds. Never load production or third-party systems unless the user explicitly names that system and its limits for this task. Stop and ask if the target owner or the limits are unclear.

## Environment and approval

Reuse a compatible project-local, virtual-environment, or global installation, and leave unrelated versions and settings alone. If something is missing, report what is needed and why, the version, official source, install scope, and admin needs, then wait for explicit approval. A task or skill request is not approval. Until approved, do not install, download, update, remove, elevate privileges, or change system or global settings. A connection failure does not prove an air-gapped network. Keep proxy, firewall, and certificate checks in place, and report the blocker if no approved alternative exists.

Check `k6 version`. Review target URLs, scenarios, VUs, duration, thresholds, and external imports in the existing script. Run only within the approval criteria above; without approval, use a local fixture smoke test.

## Run and verify

Check the installed version and help before adapting the example. Use the real input, an unused output path, and the minimum scope, and keep internal data local.

```text
k6 run tests/local-smoke.js
```

Exit status: a failed threshold makes k6 exit with a non-zero code. Review load limits and thresholds before running. Report actual iterations and requests, failure rates, latency percentiles, and threshold results.

## Troubleshooting and alternatives

For a failed threshold, distinguish runner errors from degraded service metrics. Investigate the cause before increasing load. Use JMeter for existing JMX or JVM-based protocol scenarios and Schemathesis for API contract checks.

## Report results

Report the outcome as success, partial success, failure, unable to run, or awaiting approval, with the tool version, installation or environment changes, artifacts, verification evidence, and limits. Mark anything not run as unverified.

For usage and distribution, see the [official documentation](https://grafana.com/docs/k6/latest/using-k6/thresholds/) and [repository](https://github.com/grafana/k6).
