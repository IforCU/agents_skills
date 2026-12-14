---
name: scrapy
description: "Collect titles, lists, or records from multiple authorized static web pages and save structured output such as JSON Lines. 접근이 허용된 여러 정적 웹 페이지에서 목록이나 항목을 수집해 구조화된 파일로 저장할 때 사용한다."
metadata:
  routing: "purpose=collect; target=static-web; output=data"
---

# Scrapy

## When to use

Use for repeated extraction from static HTML into structured output. Choose browser-based tools for content that appears only after JavaScript or for interaction tests.

## Environment and approval

Reuse a compatible project-local, virtual-environment, or global installation, and leave unrelated versions and settings alone. If something is missing, report what is needed and why, the version, official source, install scope, and admin needs, then wait for explicit approval. A task or skill request is not approval. Until approved, do not install, download, update, remove, elevate privileges, or change system or global settings. A connection failure does not prove an air-gapped network. Keep proxy, firewall, and certificate checks in place, and report the blocker if no approved alternative exists.

Check `scrapy version` and `scrapy list` in the virtual environment. Review the existing spider's allowed domains, request count, rate limits, and starting URLs before pointing it at a local fixture.

## Run and verify

Check the installed version and help before adapting the example. Use the real input, an unused output path, and the minimum scope, and keep internal data local.

```text
scrapy crawl fixture_spider -O out/items.jsonl
```

Check the exit status, stderr, and generated artifacts. Confirm `fixture_spider` exists in the current project. Use a new output path. Parse the JSON Lines and check expected record counts, required fields, and duplicates.

## Troubleshooting and alternatives

For missing records, inspect the HTML fixture, selectors, HTTP responses, and close reason. For access restrictions, confirm scope and permission. Use Playwright for browser rendering of one page or cURL for a single response's headers.

## Report results

Report the outcome as success, partial success, failure, unable to run, or awaiting approval, with the tool version, installation or environment changes, artifacts, verification evidence, and limits. Mark anything not run as unverified.

For usage and distribution, see the [official documentation](https://docs.scrapy.org/en/latest/topics/commands.html) and [repository](https://github.com/scrapy/scrapy).
