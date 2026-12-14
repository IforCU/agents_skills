---
name: selenium
description: "Run existing Selenium or WebDriver tests, or verify UI interactions across a specified browser matrix. 기존 브라우저 자동화 테스트를 실행하거나 지정된 여러 브라우저에서 같은 화면 동작을 확인할 때 사용한다."
metadata:
  routing: "purpose=test,verify; target=browser-ui; output=results"
---

# Selenium

## When to use

Use for existing WebDriver tests, an explicit browser matrix, or UI checks in the project's language. Choose lighter tools for HTML extraction or API responses alone.

## Environment and dependencies

Identify the OS, shell, runtime, and project configuration. Check project-local dependencies, virtual environments, existing executable paths, and global installs. Reuse a compatible version and leave unrelated versions and settings alone.

Check the binding version and project's driver configuration. To avoid Selenium Manager's automatic downloads, specify an approved local driver and confirm the browser resolves locally.

## Installation approval and restricted networks

- If a tool or dependency is missing, identify what is needed and why, its target version, official source and install method, scope and environment impact, admin requirements, and any existing alternative. Wait for explicit approval. A task or skill request alone does not grant permission to install.
- Before approval, do not install, download, update, remove, elevate privileges, or change system environment variables or global settings. Check network and security policy and look for an approved internal repository or local package. Offline installation also requires approval.
- A connection failure alone does not establish that the environment is air-gapped. Keep proxy, firewall, and certificate validation controls in place. If the current environment has no viable alternative, report the blocker and prerequisites.

## Run and verify

Check the installed version and help before adapting the documented example. Choose the actual input and an unused output path. Use the minimum required access and scope, and keep internal data local.

```python
from selenium.webdriver import Chrome
from selenium.webdriver.chrome.service import Service

with Chrome(service=Service(executable_path=driver_path)) as browser:
    browser.get(local_fixture_url)
    assert browser.title == expected_title
```

Check the exit status, stdout, stderr, and generated artifacts. Pass the installed driver's path and local test page address. Verify visible state after each actual user action. Check results and session cleanup for each target browser.

## Troubleshooting and alternatives

Diagnose the cause before rerunning the same command. For session creation errors, check driver and browser compatibility. For timing problems, specify the state to wait for. Use Playwright for new UI regressions that need traces or Scrapy when DOM rendering is unnecessary.

## Report results

Classify the outcome as success, partial success, failure, unable to run, or awaiting user approval. Report the tool and version, why it was selected, whether an existing installation was reused, any installation or environment changes, work performed, artifacts, verification evidence, failures or limits, and alternatives used, as relevant. Mark work that was not run as unverified.

For usage and distribution, see the [official documentation](https://www.selenium.dev/documentation/webdriver/getting_started/first_script/) and [repository](https://github.com/SeleniumHQ/selenium).
