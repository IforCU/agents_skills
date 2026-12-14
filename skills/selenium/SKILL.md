---
name: selenium
description: "Run existing Selenium or WebDriver tests, or verify UI interactions across a specified browser matrix. For new browser tests without a WebDriver suite, use playwright. 기존 브라우저 자동화 테스트를 실행하거나 지정된 여러 브라우저에서 같은 화면 동작을 확인할 때 사용한다."
metadata:
  routing: "purpose=test,verify; target=browser-ui; output=results"
---

# Selenium

## When to use

Use for existing WebDriver tests, an explicit browser matrix, or UI checks in the project's language. Choose lighter tools for HTML extraction or API responses alone.

## Environment and approval

Reuse a compatible project-local, virtual-environment, or global installation, and leave unrelated versions and settings alone. If something is missing, report what is needed and why, the version, official source, install scope, and admin needs, then wait for explicit approval. A task or skill request is not approval. Until approved, do not install, download, update, remove, elevate privileges, or change system or global settings. A connection failure does not prove an air-gapped network. Keep proxy, firewall, and certificate checks in place, and report the blocker if no approved alternative exists.

Check the binding version and project's driver configuration. To avoid Selenium Manager's automatic downloads, specify an approved local driver and confirm the browser resolves locally.

## Run and verify

Check the installed version and help before adapting the example. Use the real input, an unused output path, and the minimum scope, and keep internal data local.

```python
from selenium.webdriver import Chrome
from selenium.webdriver.chrome.service import Service

with Chrome(service=Service(executable_path=driver_path)) as browser:
    browser.get(local_fixture_url)
    assert browser.title == expected_title
```

Check the exit status, stderr, and generated artifacts. Pass the installed driver's path and local test page address. Verify visible state after each actual user action. Check results and session cleanup for each target browser.

## Troubleshooting and alternatives

For session creation errors, check driver and browser compatibility. For timing problems, specify the state to wait for. Use Playwright for new UI regressions that need traces or Scrapy when DOM rendering is unnecessary.

## Report results

Report the outcome as success, partial success, failure, unable to run, or awaiting approval, with the tool version, installation or environment changes, artifacts, verification evidence, and limits. Mark anything not run as unverified.

For usage and distribution, see the [official documentation](https://www.selenium.dev/documentation/webdriver/getting_started/first_script/) and [repository](https://github.com/SeleniumHQ/selenium).
