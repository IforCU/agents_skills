"""Compare recorded skill-routing runs; this program does not execute agents.

Usage: python agent-routing/experimental/evaluate.py cases.json before.json after.json
UTF-8 JSON input. Cases: {"cases": [{"id", "request", "required": [skill],
"optional": [skill], "checks": [check_id]}]}. Each run file: {"runs":
[{"case_id": str, "run_id": str, "loaded": [skill], "checks": {check_id:
true|false|null}, "success": true|false|null, "rework": true|false|null,
"input_tokens": number|null, "output_tokens": number|null,
"cache_read_tokens": number|null, "cache_write_tokens": number|null,
"seconds": number|null, "cost": number|null}]}. Missing measurements are null
or omitted; checks must explicitly contain every check ID. Evaluators independently
judge success, rework and checks from evidence; a load is a detailed SKILL.md
read, not a catalog listing. Costs must use the same currency and accounting basis.
Reports are micro-aggregated across runs; incomplete measurements produce null
for the affected aggregate. Zero denominators produce null. The program validates
records, not evidence provenance, experimental controls or currency equivalence.
"""
import json
import math
import sys
from collections import Counter
from pathlib import Path

METRICS = ("input_tokens", "output_tokens", "cache_read_tokens", "cache_write_tokens", "seconds", "cost")


def fail(message):
    raise ValueError(message)


def names(value, label):
    if not isinstance(value, list) or any(not isinstance(x, str) or not x.strip() for x in value) or len(set(value)) != len(value):
        fail(f"{label}: expected unique nonempty strings")
    return set(value)


def read(path):
    def reject_constant(value):
        fail(f"invalid JSON constant: {value}")
    return json.loads(Path(path).read_text(encoding="utf-8"), parse_constant=reject_constant)


def validate_cases(data):
    if not isinstance(data, dict) or not isinstance(data.get("cases"), list) or not data["cases"]:
        fail("cases must be a nonempty list")
    cases = {}
    for c in data["cases"]:
        if not isinstance(c, dict) or not isinstance(c.get("id"), str) or not c["id"].strip() or c["id"] in cases or not isinstance(c.get("request"), str) or not c["request"].strip():
            fail("invalid or duplicate case id or request")
        required, optional, checks = (names(c.get(k), k) for k in ("required", "optional", "checks"))
        if required & optional:
            fail("required and optional overlap")
        cases[c["id"]] = (required, optional, checks)
    return cases


def validate_runs(data, cases):
    if not isinstance(data, dict) or not isinstance(data.get("runs"), list) or not data["runs"]:
        fail("runs must be a nonempty list")
    seen, counts = set(), Counter()
    for run in data["runs"]:
        if not isinstance(run, dict) or run.get("case_id") not in cases or not isinstance(run.get("run_id"), str) or not run["run_id"].strip():
            fail("invalid case_id or run_id")
        key = (run["case_id"], run["run_id"])
        if key in seen:
            fail("duplicate run")
        seen.add(key)
        counts[key[0]] += 1
        names(run.get("loaded"), "loaded")
        checks = run.get("checks")
        if not isinstance(checks, dict) or set(checks) != cases[key[0]][2] or any(v is not None and type(v) is not bool for v in checks.values()):
            fail("checks must contain exactly the case check IDs with boolean or null values")
        for field in ("success", "rework"):
            if run.get(field) is not None and type(run[field]) is not bool:
                fail(f"{field} must be boolean or null")
        for field in METRICS:
            v = run.get(field)
            if v is not None and (type(v) not in (int, float) or not math.isfinite(v) or v < 0 or (field.endswith("tokens") and (type(v) is not int))):
                fail(f"{field} must be a finite nonnegative number (integer for tokens)")
    if set(counts) != set(cases):
        fail("each case must have at least one run")
    return data["runs"], counts


def ratio(n, d):
    return n / d if d else None


def summarize(runs, cases):
    hit = required_total = accepted = loaded_total = 0
    check_values = []
    for r in runs:
        required, optional, _ = cases[r["case_id"]]
        loaded = set(r["loaded"])
        hit += len(required & loaded)
        required_total += len(required)
        accepted += len(loaded & (required | optional))
        loaded_total += len(loaded)
        check_values.extend(r["checks"].values())
    result = {"runs": len(runs), "required_hits": hit, "required_total": required_total,
              "accepted_loads": accepted, "loaded_total": loaded_total,
              "recall": ratio(hit, required_total), "precision": ratio(accepted, loaded_total),
              "checks_total": len(check_values), "checks_observed": sum(v is not None for v in check_values),
              "compliance": ratio(sum(v is True for v in check_values), len(check_values)) if all(v is not None for v in check_values) else None}
    for field in ("success", "rework"):
        values = [r.get(field) for r in runs]
        result[field + "_observed"] = sum(v is not None for v in values)
        result[field + "_rate"] = ratio(sum(v is True for v in values), len(values)) if all(v is not None for v in values) else None
    for field in METRICS:
        values = [r.get(field) for r in runs]
        result[field + "_observed"] = sum(v is not None for v in values)
        result[field + "_total"] = sum(values) if all(v is not None for v in values) else None
        result[field + "_mean"] = ratio(sum(values), len(values)) if all(v is not None for v in values) else None
    result["cost_per_success"] = (ratio(result["cost_total"], sum(r["success"] is True for r in runs))
                                  if result["cost_total"] is not None and result["success_observed"] == len(runs) else None)
    return result


def evaluate(case_data, before_data, after_data):
    cases = validate_cases(case_data)
    before, before_counts = validate_runs(before_data, cases)
    after, after_counts = validate_runs(after_data, cases)
    if before_counts != after_counts:
        fail("before and after must have the same number of runs for each case")
    return {"before": summarize(before, cases), "after": summarize(after, cases), "runs_per_case": dict(before_counts)}


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 3:
        print(__doc__, file=sys.stderr)
        return 2
    try:
        print(json.dumps(evaluate(*(read(p) for p in argv)), ensure_ascii=False, indent=2, allow_nan=False))
    except (ValueError, TypeError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
