---
name: duckdb
description: "Join or aggregate local CSV and Parquet files with SQL. Use to check row counts, column types, and missing values. For processing inside existing Python code, use pandas. 로컬 데이터 파일을 SQL로 결합하거나 집계하고 행 수, 열 자료형, 결측값을 확인할 때 사용한다."
metadata:
  routing: "purpose=aggregate,join; target=tabular-data; output=statistics"
---

# DuckDB

## When to use

Use SQL to inspect schemas, join and aggregate local files such as CSV or Parquet, and check data quality. Use a service database for transactions or jq for simple JSON key filtering.

## Environment and approval

Reuse a compatible project-local, virtual-environment, or global installation, and leave unrelated versions and settings alone. If something is missing, report what is needed and why, the version, official source, install scope, and admin needs, then wait for explicit approval. A task or skill request is not approval. Until approved, do not install, download, update, remove, elevate privileges, or change system or global settings. A connection failure does not prove an air-gapped network. Keep proxy, firewall, and certificate checks in place, and report the blocker if no approved alternative exists.

Check `duckdb -version` and the local CLI or package. If a query needs an extension, check its local availability and the automatic install and load settings. Use trusted local inputs.

## Run and verify

Check the installed version and help before adapting the example. Use the real input, an unused output path, and the minimum scope, and keep internal data local.

```text
duckdb -c "SELECT count(*) AS row_count FROM read_parquet('events.parquet');"
```

Check the exit status, stderr, and generated artifacts. Compare the schema, row and NULL counts, and before-and-after join results with expectations. Specify required column types explicitly where inference is insufficient.

## Troubleshooting and alternatives

For conversion errors, inspect the actual input format and specify column types. Follow the approval procedure for missing extensions and leave automatic installation off. Use Pandas for a Python analysis pipeline or jq for lightweight JSON filtering.

## Report results

Report the outcome as success, partial success, failure, unable to run, or awaiting approval, with the tool version, installation or environment changes, artifacts, verification evidence, and limits. Mark anything not run as unverified.

For usage and distribution, see the [official documentation](https://duckdb.org/docs/stable/clients/cli/overview) and [repository](https://github.com/duckdb/duckdb).
