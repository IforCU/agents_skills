---
name: curl
description: "Inspect local HTTP status codes, headers, and bodies. Use for API connectivity diagnostics and explicitly authorized file transfers. To check responses against an OpenAPI spec, use schemathesis. 로컬 API 연결 상태와 응답을 확인하거나 명시적으로 승인된 파일을 전송할 때 사용한다."
metadata:
  routing: "purpose=inspect,transfer; target=http; output=response"
---

# cURL

## When to use

Use for separate inspection of HTTP status, headers, and body on a local endpoint or to reproduce an explicitly authorized file transfer. Keep browser rendering, multi-target discovery, and attack workflows out of scope.

## Environment and approval

Reuse a compatible project-local, virtual-environment, or global installation, and leave unrelated versions and settings alone. If something is missing, report what is needed and why, the version, official source, install scope, and admin needs, then wait for explicit approval. A task or skill request is not approval. Until approved, do not install, download, update, remove, elevate privileges, or change system or global settings. A connection failure does not prove an air-gapped network. Keep proxy, firewall, and certificate checks in place, and report the blocker if no approved alternative exists.

Check `curl --version` for protocol and TLS support. On Windows PowerShell, look for `curl.exe` if an alias shadows it. Confirm the allowed test address and request method.

## Run and verify

Check the installed version and help before adapting the example. Use the real input, an unused output path, and the minimum scope, and keep internal data local.

```text
curl --fail --silent --show-error --max-time 10 --dump-header out/headers.txt --output out/body.json http://127.0.0.1:8080/health
```

Exit status: 0 means success; with `--fail`, an HTTP status of 400 or above returns 22; other non-zero codes are listed in `curl --manual`. Check the actual HTTP status, content type, and response schema. Keep authorization headers, cookies, and tokens out of logs and shared results.

## Troubleshooting and alternatives

Distinguish connection, TLS, and HTTP errors. For certificate errors, check the trust chain and target address with validation enabled. Use Playwright for browser interaction or TShark for existing packet captures.

## Report results

Report the outcome as success, partial success, failure, unable to run, or awaiting approval, with the tool version, installation or environment changes, artifacts, verification evidence, and limits. Mark anything not run as unverified.

For usage and distribution, see the [official documentation](https://curl.se/docs/manpage.html) and [repository](https://github.com/curl/curl).
