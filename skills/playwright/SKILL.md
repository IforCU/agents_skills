---
name: playwright
description: "Verify local browser UI login flows, clicks, form input, and navigation, or capture traces for UI regression failures. To run existing Selenium or WebDriver suites, use selenium. 웹 화면의 로그인과 입력, 이동 흐름을 확인하거나 실패 과정을 추적할 때 사용한다."
metadata:
  routing: "purpose=verify,test; target=browser-ui; output=results,trace"
---

# Playwright

## When to use

Use to verify clicks, input, and navigation in a local web UI or to get a trace for a test failure. Choose static extraction or an HTTP client when browser interaction is unnecessary.

## Environment and approval

Reuse a compatible project-local, virtual-environment, or global installation, and leave unrelated versions and settings alone. If something is missing, report what is needed and why, the version, official source, install scope, and admin needs, then wait for explicit approval. A task or skill request is not approval. Until approved, do not install, download, update, remove, elevate privileges, or change system or global settings. A connection failure does not prove an air-gapped network. Keep proxy, firewall, and certificate checks in place, and report the blocker if no approved alternative exists.

Find the project's test script and installed Playwright executable. Check browser and runtime compatibility and prevent automated `npx` package installation or browser downloads.

## Run and verify

Check the installed version and help before adapting the example. Use the real input, an unused output path, and the minimum scope, and keep internal data local.

```text
playwright test tests/smoke.spec.ts --project=chromium --trace=retain-on-failure
```

Check the exit status, stderr, and generated artifacts. Run the example only if the configured `chromium` project and test file exist. Check pass, fail, and skip counts and trace paths. Keep traces local because they can contain request bodies and authentication state.

## Troubleshooting and alternatives

For startup errors, check the browser binary and OS libraries against the Playwright version. For selector errors, compare role-based locators and actual accessible names. Prefer Selenium for existing WebDriver tests or Scrapy for static HTML collection.

## Report results

Report the outcome as success, partial success, failure, unable to run, or awaiting approval, with the tool version, installation or environment changes, artifacts, verification evidence, and limits. Mark anything not run as unverified.

For usage and distribution, see the [official documentation](https://playwright.dev/docs/test-cli) and [repository](https://github.com/microsoft/playwright). Check version-specific browser paths and binary requirements in the [browser documentation](https://playwright.dev/docs/browsers).
