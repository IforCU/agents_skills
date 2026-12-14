---
name: curl
description: "Inspect local HTTP status codes, headers, and bodies. Use for API connectivity diagnostics and explicitly authorized file transfers. 로컬 API 연결 상태와 응답을 확인하거나 명시적으로 승인된 파일을 전송할 때 사용한다."
metadata:
  routing: "purpose=inspect,transfer; target=http; output=response"
---

# cURL

## When to use

Use for separate inspection of HTTP status, headers, and body on a local endpoint or to reproduce an explicitly authorized file transfer. Keep browser rendering, multi-target discovery, and attack workflows out of scope.

## Environment and dependencies

Identify the OS, shell, runtime, and project configuration. Check project-local dependencies, virtual environments, existing executable paths, and global installs. Reuse a compatible version and leave unrelated versions and settings alone.

Check `curl --version` for protocol and TLS support. On Windows PowerShell, look for `curl.exe` if an alias shadows it. Confirm the allowed test address and request method.

## Installation approval and restricted networks

- If a tool or dependency is missing, identify what is needed and why, its target version, official source and install method, scope and environment impact, admin requirements, and any existing alternative. Wait for explicit approval. A task or skill request alone does not grant permission to install.
- Before approval, do not install, download, update, remove, elevate privileges, or change system environment variables or global settings. Check network and security policy and look for an approved internal repository or local package. Offline installation also requires approval.
- A connection failure alone does not establish that the environment is air-gapped. Keep proxy, firewall, and certificate validation controls in place. If the current environment has no viable alternative, report the blocker and prerequisites.

## Run and verify

Check the installed version and help before adapting the documented example. Choose the actual input and an unused output path. Use the minimum required access and scope, and keep internal data local.

```text
curl --fail --silent --show-error --max-time 10 --dump-header out/headers.txt --output out/body.json http://127.0.0.1:8080/health
```

Check the exit status, stdout, stderr, and generated artifacts. Check the actual HTTP status, content type, and response schema. Keep authorization headers, cookies, and tokens out of logs and shared results.

## Troubleshooting and alternatives

Diagnose the cause before rerunning the same command. Distinguish connection, TLS, and HTTP errors. For certificate errors, check the trust chain and target address with validation enabled. Use Playwright for browser interaction or TShark for existing packet captures.

## Report results

Classify the outcome as success, partial success, failure, unable to run, or awaiting user approval. Report the tool and version, why it was selected, whether an existing installation was reused, any installation or environment changes, work performed, artifacts, verification evidence, failures or limits, and alternatives used, as relevant. Mark work that was not run as unverified.

For usage and distribution, see the [official documentation](https://curl.se/docs/manpage.html) and [repository](https://github.com/curl/curl).
