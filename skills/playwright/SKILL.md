---
name: playwright
description: "Verify local browser UI login flows, clicks, form input, and navigation, or capture traces for UI regression failures. 웹 화면의 로그인과 입력, 이동 흐름을 확인하거나 실패 과정을 추적할 때 사용한다."
metadata:
  routing: "purpose=verify,test; target=browser-ui; output=results,trace"
---

# Playwright

## When to use

Use to verify clicks, input, and navigation in a local web UI or to get a trace for a test failure. Choose static extraction or an HTTP client when browser interaction is unnecessary.

## Environment and dependencies

Identify the OS, shell, runtime, and project configuration. Check project-local dependencies, virtual environments, existing executable paths, and global installs. Reuse a compatible version and leave unrelated versions and settings alone.

Find the project's test script and installed Playwright executable. Check browser and runtime compatibility and prevent automated `npx` package installation or browser downloads.

## Installation approval and restricted networks

- If a tool or dependency is missing, identify what is needed and why, its target version, official source and install method, scope and environment impact, admin requirements, and any existing alternative. Wait for explicit approval. A task or skill request alone does not grant permission to install.
- Before approval, do not install, download, update, remove, elevate privileges, or change system environment variables or global settings. Check network and security policy and look for an approved internal repository or local package. Offline installation also requires approval.
- A connection failure alone does not establish that the environment is air-gapped. Keep proxy, firewall, and certificate validation controls in place. If the current environment has no viable alternative, report the blocker and prerequisites.

## Run and verify

Check the installed version and help before adapting the documented example. Choose the actual input and an unused output path. Use the minimum required access and scope, and keep internal data local.

```text
playwright test tests/smoke.spec.ts --project=chromium --trace=retain-on-failure
```

Check the exit status, stdout, stderr, and generated artifacts. Run the example only if the configured `chromium` project and test file exist. Check pass, fail, and skip counts and trace paths. Keep traces local because they can contain request bodies and authentication state.

## Troubleshooting and alternatives

Diagnose the cause before rerunning the same command. For startup errors, check the browser binary and OS libraries against the Playwright version. For selector errors, compare role-based locators and actual accessible names. Prefer Selenium for existing WebDriver tests or Scrapy for static HTML collection.

## Report results

Classify the outcome as success, partial success, failure, unable to run, or awaiting user approval. Report the tool and version, why it was selected, whether an existing installation was reused, any installation or environment changes, work performed, artifacts, verification evidence, failures or limits, and alternatives used, as relevant. Mark work that was not run as unverified.

For usage and distribution, see the [official documentation](https://playwright.dev/docs/test-cli) and [repository](https://github.com/microsoft/playwright). Check version-specific browser paths and binary requirements in the [browser documentation](https://playwright.dev/docs/browsers).
