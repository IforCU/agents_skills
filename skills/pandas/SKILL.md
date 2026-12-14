---
name: pandas
description: "Clean and convert tabular data in an existing Python workflow, handle missing values and column types, and compute grouped statistics. For standalone SQL over local files, use duckdb. 표 데이터의 결측값과 자료형을 정리하고 그룹별 통계를 계산할 때 사용한다."
metadata:
  routing: "purpose=clean,aggregate; target=tabular-data; output=data,statistics"
---

# Pandas

## When to use

Use for reproducible table cleaning, missing-value handling, aggregation, and conversion in an existing Python workflow. Consider other tools for joins larger than available memory or single JSON expressions.

## Environment and approval

Reuse a compatible project-local, virtual-environment, or global installation, and leave unrelated versions and settings alone. If something is missing, report what is needed and why, the version, official source, install scope, and admin needs, then wait for explicit approval. A task or skill request is not approval. Until approved, do not install, download, update, remove, elevate privileges, or change system or global settings. A connection failure does not prove an air-gapped network. Keep proxy, firewall, and certificate checks in place, and report the blocker if no approved alternative exists.

Check `pandas.__version__` in the virtual environment. For Parquet or Excel, confirm that the required engine is installed.

## Run and verify

Check the installed version and help before adapting the example. Use the real input, an unused output path, and the minimum scope, and keep internal data local.

```python
import pandas as pd

frame = pd.read_csv('events.csv', dtype={'id': 'string'})
assert frame['id'].notna().all()
print(frame.groupby('status', dropna=False).size())
```

Check the exit status, stderr, and generated artifacts. Compare row counts, columns, leading zeros in IDs, missing values, and aggregate totals with sample source data. When writing to a new path, reload the output and check types and counts.

## Troubleshooting and alternatives

Distinguish encoding, delimiter, and date parsing problems. Report any skipped rows. Use DuckDB for disk-based SQL or jq to transform a single JSON structure.

## Report results

Report the outcome as success, partial success, failure, unable to run, or awaiting approval, with the tool version, installation or environment changes, artifacts, verification evidence, and limits. Mark anything not run as unverified.

For usage and distribution, see the [official documentation](https://pandas.pydata.org/docs/reference/api/pandas.read_csv.html) and [repository](https://github.com/pandas-dev/pandas).
