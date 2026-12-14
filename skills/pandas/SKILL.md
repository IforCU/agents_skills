---
name: pandas
description: "Clean and convert tabular data in an existing Python workflow, handle missing values and column types, and compute grouped statistics. 표 데이터의 결측값과 자료형을 정리하고 그룹별 통계를 계산할 때 사용한다."
metadata:
  routing: "purpose=clean,aggregate; target=tabular-data; output=data,statistics"
---

# Pandas

## When to use

Use for reproducible table cleaning, missing-value handling, aggregation, and conversion in an existing Python workflow. Consider other tools for joins larger than available memory or single JSON expressions.

## Environment and dependencies

Identify the OS, shell, runtime, and project configuration. Check project-local dependencies, virtual environments, existing executable paths, and global installs. Reuse a compatible version and leave unrelated versions and settings alone.

Check `pandas.__version__` in the virtual environment. For Parquet or Excel, confirm that the required engine is installed.

## Installation approval and restricted networks

- If a tool or dependency is missing, identify what is needed and why, its target version, official source and install method, scope and environment impact, admin requirements, and any existing alternative. Wait for explicit approval. A task or skill request alone does not grant permission to install.
- Before approval, do not install, download, update, remove, elevate privileges, or change system environment variables or global settings. Check network and security policy and look for an approved internal repository or local package. Offline installation also requires approval.
- A connection failure alone does not establish that the environment is air-gapped. Keep proxy, firewall, and certificate validation controls in place. If the current environment has no viable alternative, report the blocker and prerequisites.

## Run and verify

Check the installed version and help before adapting the documented example. Choose the actual input and an unused output path. Use the minimum required access and scope, and keep internal data local.

```python
import pandas as pd

frame = pd.read_csv('events.csv', dtype={'id': 'string'})
assert frame['id'].notna().all()
print(frame.groupby('status', dropna=False).size())
```

Check the exit status, stdout, stderr, and generated artifacts. Compare row counts, columns, leading zeros in IDs, missing values, and aggregate totals with sample source data. When writing to a new path, reload the output and check types and counts.

## Troubleshooting and alternatives

Diagnose the cause before rerunning the same command. Distinguish encoding, delimiter, and date parsing problems. Report any skipped rows. Use DuckDB for disk-based SQL or jq to transform a single JSON structure.

## Report results

Classify the outcome as success, partial success, failure, unable to run, or awaiting user approval. Report the tool and version, why it was selected, whether an existing installation was reused, any installation or environment changes, work performed, artifacts, verification evidence, failures or limits, and alternatives used, as relevant. Mark work that was not run as unverified.

For usage and distribution, see the [official documentation](https://pandas.pydata.org/docs/reference/api/pandas.read_csv.html) and [repository](https://github.com/pandas-dev/pandas).
