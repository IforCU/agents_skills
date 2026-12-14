---
name: tshark
description: "Diagnose network behavior by extracting packet fields, protocols, and frame timing from existing authorized PCAP or PCAPNG captures. 이미 확보한 패킷 캡처 파일에서 통신 프로토콜과 프레임 시간, 패킷 필드를 확인할 때 사용한다."
metadata:
  routing: "purpose=inspect; target=packet-capture; output=packet-fields"
---

# TShark

## When to use

Use to extract protocols, timing, and fields from an existing capture. Keep live capture, credential extraction, and external network reconnaissance out of scope.

## Environment and approval

Reuse a compatible project-local, virtual-environment, or global installation, and leave unrelated versions and settings alone. If something is missing, report what is needed and why, the version, official source, install scope, and admin needs, then wait for explicit approval. A task or skill request is not approval. Until approved, do not install, download, update, remove, elevate privileges, or change system or global settings. A connection failure does not prove an air-gapped network. Keep proxy, firewall, and certificate checks in place, and report the blocker if no approved alternative exists.

Check `tshark --version`. Read only authorized local captures and turn off DNS name resolution. Use `tshark -G fields` to confirm required fields.

## Run and verify

Check the installed version and help before adapting the example. Use the real input, an unused output path, and the minimum scope, and keep internal data local.

```text
tshark -n -r sample.pcapng -Y tcp -T fields -e frame.number -e frame.time_relative -e tcp.len
```

Check the exit status, stderr, and generated artifacts. Check frame count, filter criteria, time units, and capture scope. If output is empty, confirm that the capture contains the intended protocol.

## Troubleshooting and alternatives

If a file cannot be read, check its format and integrity. Record encrypted content that cannot be inspected as a limitation. Use cURL to reproduce a local HTTP request or Hyperfine for CLI timing comparisons.

## Report results

Report the outcome as success, partial success, failure, unable to run, or awaiting approval, with the tool version, installation or environment changes, artifacts, verification evidence, and limits. Mark anything not run as unverified.

For usage and distribution, see the [official documentation](https://www.wireshark.org/docs/man-pages/tshark.html) and [repository](https://gitlab.com/wireshark/wireshark).
