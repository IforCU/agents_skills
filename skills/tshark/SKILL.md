---
name: tshark
description: "Diagnose network behavior by extracting packet fields, protocols, and frame timing from existing authorized PCAP or PCAPNG captures. 이미 확보한 패킷 캡처 파일에서 통신 프로토콜과 프레임 시간, 패킷 필드를 확인할 때 사용한다."
metadata:
  routing: "purpose=inspect; target=packet-capture; output=packet-fields"
---

# TShark

## When to use

Use to extract protocols, timing, and fields from an existing capture. Keep live capture, credential extraction, and external network reconnaissance out of scope.

## Environment and dependencies

Identify the OS, shell, runtime, and project configuration. Check project-local dependencies, virtual environments, existing executable paths, and global installs. Reuse a compatible version and leave unrelated versions and settings alone.

Check `tshark --version`. Read only authorized local captures and turn off DNS name resolution. Use `tshark -G fields` to confirm required fields.

## Installation approval and restricted networks

- If a tool or dependency is missing, identify what is needed and why, its target version, official source and install method, scope and environment impact, admin requirements, and any existing alternative. Wait for explicit approval. A task or skill request alone does not grant permission to install.
- Before approval, do not install, download, update, remove, elevate privileges, or change system environment variables or global settings. Check network and security policy and look for an approved internal repository or local package. Offline installation also requires approval.
- A connection failure alone does not establish that the environment is air-gapped. Keep proxy, firewall, and certificate validation controls in place. If the current environment has no viable alternative, report the blocker and prerequisites.

## Run and verify

Check the installed version and help before adapting the documented example. Choose the actual input and an unused output path. Use the minimum required access and scope, and keep internal data local.

```text
tshark -n -r sample.pcapng -Y tcp -T fields -e frame.number -e frame.time_relative -e tcp.len
```

Check the exit status, stdout, stderr, and generated artifacts. Check frame count, filter criteria, time units, and capture scope. If output is empty, confirm that the capture contains the intended protocol.

## Troubleshooting and alternatives

Diagnose the cause before rerunning the same command. If a file cannot be read, check its format and integrity. Record encrypted content that cannot be inspected as a limitation. Use cURL to reproduce a local HTTP request or Hyperfine for CLI timing comparisons.

## Report results

Classify the outcome as success, partial success, failure, unable to run, or awaiting user approval. Report the tool and version, why it was selected, whether an existing installation was reused, any installation or environment changes, work performed, artifacts, verification evidence, failures or limits, and alternatives used, as relevant. Mark work that was not run as unverified.

For usage and distribution, see the [official documentation](https://www.wireshark.org/docs/man-pages/tshark.html) and [repository](https://gitlab.com/wireshark/wireshark).
