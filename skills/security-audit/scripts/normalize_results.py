#!/usr/bin/env python3
"""Normalize SARIF 2.1.0 files into one common finding format.

Usage:
    python normalize_results.py SARIF [SARIF ...] --output FILE [--max-bytes N]

Reads one or more SARIF 2.1.0 files (UTF-8, BOM allowed) and writes a single
JSON document with `sources`, `findings` and `groups`.

- One `sources` entry is written per SARIF run (a file can hold several runs).
- Each finding carries tool, rule id, title, level, security severity (raw
  string), CWE and CVE ids, first physical location, and a masked message.
- Findings with the same id (tool, rule, uri, line, first fingerprint) are
  merged and `occurrences` is incremented.
- Findings are grouped across tools by (normalized uri, start line, CWE set,
  or tool+rule when no CWE is known).
- Source code snippets (region.snippet, contextRegion) are never copied.
- Messages are cut to 500 characters and long slash-free tokens of 24+
  characters are replaced with [REDACTED] to avoid copying secrets. This can
  also mask long identifiers.
- `status` is left null and `evidence` is "TOOL"; status and severity are
  decided later during verification.

- A result that points to its file only by `artifactLocation.index` takes uri
  and uriBaseId from `run.artifacts[index].location`. When that is not found,
  uri stays null and the index is part of the finding id and the group key.

Input is validated first (size, JSON, `runs` list, version exactly 2.1.0, tool
name, `results` absent, null or a list of objects);
on any error a message goes to stderr, the exit code is 2 and no output file
is written. Output is deterministic apart from `generated_at`.

Limits: only the first physical location of a result is kept; code flows,
fixes and suppressions are ignored.
"""
import argparse
import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

CWE_RE = re.compile(r"(?i)cwe[-_/]?0*(\d+)")
CVE_RE = re.compile(r"(?i)CVE-\d{4}-\d{4,}")
TOKEN_RE = re.compile(r"(?<![A-Za-z0-9_+=/-])[A-Za-z0-9_+=-]{24,}(?![A-Za-z0-9_+=/-])")
MAX_MESSAGE = 500


class InputError(Exception):
    pass


def digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def as_list(value):
    if value is None:
        return []
    return value if isinstance(value, list) else [value]


def strings(value):
    return [v for v in as_list(value) if isinstance(v, str)]


def get(obj, *path):
    for key in path:
        if not isinstance(obj, dict):
            return None
        obj = obj.get(key)
    return obj


def mask(text):
    return TOKEN_RE.sub("[REDACTED]", text)[:MAX_MESSAGE]


def extract_cwe(texts):
    found = set()
    for text in texts:
        found.update(f"CWE-{int(n)}" for n in CWE_RE.findall(text))
    return sorted(found, key=lambda c: int(c[4:]))


def extract_cve(texts):
    found = set()
    for text in texts:
        found.update(m.upper() for m in CVE_RE.findall(text))
    return sorted(found)


def load(path, max_bytes):
    p = Path(path)
    try:
        size = p.stat().st_size
    except OSError as exc:
        raise InputError(f"{path}: cannot read ({exc})")
    if size > max_bytes:
        raise InputError(f"{path}: file too large ({size} > {max_bytes} bytes)")
    raw = p.read_bytes()
    try:
        data = json.loads(raw.decode("utf-8-sig"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise InputError(f"{path}: not valid JSON ({exc})")
    if not isinstance(data, dict) or not isinstance(data.get("runs"), list):
        raise InputError(f"{path}: top-level object with a 'runs' list is required")
    version = data.get("version")
    if version != "2.1.0":
        raise InputError(f"{path}: unsupported SARIF version {version!r} (need 2.1.0)")
    for i, run in enumerate(data["runs"]):
        if not isinstance(get(run, "tool", "driver", "name"), str) or not run["tool"]["driver"]["name"]:
            raise InputError(f"{path}: runs[{i}] has no tool.driver.name")
        results = run.get("results")
        if results is not None and (not isinstance(results, list)
                                    or not all(isinstance(r, dict) for r in results)):
            raise InputError(f"{path}: runs[{i}].results must be a list of objects")
    return hashlib.sha256(raw).hexdigest(), data


def rule_tables(run):
    driver = run["tool"]["driver"]
    by_index = [r for r in as_list(driver.get("rules"))]
    by_id = {}
    for rule in by_index + [r for ext in as_list(get(run, "tool", "extensions"))
                            for r in as_list(ext.get("rules") if isinstance(ext, dict) else None)]:
        if isinstance(rule, dict) and isinstance(rule.get("id"), str):
            by_id.setdefault(rule["id"], rule)
    return by_index, by_id


def first_location(result, artifacts=()):
    for loc in as_list(result.get("locations")):
        phys = get(loc, "physicalLocation")
        if isinstance(phys, dict):
            region = phys.get("region") if isinstance(phys.get("region"), dict) else {}
            art = phys.get("artifactLocation") if isinstance(phys.get("artifactLocation"), dict) else {}
            uri, base, index = art.get("uri"), art.get("uriBaseId"), None
            if uri is None:
                index = art.get("index")
                index = index if isinstance(index, int) and not isinstance(index, bool) else None
                target = get(artifacts[index], "location") if index is not None and 0 <= index < len(artifacts) else None
                if isinstance(target, dict) and target.get("uri") is not None:
                    uri, index = target.get("uri"), None
                    base = base if base is not None else target.get("uriBaseId")
            location = {
                "uri": uri, "uri_base_id": base,
                "start_line": region.get("startLine"),
                "start_column": region.get("startColumn"),
                "end_line": region.get("endLine"),
            }
            if index is not None:
                location["artifact_index"] = index
            return location
    return None


def fingerprint(result):
    for key in ("partialFingerprints", "fingerprints"):
        table = result.get(key)
        if isinstance(table, dict) and table:
            return str(table[sorted(table)[0]])
    return ""


def normalize_result(result, tool, version, by_index, by_id, artifacts=()):
    index = result.get("ruleIndex")
    indexed = by_index[index] if isinstance(index, int) and 0 <= index < len(by_index) else None
    indexed = indexed if isinstance(indexed, dict) else None
    rule_id = result.get("ruleId") or get(result, "rule", "id") or (indexed or {}).get("id")
    rule_id = rule_id if isinstance(rule_id, str) and rule_id else "unknown"
    rule = by_id.get(rule_id) or indexed or {}
    props = rule.get("properties") if isinstance(rule.get("properties"), dict) else {}
    rprops = result.get("properties") if isinstance(result.get("properties"), dict) else {}

    title = get(rule, "shortDescription", "text") or rule.get("name") or rule_id
    level = result.get("level") or get(rule, "defaultConfiguration", "level") or "warning"
    severity = props.get("security-severity")
    severity = None if severity is None else str(severity)

    message = get(result, "message", "text")
    if not isinstance(message, str):
        entry = get(rule, "messageStrings", str(get(result, "message", "id")))
        message = entry if isinstance(entry, str) else (get(entry, "text") or "")
    tags = strings(props.get("tags")) + strings(rprops.get("tags"))
    cwe_texts = tags + strings(props.get("cwe"))
    for rel in as_list(rule.get("relationships")):
        name = get(rel, "target", "toolComponent", "name")
        target = get(rel, "target", "id")
        if isinstance(name, str) and "cwe" in name.lower() and target is not None:
            cwe_texts.append(f"CWE-{target}" if str(target).isdigit() else str(target))
    location = first_location(result, artifacts)
    uri = (location or {}).get("uri")
    line = (location or {}).get("start_line")
    fp = fingerprint(result)
    parts = [tool, rule_id, uri, line, fp]
    if "artifact_index" in (location or {}):
        parts.append(f"artifact#{location['artifact_index']}")  # keeps unresolved files apart
    return {
        "id": "F-" + digest("|".join(str(x) for x in parts))[:12],
        "tool": tool, "tool_version": version, "rule_id": rule_id,
        "title": str(title), "level": level, "security_severity": severity,
        "cwe": extract_cwe(cwe_texts),
        "cve": extract_cve([rule_id, str(title)] + tags),
        "location": location, "message": mask(message),
        "occurrences": 1, "status": None, "evidence": "TOOL",
    }


def group_key(finding):
    loc = finding["location"] or {}
    uri = (loc.get("uri") or "").lower().replace("\\", "/")
    ident = finding["cwe"] or [finding["tool"], finding["rule_id"]]
    key = [uri, loc.get("start_line"), ident]
    if "artifact_index" in loc:
        key.append(loc["artifact_index"])
    return json.dumps(key, ensure_ascii=False)


def normalize(paths, max_bytes):
    sources, merged = [], {}
    for path in paths:
        file_hash, data = load(path, max_bytes)
        for run in data["runs"]:
            driver = run["tool"]["driver"]
            tool = driver["name"]
            version = driver.get("semanticVersion") or driver.get("version")
            by_index, by_id = rule_tables(run)
            artifacts = as_list(run.get("artifacts"))
            results = [r for r in as_list(run.get("results")) if isinstance(r, dict)]
            sources.append({"file": path, "sha256": file_hash, "tool": tool,
                            "tool_version": version, "results": len(results)})
            for result in results:
                finding = normalize_result(result, tool, version, by_index, by_id, artifacts)
                if finding["id"] in merged:
                    merged[finding["id"]]["occurrences"] += 1
                else:
                    merged[finding["id"]] = finding
    findings = sorted(merged.values(), key=lambda f: (
        (f["location"] or {}).get("uri") or "", (f["location"] or {}).get("start_line") or 0,
        f["tool"], f["rule_id"], f["id"]))
    groups = {}
    for f in findings:
        f["group"] = "G-" + digest(group_key(f))[:12]
        g = groups.setdefault(f["group"], {"group": f["group"], "members": [], "tools": set()})
        g["members"].append(f["id"])
        g["tools"].add(f["tool"])
    group_list = [{"group": g["group"], "members": sorted(g["members"]),
                   "tools": sorted(g["tools"])} for _, g in sorted(groups.items())]
    return {
        "schema": 1,
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "sources": sources, "findings": findings, "groups": group_list,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description="Normalize SARIF 2.1.0 files.")
    parser.add_argument("sarif", nargs="+")
    parser.add_argument("--output", required=True)
    parser.add_argument("--max-bytes", type=int, default=209715200)
    args = parser.parse_args(argv)
    try:
        result = normalize(args.sarif, args.max_bytes)
    except InputError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                   encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
