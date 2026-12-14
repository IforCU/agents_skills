---
name: duckdb
description: "Join or aggregate local CSV and Parquet files with SQL. Use to check row counts, column types, and missing values. 로컬 데이터 파일을 SQL로 결합하거나 집계하고 행 수, 열 자료형, 결측값을 확인할 때 사용한다."
metadata:
  routing: "purpose=aggregate,join; target=tabular-data; output=statistics"
---

# DuckDB

## When to use

Use SQL to inspect schemas, join and aggregate local files such as CSV or Parquet, and check data quality. Use a service database for transactions or jq for simple JSON key filtering.

## Environment and dependencies

Identify the OS, shell, runtime, and project configuration. Check project-local dependencies, virtual environments, existing executable paths, and global installs. Reuse a compatible version and leave unrelated versions and settings alone.

Check `duckdb -version` and the local CLI or package. If a query needs an extension, check its local availability and the automatic install and load settings. Use trusted local inputs.

## Installation approval and restricted networks

- If a tool or dependency is missing, identify what is needed and why, its target version, official source and install method, scope and environment impact, admin requirements, and any existing alternative. Wait for explicit approval. A task or skill request alone does not grant permission to install.
- Before approval, do not install, download, update, remove, elevate privileges, or change system environment variables or global settings. Check network and security policy and look for an approved internal repository or local package. Offline installation also requires approval.
- A connection failure alone does not establish that the environment is air-gapped. Keep proxy, firewall, and certificate validation controls in place. If the current environment has no viable alternative, report the blocker and prerequisites.

## Run and verify

Check the installed version and help before adapting the documented example. Choose the actual input and an unused output path. Use the minimum required access and scope, and keep internal data local.

```text
duckdb -c "SELECT count(*) AS row_count FROM read_parquet('events.parquet');"
```

Check the exit status, stdout, stderr, and generated artifacts. Compare the schema, row and NULL counts, and before-and-after join results with expectations. Specify required column types explicitly where inference is insufficient.

## Troubleshooting and alternatives

Diagnose the cause before rerunning the same command. For conversion errors, inspect the actual input format and specify column types. Follow the approval procedure for missing extensions and leave automatic installation off. Use Pandas for a Python analysis pipeline or jq for lightweight JSON filtering.

## Report results

Classify the outcome as success, partial success, failure, unable to run, or awaiting user approval. Report the tool and version, why it was selected, whether an existing installation was reused, any installation or environment changes, work performed, artifacts, verification evidence, failures or limits, and alternatives used, as relevant. Mark work that was not run as unverified.

For usage and distribution, see the [official documentation](https://duckdb.org/docs/stable/clients/cli/overview) and [repository](https://github.com/duckdb/duckdb).
