---
name: scrapy
description: "Collect titles, lists, or records from multiple authorized static web pages and save structured output such as JSON Lines. 접근이 허용된 여러 정적 웹 페이지에서 목록이나 항목을 수집해 구조화된 파일로 저장할 때 사용한다."
metadata:
  routing: "purpose=collect; target=static-web; output=data"
---

# Scrapy

## When to use

Use for repeated extraction from static HTML into structured output. Choose browser-based tools for content that appears only after JavaScript or for interaction tests.

## Environment and dependencies

Identify the OS, shell, runtime, and project configuration. Check project-local dependencies, virtual environments, existing executable paths, and global installs. Reuse a compatible version and leave unrelated versions and settings alone.

Check `scrapy version` and `scrapy list` in the virtual environment. Review the existing spider's allowed domains, request count, rate limits, and starting URLs before pointing it at a local fixture.

## Installation approval and restricted networks

- If a tool or dependency is missing, identify what is needed and why, its target version, official source and install method, scope and environment impact, admin requirements, and any existing alternative. Wait for explicit approval. A task or skill request alone does not grant permission to install.
- Before approval, do not install, download, update, remove, elevate privileges, or change system environment variables or global settings. Check network and security policy and look for an approved internal repository or local package. Offline installation also requires approval.
- A connection failure alone does not establish that the environment is air-gapped. Keep proxy, firewall, and certificate validation controls in place. If the current environment has no viable alternative, report the blocker and prerequisites.

## Run and verify

Check the installed version and help before adapting the documented example. Choose the actual input and an unused output path. Use the minimum required access and scope, and keep internal data local.

```text
scrapy crawl fixture_spider -O out/items.jsonl
```

Check the exit status, stdout, stderr, and generated artifacts. Confirm `fixture_spider` exists in the current project. Use a new output path. Parse the JSON Lines and check expected record counts, required fields, and duplicates.

## Troubleshooting and alternatives

Diagnose the cause before rerunning the same command. For missing records, inspect the HTML fixture, selectors, HTTP responses, and close reason. For access restrictions, confirm scope and permission. Use Playwright for browser rendering of one page or cURL for a single response's headers.

## Report results

Classify the outcome as success, partial success, failure, unable to run, or awaiting user approval. Report the tool and version, why it was selected, whether an existing installation was reused, any installation or environment changes, work performed, artifacts, verification evidence, failures or limits, and alternatives used, as relevant. Mark work that was not run as unverified.

For usage and distribution, see the [official documentation](https://docs.scrapy.org/en/latest/topics/commands.html) and [repository](https://github.com/scrapy/scrapy).
