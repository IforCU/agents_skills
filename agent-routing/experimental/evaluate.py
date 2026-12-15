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
Output also has "intervals" (95% Wilson for recall, precision, compliance; descriptive, assumes
judgments within a run are independent) and "paired" (per metric, paired percentile bootstrap of
after-before differences; unit = case, mean over its runs; seed 0, 10000 resamples, 95%; null if
any run lacks the metric). CLI arguments are unchanged. Pure helpers: mcnemar_exact, wilson,
paired_bootstrap, mcnemar_power, paired_n_for_mcnemar.
"""
import json
import math
import random
import sys
from collections import Counter
from math import comb
from pathlib import Path
from statistics import NormalDist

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


def _is_int(v):
    return type(v) is int


def _is_real(v):
    return type(v) in (int, float) and math.isfinite(v)


def _check_alpha(alpha):
    if not _is_real(alpha) or not 0 < alpha < 1:
        fail("alpha must be a number in (0, 1)")


def mcnemar_exact(b, c):
    """Exact two-sided McNemar p-value from discordant counts b and c."""
    if not (_is_int(b) and _is_int(c)) or b < 0 or c < 0:
        fail("b and c must be nonnegative integers")
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    return min(1.0, 2 * sum(comb(n, i) for i in range(k + 1)) / 2 ** n)


def wilson(k, n, alpha=0.05):
    """Wilson score interval (low, high) for k successes in n trials; None when n == 0."""
    if not (_is_int(k) and _is_int(n)) or n < 0 or not 0 <= k <= n:
        fail("k and n must be integers with 0 <= k <= n")
    _check_alpha(alpha)
    if n == 0:
        return None
    z = NormalDist().inv_cdf(1 - alpha / 2)
    p = k / n
    denom = 1 + z * z / n
    center = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    low = 0.0 if k == 0 else max(0.0, center - half)
    high = 1.0 if k == n else min(1.0, center + half)
    return (low, high)


def paired_bootstrap(before, after, iters=10000, seed=0, alpha=0.05):
    """Paired percentile bootstrap of mean(after - before)."""
    if not isinstance(before, (list, tuple)) or not isinstance(after, (list, tuple)) or len(before) != len(after) or not before:
        fail("before and after must be nonempty lists of equal length")
    if any(not _is_real(v) for v in list(before) + list(after)):
        fail("values must be finite numbers")
    if not _is_int(iters) or iters < 1 or not _is_int(seed):
        fail("iters must be a positive integer and seed an integer")
    _check_alpha(alpha)
    diffs = [a - b for b, a in zip(before, after)]
    n = len(diffs)
    mean_diff = math.fsum(diffs) / n
    if len(set(diffs)) == 1:
        means = [diffs[0]] * iters
        mean_diff = diffs[0]
    else:
        rng = random.Random(seed)
        means = sorted(math.fsum(rng.choices(diffs, k=n)) / n for _ in range(iters))
    low = means[max(0, min(iters - 1, math.floor(alpha / 2 * iters)))]
    high = means[max(0, min(iters - 1, math.ceil((1 - alpha / 2) * iters) - 1))]
    return {"n": n, "mean_diff": mean_diff, "low": low, "high": high, "iters": iters, "seed": seed, "alpha": alpha}


def _log_binom_pmf(i, n, p):
    if p <= 0:
        return 0.0 if i == 0 else -math.inf
    if p >= 1:
        return 0.0 if i == n else -math.inf
    return math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1) + i * math.log(p) + (n - i) * math.log1p(-p)


def _reject_prob(d, q, alpha):
    """P(exact McNemar rejects | d discordant pairs, b ~ Bin(d, q)); independent of the pair count."""
    if d == 0:
        return 0.0
    k, term, cum = -1, 1, 0
    for i in range(d + 1):
        cum += term
        if min(1.0, 2 * cum / 2 ** d) > alpha:
            break
        k = i
        term = term * (d - i) // (i + 1)
    if k < 0:
        return 0.0
    total = 0.0
    for b in range(d + 1):
        if b <= k or b >= d - k:
            total += math.exp(_log_binom_pmf(b, d, q))
    return min(1.0, total)


def _power_inputs(p_b, p_c, alpha):
    if not _is_real(p_b) or not _is_real(p_c) or p_b < 0 or p_c < 0 or not 0 < p_b + p_c <= 1:
        fail("p_b, p_c must be in [0, 1] with 0 < p_b + p_c <= 1")
    _check_alpha(alpha)
    return p_b + p_c, p_b / (p_b + p_c)


def _power_for(n, psi, rates):
    total = 0.0
    for d in range(1, n + 1):
        lw = _log_binom_pmf(d, n, psi)
        if lw > -745:
            total += math.exp(lw) * rates(d)
    return min(1.0, total)


def mcnemar_power(n, p_b, p_c, alpha=0.05):
    """Exact power of the two-sided exact McNemar test with n pairs (p_b, p_c: discordant cell probabilities)."""
    if not _is_int(n) or n < 0:
        fail("n must be a nonnegative integer")
    psi, q = _power_inputs(p_b, p_c, alpha)
    return _power_for(n, psi, lambda d: _reject_prob(d, q, alpha))


def paired_n_for_mcnemar(p_b, p_c, alpha=0.05, power=0.8, max_n=2000):
    """Smallest n in 1..max_n whose exact power >= power (first crossing; exact power is saw-toothed), else None."""
    psi, q = _power_inputs(p_b, p_c, alpha)
    if not _is_real(power) or not 0 < power < 1 or not _is_int(max_n) or max_n < 1:
        fail("power must be in (0, 1) and max_n a positive integer")
    if p_b == p_c:
        return None
    cache = {}

    def rates(d):
        if d not in cache:
            cache[d] = _reject_prob(d, q, alpha)
        return cache[d]
    for n in range(1, max_n + 1):
        if _power_for(n, psi, rates) >= power:
            return n
    return None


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
              "checks_total": len(check_values), "checks_passed": sum(v is True for v in check_values), "checks_observed": sum(v is not None for v in check_values),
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


def paired_cases(before, after, field):
    """Per-case run means (sorted by case_id) for before/after, or None if any run lacks the field."""
    by = []
    for runs in (before, after):
        d = {}
        for r in runs:
            d.setdefault(r["case_id"], []).append(r.get(field))
        by.append(d)
    if any(v is None for d in by for vs in d.values() for v in vs):
        return None
    ids = sorted(by[0])
    return [[math.fsum(d[i]) / len(d[i]) for i in ids] for d in by]


def intervals(s):
    pairs = {"recall": (s["required_hits"], s["required_total"]), "precision": (s["accepted_loads"], s["loaded_total"]),
             "compliance": (s["checks_passed"], s["checks_total"]) if s["compliance"] is not None else None}
    return {k: (list(wilson(*v)) if v and v[1] else None) for k, v in pairs.items()}


def evaluate(case_data, before_data, after_data):
    cases = validate_cases(case_data)
    before, before_counts = validate_runs(before_data, cases)
    after, after_counts = validate_runs(after_data, cases)
    if before_counts != after_counts:
        fail("before and after must have the same number of runs for each case")
    b, a = summarize(before, cases), summarize(after, cases)
    paired = {}
    for m in METRICS:
        units = paired_cases(before, after, m)
        paired[m] = paired_bootstrap(*units, 10000, 0, 0.05) if units else None
    return {"before": b, "after": a, "runs_per_case": dict(before_counts),
            "intervals": {"before": intervals(b), "after": intervals(a)}, "paired": paired}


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
