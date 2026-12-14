---
name: jmeter
description: "Run existing JMX load tests in an approved environment and check per-request success and response time in the JTL. For new scripted load scenarios, use k6. 승인된 환경에서 기존 부하 시험을 실행하고 요청별 성공 여부와 응답 시간을 결과 파일에서 확인할 때 사용한다."
metadata:
  routing: "purpose=test; target=load; output=results"
---

# JMeter

## When to use

Use for local smoke runs of existing JMX scenarios and performance checks. Keep production or third-party targets that the user has not named with limits for this task, and UI automation, out of scope.

Approval means the user named, for this task or in project configuration, the target environment and the load limits: virtual users or threads, duration, and request rate. Without approval, run only a smoke test against a local fixture with at most 5 virtual users or threads for at most 60 seconds. Never load production or third-party systems unless the user explicitly names that system and its limits for this task. Stop and ask if the target owner or the limits are unclear.

## Environment and approval

Reuse a compatible project-local, virtual-environment, or global installation, and leave unrelated versions and settings alone. If something is missing, report what is needed and why, the version, official source, install scope, and admin needs, then wait for explicit approval. A task or skill request is not approval. Until approved, do not install, download, update, remove, elevate privileges, or change system or global settings. A connection failure does not prove an air-gapped network. Keep proxy, firewall, and certificate checks in place, and report the blocker if no approved alternative exists.

Check `jmeter --version` and Java. Review targets, threads, ramp-up, loops, and plugins in the JMX. Confirm the plan's threads, ramp-up, loops, and duration stay within the approved limits, or within the smoke-test limits without approval.

## Run and verify

Check the installed version and help before adapting the example. Use the real input, an unused output path, and the minimum scope, and keep internal data local.

```text
jmeter -n -t tests/local-smoke.jmx -l out/results.jtl
```

Check the exit status, stderr, and generated artifacts. Check sample counts, success flags, response times, and errors in the JTL. Evaluate sample results separately from the process exit status.

## Troubleshooting and alternatives

For missing classes, check Java and plugin versions. For connection failures, inspect the local service and target in the plan properties. Use k6 for JavaScript performance scenarios or Schemathesis for API schema conformance.

## Report results

Report the outcome as success, partial success, failure, unable to run, or awaiting approval, with the tool version, installation or environment changes, artifacts, verification evidence, and limits. Mark anything not run as unverified.

For usage and distribution, see the [official documentation](https://jmeter.apache.org/usermanual/get-started.html) and [repository](https://github.com/apache/jmeter).
