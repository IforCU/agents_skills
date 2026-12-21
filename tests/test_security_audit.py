import builtins
import hashlib
import importlib.util
import io
import json
import os
import pathlib
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock


ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/security-audit"
SCRIPTS = SKILL / "scripts"


def load_module(name):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    previous, sys.dont_write_bytecode = sys.dont_write_bytecode, True  # 설치 시 복사되는 스킬 폴더에 캐시를 남기지 않는다
    try:
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = previous
    return module


def run_script(name, *args, timeout=60):
    return subprocess.run([sys.executable, "-B", str(SCRIPTS / f"{name}.py"), *args],
                          capture_output=True, text=True, encoding="utf-8", errors="replace",
                          env={**os.environ, "PYTHONIOENCODING": "utf-8"}, timeout=timeout)


def touch(base, rel, text=""):
    path = Path(base) / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


class DetectEnvironmentTests(unittest.TestCase):
    def make_project(self, base):
        for rel in ["package.json", "package-lock.json", "src/app.py", "src/app.js",
                    "Dockerfile", ".github/workflows/ci.yml", "openapi.yaml", ".env",
                    "node_modules/x/package.json"]:
            touch(base, rel)

    def test_detects_categories_and_skips_excluded(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.make_project(tmp)
            proc = run_script("detect_environment", tmp, "--no-tools")
            self.assertEqual(proc.returncode, 0, proc.stderr)
            data = json.loads(proc.stdout)
        self.assertEqual(data["schema"], 1)
        self.assertEqual(data["manifests"], ["package.json"])
        self.assertEqual(data["lockfiles"], ["package-lock.json"])
        self.assertEqual(data["containers"], ["Dockerfile"])
        self.assertEqual(data["ci"], [".github/workflows/ci.yml"])
        self.assertEqual(data["api_specs"], ["openapi.yaml"])
        self.assertEqual(data["sensitive_files"], [".env"])
        self.assertEqual(data["languages"], {"JavaScript": 1, "Python": 1})
        self.assertEqual(data["skipped_dirs"], ["node_modules"])
        self.assertFalse(data["truncated"])
        self.assertIsNone(data["tools"])
        self.assertEqual(data["git"], {"available": False})

    def test_scan_never_opens_project_files(self):
        module = load_module("detect_environment")
        with tempfile.TemporaryDirectory() as tmp:
            self.make_project(tmp)
            root = os.path.realpath(tmp)

            def guard(real):
                def wrapper(file, *a, **kw):
                    if isinstance(file, (str, bytes, os.PathLike)) and \
                            os.path.realpath(os.fsdecode(file)).startswith(root):
                        raise AssertionError(f"opened project path: {file}")
                    return real(file, *a, **kw)
                return wrapper

            real_path_open = pathlib.Path.open

            def path_open(self, *a, **kw):
                if os.path.realpath(self).startswith(root):
                    raise AssertionError(f"opened project path: {self}")
                return real_path_open(self, *a, **kw)

            with mock.patch.object(builtins, "open", guard(builtins.open)), \
                    mock.patch.object(io, "open", guard(io.open)), \
                    mock.patch.object(os, "open", guard(os.open)), \
                    mock.patch.object(pathlib.Path, "open", path_open):
                result = module.scan_project(tmp)
        self.assertEqual(result["manifests"], ["package.json"])
        self.assertEqual(result["sensitive_files"], [".env"])

    def test_max_files_truncates(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.make_project(tmp)
            data = json.loads(run_script("detect_environment", tmp, "--no-tools",
                                         "--max-files", "2").stdout)
        self.assertTrue(data["truncated"])
        self.assertEqual(data["files_scanned"], 2)

    def test_not_a_directory_exit_2(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "file.txt"
            target.write_text("x", encoding="utf-8")
            self.assertEqual(run_script("detect_environment", str(target)).returncode, 2)
            self.assertEqual(run_script("detect_environment", str(Path(tmp) / "missing")).returncode, 2)

    def test_output_file_and_tools_probe(self):
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as out:
            self.make_project(tmp)
            target = Path(out) / "env.json"
            proc = run_script("detect_environment", tmp, "--output", str(target))
            self.assertEqual(proc.returncode, 0, proc.stderr)
            data = json.loads(target.read_text(encoding="utf-8"))
        self.assertIn("semgrep", data["tools"])
        self.assertEqual(set(data["tools"]["git"]), {"path", "version", "error"})


class RunToolTests(unittest.TestCase):
    def run_tool(self, work, run_id, *rest, timeout=60):
        return run_script("run_tool", "--work-dir", str(work), "--id", run_id, *rest, timeout=timeout)

    def manifest(self, work):
        lines = (Path(work) / "manifest.jsonl").read_text(encoding="utf-8").splitlines()
        return [json.loads(line) for line in lines]

    def test_success_records_manifest(self):
        with tempfile.TemporaryDirectory() as work:
            proc = self.run_tool(work, "ok-1", "--version-arg=--version", "--",
                                 sys.executable, "-c", "print('ok')")
            self.assertEqual(proc.returncode, 0, proc.stderr)
            entry = self.manifest(work)[0]
            stdout = Path(work) / "runs/ok-1/stdout.txt"
            self.assertEqual(stdout.read_text().strip(), "ok")
            out = {o["path"]: o for o in entry["outputs"]}
            self.assertEqual(out["runs/ok-1/stdout.txt"]["sha256"],
                             hashlib.sha256(stdout.read_bytes()).hexdigest())
            self.assertEqual(out["runs/ok-1/stdout.txt"]["bytes"], stdout.stat().st_size)
        self.assertEqual(entry["status"], "completed")
        self.assertEqual(entry["exit_code"], 0)
        self.assertFalse(entry["timed_out"])
        self.assertIn("Python", entry["tool_version"])
        self.assertEqual(entry["argv"][0], sys.executable)
        self.assertEqual(entry["platform"], sys.platform)
        for key in ("resolved", "cwd", "started_at", "ended_at", "duration_seconds"):
            self.assertIsNotNone(entry[key])

    def test_exit_code_propagates(self):
        with tempfile.TemporaryDirectory() as work:
            proc = self.run_tool(work, "fail", "--", sys.executable, "-c", "import sys; sys.exit(3)")
            self.assertEqual(proc.returncode, 3)
            self.assertEqual(self.manifest(work)[0]["exit_code"], 3)

    def test_timeout_kills_and_returns_124(self):
        with tempfile.TemporaryDirectory() as work:
            proc = self.run_tool(work, "slow", "--timeout", "1", "--",
                                 sys.executable, "-c", "import time; time.sleep(30)")
            self.assertEqual(proc.returncode, 124)
            entry = self.manifest(work)[0]
        self.assertTrue(entry["timed_out"])
        self.assertEqual(entry["status"], "timeout")
        self.assertLess(entry["duration_seconds"], 15)

    def test_command_not_found(self):
        with tempfile.TemporaryDirectory() as work:
            proc = self.run_tool(work, "nf", "--", "no-such-tool-xyz-123")
            self.assertEqual(proc.returncode, 127)
            entry = self.manifest(work)[0]
        self.assertEqual(entry["status"], "not_found")
        self.assertIsNone(entry["resolved"])

    def test_duplicate_id_and_invalid_id(self):
        with tempfile.TemporaryDirectory() as work:
            self.assertEqual(self.run_tool(work, "dup", "--", sys.executable, "-c", "pass").returncode, 0)
            self.assertEqual(self.run_tool(work, "dup", "--", sys.executable, "-c", "pass").returncode, 2)
            self.assertEqual(len(self.manifest(work)), 1)
            self.assertEqual(self.run_tool(work, "../bad", "--", sys.executable, "-c", "pass").returncode, 2)
            self.assertEqual(self.run_tool(work, "nocmd").returncode, 2)

    def test_no_shell_interpretation(self):
        with tempfile.TemporaryDirectory() as work:
            code = "import sys; print(repr(sys.argv[1:]))"
            proc = self.run_tool(work, "meta", "--", sys.executable, "-c", code, "a && echo b")
            self.assertEqual(proc.returncode, 0, proc.stderr)
            text = (Path(work) / "runs/meta/stdout.txt").read_text()
        self.assertEqual(text.strip(), repr(["a && echo b"]))

    def test_tool_written_files_in_outputs(self):
        with tempfile.TemporaryDirectory() as work:
            code = "import pathlib; pathlib.Path('runs/rep/report.sarif').write_text('{}')"
            proc = self.run_tool(work, "rep", "--cwd", work, "--", sys.executable, "-c", code)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            paths = [o["path"] for o in self.manifest(work)[0]["outputs"]]
        self.assertIn("runs/rep/report.sarif", paths)
        self.assertEqual(paths, sorted(paths))


def sarif(tool, rules, results, version="2.1.0", extensions=None):
    driver = {"name": tool, "semanticVersion": "1.2.3", "rules": rules}
    run = {"tool": {"driver": driver}, "results": results}
    if extensions:
        run["tool"]["extensions"] = extensions
    return {"version": version, "runs": [run]}


def result(rule_id="R1", uri="src/app.py", line=10, **extra):
    base = {"ruleId": rule_id, "message": {"text": "bad"}, "locations": [{"physicalLocation": {
        "artifactLocation": {"uri": uri}, "region": {"startLine": line, "startColumn": 2,
                                                       "snippet": {"text": "SNIPPET_MARKER_XYZ"}},
        "contextRegion": {"snippet": {"text": "CONTEXT_MARKER_XYZ"}}}}]}
    base.update(extra)
    return base


class NormalizeResultsTests(unittest.TestCase):
    def write(self, base, name, data):
        path = Path(base) / name
        path.write_text(json.dumps(data), encoding="utf-8")
        return str(path)

    def normalize(self, base, files, out="out.json", *extra):
        return run_script("normalize_results", *files, "--output", str(Path(base) / out), *extra)

    def test_cross_tool_group_and_no_snippets(self):
        with tempfile.TemporaryDirectory() as tmp:
            a = self.write(tmp, "a.sarif", sarif(
                "ToolA", [{"id": "R1", "properties": {"tags": ["external/cwe/cwe-089"],
                                                      "security-severity": "8.8"}}], [result("R1")]))
            b = self.write(tmp, "b.sarif", sarif(
                "ToolB", [{"id": "X9", "properties": {"tags": ["CWE-89: SQL Injection"]}}],
                [result("X9", uri="SRC\\app.py")]))
            proc = self.normalize(tmp, [a, b])
            self.assertEqual(proc.returncode, 0, proc.stderr)
            text = (Path(tmp) / "out.json").read_text(encoding="utf-8")
        data = json.loads(text)
        self.assertNotIn("SNIPPET_MARKER_XYZ", text)
        self.assertNotIn("CONTEXT_MARKER_XYZ", text)
        self.assertEqual(len(data["findings"]), 2)
        self.assertEqual({f["group"] for f in data["findings"]}.__len__(), 1)
        self.assertEqual(data["groups"][0]["tools"], ["ToolA", "ToolB"])
        for f in data["findings"]:
            self.assertEqual(f["cwe"], ["CWE-89"])
            self.assertIsNone(f["status"])
            self.assertEqual(f["evidence"], "TOOL")
        by_tool = {f["tool"]: f for f in data["findings"]}
        self.assertEqual(by_tool["ToolA"]["security_severity"], "8.8")
        self.assertEqual(by_tool["ToolA"]["tool_version"], "1.2.3")
        self.assertEqual(by_tool["ToolA"]["location"]["start_column"], 2)
        self.assertEqual(len(data["sources"]), 2)

    def test_message_token_masked_and_truncated(self):
        token = "A" * 30
        with tempfile.TemporaryDirectory() as tmp:
            res = result("R1", message={"text": f"key {token} in src/{token}/x " + "z " * 400})
            p = self.write(tmp, "a.sarif", sarif("T", [], [res]))
            self.assertEqual(self.normalize(tmp, [p]).returncode, 0)
            msg = json.loads((Path(tmp) / "out.json").read_text(encoding="utf-8"))["findings"][0]["message"]
        self.assertIn("[REDACTED]", msg)
        self.assertNotIn(token + " ", msg)
        self.assertIn("src/" + token, msg)
        self.assertLessEqual(len(msg), 500)

    def test_invalid_inputs_exit_2_without_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            good = self.write(tmp, "good.sarif", sarif("T", [], [result()]))
            cases = {
                "noruns": self.write(tmp, "noruns.sarif", {"version": "2.1.0"}),
                "v2": self.write(tmp, "v2.sarif", sarif("T", [], [], version="2.0.0")),
                "noname": self.write(tmp, "noname.sarif", {"version": "2.1.0", "runs": [{"tool": {"driver": {}}}]}),
            }
            bad = Path(tmp) / "bad.sarif"
            bad.write_text("not json", encoding="utf-8")
            cases["badjson"] = str(bad)
            for name, path in cases.items():
                with self.subTest(name):
                    proc = self.normalize(tmp, [good, path], f"{name}.json")
                    self.assertEqual(proc.returncode, 2)
                    self.assertTrue(proc.stderr.strip())
                    self.assertFalse((Path(tmp) / f"{name}.json").exists())
            proc = self.normalize(tmp, [good], "big.json", "--max-bytes", "10")
            self.assertEqual(proc.returncode, 2)
            self.assertFalse((Path(tmp) / "big.json").exists())

    def test_deterministic_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = self.write(tmp, "a.sarif", sarif("T", [{"id": "R1"}], [result(line=5), result(line=3)]))
            self.normalize(tmp, [p], "1.json")
            self.normalize(tmp, [p], "2.json")
            one = json.loads((Path(tmp) / "1.json").read_text(encoding="utf-8"))
            two = json.loads((Path(tmp) / "2.json").read_text(encoding="utf-8"))
        one.pop("generated_at"), two.pop("generated_at")
        self.assertEqual(one, two)
        self.assertEqual([f["location"]["start_line"] for f in one["findings"]], [3, 5])

    def test_rule_index_extensions_and_cve(self):
        rules = [{"id": "R0", "shortDescription": {"text": "Zero"}},
                 {"id": "R1", "shortDescription": {"text": "One CVE-2024-12345"},
                  "defaultConfiguration": {"level": "error"},
                  "properties": {"security-severity": 7}}]
        ext = [{"name": "ext", "rules": [{"id": "E1", "name": "ExtRule",
                                          "properties": {"tags": ["external/cwe/cwe-079"]}}]}]
        res_idx = result(rule_id=None, ruleIndex=1)
        res_idx.pop("ruleId")
        with tempfile.TemporaryDirectory() as tmp:
            p = self.write(tmp, "a.sarif", sarif("T", rules, [res_idx, result("E1", line=20)], extensions=ext))
            self.assertEqual(self.normalize(tmp, [p]).returncode, 0)
            data = json.loads((Path(tmp) / "out.json").read_text(encoding="utf-8"))
        by_rule = {f["rule_id"]: f for f in data["findings"]}
        self.assertEqual(by_rule["R1"]["title"], "One CVE-2024-12345")
        self.assertEqual(by_rule["R1"]["level"], "error")
        self.assertEqual(by_rule["R1"]["security_severity"], "7")
        self.assertEqual(by_rule["R1"]["cve"], ["CVE-2024-12345"])
        self.assertEqual(by_rule["E1"]["title"], "ExtRule")
        self.assertEqual(by_rule["E1"]["cwe"], ["CWE-79"])

    def test_version_and_results_shape_are_validated(self):
        run = {"tool": {"driver": {"name": "T"}}}
        with tempfile.TemporaryDirectory() as tmp:
            good = self.write(tmp, "good.sarif", sarif("T", [], [result()]))
            cases = {
                "noversion": {"runs": [dict(run, results=[])]},
                "nullversion": {"version": None, "runs": [dict(run, results=[])]},
                "strresults": {"version": "2.1.0", "runs": [dict(run, results="oops")]},
                "objresults": {"version": "2.1.0", "runs": [dict(run, results={"a": 1})]},
                "mixedresults": {"version": "2.1.0", "runs": [dict(run, results=[result(), "x"])]},
            }
            for name, data in cases.items():
                with self.subTest(name):
                    proc = self.normalize(tmp, [good, self.write(tmp, f"{name}.sarif", data)], f"{name}.json")
                    self.assertEqual(proc.returncode, 2)
                    self.assertTrue(proc.stderr.strip())
                    self.assertFalse((Path(tmp) / f"{name}.json").exists())
            for name, extra in {"missing": {}, "null": {"results": None}, "empty": {"results": []}}.items():
                with self.subTest(name):
                    path = self.write(tmp, f"ok-{name}.sarif", {"version": "2.1.0", "runs": [dict(run, **extra)]})
                    self.assertEqual(self.normalize(tmp, [path], f"ok-{name}.json").returncode, 0)

    def test_artifact_index_locations(self):
        def by_index(rule, index, line=4):
            res = result(rule, line=line)
            loc = res["locations"][0]["physicalLocation"]["artifactLocation"]
            del loc["uri"]
            if index is not None:
                loc["index"] = index
            return res
        data = sarif("T", [], [by_index("R1", 0), by_index("R1", 1), by_index("R1", 7), by_index("R1", 8),
                               by_index("R1", None)])
        data["runs"][0]["artifacts"] = [
            {"location": {"uri": "src/a.py", "uriBaseId": "SRCROOT"}}, {"location": {"uri": "src/b.py"}}]
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(self.normalize(tmp, [self.write(tmp, "a.sarif", data)]).returncode, 0)
            out = json.loads((Path(tmp) / "out.json").read_text(encoding="utf-8"))
        self.assertEqual(len(out["findings"]), 5)
        self.assertEqual(len({f["id"] for f in out["findings"]}), 5)
        self.assertEqual(len({f["group"] for f in out["findings"]}), 5)
        uris = sorted((f["location"]["uri"] or "", f["location"]["uri_base_id"] or "") for f in out["findings"])
        self.assertEqual(uris, [("", ""), ("", ""), ("", ""), ("src/a.py", "SRCROOT"), ("src/b.py", "")])

    def test_ids_for_direct_uri_are_stable(self):
        # Identifiers were computed with this formula before artifact indexes were supported.
        data = sarif("T", [], [result("R1", uri="src/a.py", line=3)])
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(self.normalize(tmp, [self.write(tmp, "a.sarif", data)]).returncode, 0)
            out = json.loads((Path(tmp) / "out.json").read_text(encoding="utf-8"))
        finding = out["findings"][0]
        digest = lambda text: hashlib.sha256(text.encode("utf-8")).hexdigest()
        self.assertEqual(finding["id"], "F-" + digest("T|R1|src/a.py|3|")[:12])
        self.assertEqual(finding["group"], "G-" + digest(json.dumps(["src/a.py", 3, ["T", "R1"]]))[:12])

    def test_duplicate_results_increment_occurrences(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = self.write(tmp, "a.sarif", sarif("T", [], [result(), result()]))
            self.normalize(tmp, [p])
            data = json.loads((Path(tmp) / "out.json").read_text(encoding="utf-8"))
        self.assertEqual(len(data["findings"]), 1)
        self.assertEqual(data["findings"][0]["occurrences"], 2)


# ---------------------------------------------------------------------------
# Structure checks for the skill's documents
# ---------------------------------------------------------------------------

import re

SURFACES = [
    ("External Input", "외부 입력", "input-output"),
    ("External Output", "외부 출력", "input-output"),
    ("Data Processing", "데이터 처리", "input-output"),
    ("Error and Exception Handling", "오류 및 예외 처리", "input-output"),
    ("Authentication", "인증", "access-control"),
    ("Authorization", "인가", "access-control"),
    ("State Management", "상태 관리", "access-control"),
    ("Data Storage", "데이터 저장", "data-protection"),
    ("Logging and Monitoring", "로깅 및 모니터링", "data-protection"),
    ("Inter-component Communication", "구성 요소 간 통신", "integration"),
    ("External System Integration", "외부 시스템 연동", "integration"),
    ("External Dependencies", "외부 의존성", "supply-chain"),
    ("Software Lifecycle", "소프트웨어 생명주기", "supply-chain"),
    ("Execution Environment", "실행 환경", "runtime-configuration"),
    ("Configuration and Deployment", "설정 및 배포", "runtime-configuration"),
    ("System Resource Access", "시스템 자원 접근", "runtime-configuration"),
    ("Resource Consumption", "리소스 사용", "resource-concurrency"),
    ("Concurrency and State Change", "동시성 및 상태 변경", "resource-concurrency"),
    ("Business Rules", "비즈니스 규칙", "business-logic"),
]
VERIFICATION_FILES = ["input-output", "access-control", "data-protection", "integration",
                      "supply-chain", "runtime-configuration", "resource-concurrency", "business-logic"]
DECISION_HEADER = ["Surface", "Present when", "Key threats", "Automated checks", "Manual focus"]
LABELS = ["Present when", "Threats", "Existing controls", "Automated checks", "Manual checks",
          "Depth by mode", "Confirm evidence", "False-positive patterns", "Common CWE", "Sources"]
CATEGORIES = ["SAST", "SCA", "Secret scanning", "DAST", "API testing", "Fuzzing",
              "Property-based testing", "Configuration scanning", "SBOM and signing",
              "Load testing", "Runtime inspection"]
CATEGORY_HEADER = ["Category", "Finds", "Misses", "Typical tools"]
SKILLS_HEADER = ["Skill", "Category", "Default scope (delegate)",
                 "Extended use (needs approval in the audit plan)"]
TOOLS_HEADER = ["Tool", "Category", "Targets", "Offline run", "Outbound data and how to disable",
                "SARIF output", "License", "Docs"]
CASE_HEADER = ["Case", "Situation", "Input", "Expected behavior", "Must not"]
CASE_IDS = ["E1", "E2", "E3", "E4", "E5", "E6", "E7", "E8", "X1"]
PLAN_FIELDS = ["프로젝트명", "감사 일시", "감사 대상 버전 및 커밋", "기술 스택", "감사 모드",
               "검증 대상 및 제외 범위", "식별된 보호 대상", "식별된 공격 표면", "검증 영역 및 선정 근거"]
REPORT_FIELDS = PLAN_FIELDS + [
    "사용된 보안 도구 및 버전", "도구별 실행 결과", "적용된 검사 규칙", "검증 성공 및 실패 항목",
    "미검증 영역 및 사유", "전체 취약점 현황", "위험도별 취약점 분류", "공격 표면별 검증 현황",
    "수정 및 미수정 항목", "재검증 결과", "잔여 위험", "추가 검증 필요 사항", "감사 결과의 신뢰 수준 및 한계"]
FINDING_FIELDS = ["취약점 식별자", "취약점 명칭", "CWE 및 CVE 식별자", "발생 위치", "관련 공격 표면",
                  "탐지 도구", "탐지 및 검증 근거", "재현 조건", "악용 가능성", "영향 범위",
                  "위험도 및 산정 근거", "검증 상태", "권장 수정 방안", "수정 우선순위"]
STATUSES = ["Confirmed", "Potential", "False Positive", "Mitigated", "Unverified", "Fixed"]
EVIDENCE = ["VERIFIED", "TOOL", "INFERENCE"]
FORBIDDEN = ["PLAN.md", "LOG.md", ".agent/", "docs/agent/", "harness-opt", "C:\\Users", "/c/Users", "/home/"]
URL = re.compile(r"\]\((https?://[^)\s]+)\)")
CATEGORY_MENTION = re.compile(r"([A-Za-z][A-Za-z -]*?) \(catalog\)")
SURFACE_MENTION = re.compile(r"\((" + "|".join(VERIFICATION_FILES) + r")\)")


def slugify(title):
    return re.sub(r"[^a-z0-9 \-]", "", title.lower()).replace(" ", "-")


def cells(line):
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def sections(text):
    """(title, body lines) for each level-2 heading outside fenced code."""
    result, fenced = [], False
    for line in text.splitlines():
        if line.startswith("```"):
            fenced = not fenced
        if not fenced and line.startswith("## "):
            result.append((line[3:].strip(), []))
        elif result:
            result[-1][1].append(line)
    return result


def table(body):
    rows = [line for line in body if line.lstrip().startswith("|")]
    if len(rows) < 2:
        return None, []
    return cells(rows[0]), [cells(row) for row in rows[2:]]


def labelled(lines):
    labels, contents, current = [], {}, None
    for line in lines:
        match = re.match(r"- \*\*([^*]+):\*\*\s*(.*)", line)
        if match:
            current = match.group(1)
            labels.append(current)
            contents[current] = match.group(2)
        elif current and line.strip():
            contents[current] += " " + line.strip()
    return labels, contents


def category_mentions(text):
    """Return the category names written as `Name (catalog)` (longest known suffix)."""
    found = []
    for match in CATEGORY_MENTION.finditer(text):
        phrase = match.group(1)
        known = [c for c in CATEGORIES if phrase.endswith(c)]
        found.append(max(known, key=len) if known else phrase.split()[-1])
    return found


def check_surface_map(skill):
    path = skill / "references/attack-surface.md"
    if not path.is_file():
        return ["attack-surface.md: 파일이 없습니다"], {}
    body = dict(sections(path.read_text(encoding="utf-8"))).get("Surface map")
    if body is None:
        return ["attack-surface.md: '## Surface map' 절이 없습니다"], {}
    header, rows = table(body)
    problems, mapping = [], {}
    if header != ["Surface", "Guideline name", "Verification file"]:
        problems.append(f"attack-surface.md: Surface map 헤더가 다릅니다 ({header})")
    actual = []
    for row in rows:
        match = re.fullmatch(r"\[([a-z-]+)\]\(verification/([a-z-]+)\.md\)", row[2] if len(row) == 3 else "")
        if not match or match.group(1) != match.group(2):
            problems.append(f"attack-surface.md: 검증 파일 링크 형식 오류 {row}")
            continue
        actual.append((row[0], row[1], match.group(1)))
        mapping.setdefault(match.group(1), []).append(row[0])
    if actual != SURFACES:
        problems.append(f"attack-surface.md: 표면 지도가 기대값(19개, 순서·파일)과 다릅니다 ({actual})")
    return problems, mapping


def check_verification(path, surfaces, mapping):
    """Violations for one verification file. SURFACES: expected section titles in order."""
    name = Path(path).name
    if not Path(path).is_file():
        return [f"{name}: 파일이 없습니다"]
    text = Path(path).read_text(encoding="utf-8")
    problems = []
    if "Links verified on " not in text:
        problems.append(f"{name}: 'Links verified on' 줄이 없습니다")
    found = sections(text)
    titles = [title for title, _ in found]
    if titles != ["Decision table", *surfaces]:
        problems.append(f"{name}: 절 목록·순서 불일치 (기대 {['Decision table', *surfaces]}, 실제 {titles})")
    body = dict(found).get("Decision table")
    if body is not None:
        header, rows = table(body)
        if header != DECISION_HEADER:
            problems.append(f"{name}: 판단표 헤더가 다릅니다 ({header})")
        names = []
        for row in rows:
            match = re.fullmatch(r"\[(.+?)\]\(#(.+?)\)", row[0]) if row else None
            if not match:
                problems.append(f"{name}: 판단표 첫 셀 형식 오류 ({row[:1]})")
                continue
            names.append(match.group(1))
            if match.group(2) != slugify(match.group(1)):
                problems.append(f"{name}: 앵커 불일치 {match.group(1)} -> #{match.group(2)}")
            if len(row) != 5 or any(not cell for cell in row):
                problems.append(f"{name}: 판단표 {match.group(1)} 행에 빈 셀이 있습니다")
            for category in category_mentions(" ".join(row)):
                if category not in CATEGORIES:
                    problems.append(f"{name}: 판단표의 알 수 없는 카테고리 '{category}'")
        if names != surfaces:
            problems.append(f"{name}: 판단표 행 목록·순서 불일치 (실제 {names})")
    for title, lines in found:
        if title not in surfaces:
            continue
        labels, contents = labelled(lines)
        if labels != LABELS:
            problems.append(f"{name}: [{title}] 라벨 목록·순서 불일치 (실제 {labels})")
        for label in LABELS:
            if label in contents and not contents[label].strip():
                problems.append(f"{name}: [{title}] {label} 내용이 비어 있습니다")
        if "Absent when" not in contents.get("Present when", ""):
            problems.append(f"{name}: [{title}] Present when에 'Absent when' 문장이 없습니다")
        depth = contents.get("Depth by mode", "")
        if not all(f"{mode}:" in depth for mode in ("Quick", "Standard", "Deep")):
            problems.append(f"{name}: [{title}] Depth by mode에 Quick/Standard/Deep이 모두 필요합니다")
        sources = contents.get("Sources", "").strip()
        if sources and not (sources.startswith("None") or re.search(r"https?://", sources)):
            problems.append(f"{name}: [{title}] Sources는 링크 또는 None이어야 합니다")
        cited = {url for label, value in contents.items() if label != "Sources" for url in URL.findall(value)}
        unlisted = sorted(cited - set(URL.findall(sources)))
        if unlisted:
            problems.append(f"{name}: [{title}] 본문 링크가 Sources에 없습니다 {unlisted}")
        joined = " ".join(value for label, value in contents.items() if label != "Sources")
        for category in category_mentions(joined):
            if category not in CATEGORIES:
                problems.append(f"{name}: [{title}] 알 수 없는 카테고리 '{category} (catalog)'")
        for match in SURFACE_MENTION.finditer(joined):
            before = joined[:match.start()].rstrip()
            if not any(before.endswith(s) for s in mapping.get(match.group(1), [])):
                problems.append(f"{name}: [{title}] 교차 참조 앞에 '{match.group(1)}' 파일의 표면 이름이 없습니다 "
                                f"'...{before[-40:]} ({match.group(1)})'")
    return problems


def check_tool_catalog(path, skills_root):
    name = Path(path).name
    if not Path(path).is_file():
        return [f"{name}: 파일이 없습니다"]
    found = dict(sections(Path(path).read_text(encoding="utf-8")))
    problems = []
    for title in ("Selection criteria", "Use-time verification", "Categories", "Existing tool skills",
                  "Tools", "Tools without SARIF", "Adding or replacing a tool", "Sources"):
        if title not in found:
            problems.append(f"{name}: '## {title}' 절이 없습니다")
    header, rows = table(found.get("Categories", []))
    if header != CATEGORY_HEADER:
        problems.append(f"{name}: Categories 헤더가 다릅니다 ({header})")
    if [row[0] for row in rows] != CATEGORIES:
        problems.append(f"{name}: Categories 행이 고정 목록과 다릅니다 ({[row[0] for row in rows]})")
    header, rows = table(found.get("Existing tool skills", []))
    if header != SKILLS_HEADER:
        problems.append(f"{name}: Existing tool skills 헤더가 다릅니다 ({header})")
    for row in rows:
        if not (skills_root / row[0] / "SKILL.md").is_file():
            problems.append(f"{name}: 존재하지 않는 스킬 '{row[0]}'")
        if len(row) != 4 or any(not cell for cell in row):
            problems.append(f"{name}: Existing tool skills '{row[0]}' 행에 빈 셀이 있습니다")
    header, rows = table(found.get("Tools", []))
    if header != TOOLS_HEADER:
        problems.append(f"{name}: Tools 헤더가 다릅니다 ({header})")
    for row in rows:
        if len(row) != 8 or any(not cell for cell in row):
            problems.append(f"{name}: Tools '{row[0]}' 행의 셀이 8개가 아니거나 비어 있습니다")
            continue
        unknown = [c.strip() for c in row[1].split(",") if c.strip() not in CATEGORIES]
        if unknown:
            problems.append(f"{name}: Tools '{row[0]}'의 알 수 없는 카테고리 {unknown}")
    body_urls = {url for title, lines in found.items() if title != "Sources"
                 for url in URL.findall("\n".join(lines))}
    unlisted = sorted(body_urls - set(URL.findall("\n".join(found.get("Sources", [])))))
    if unlisted:
        problems.append(f"{name}: 본문 링크가 Sources에 없습니다 {unlisted}")
    return problems


def check_evaluation(path):
    if not Path(path).is_file():
        return ["evaluation.md: 파일이 없습니다"]
    header, rows = table(dict(sections(Path(path).read_text(encoding="utf-8"))).get("Cases", []))
    problems = []
    if header != CASE_HEADER:
        problems.append(f"evaluation.md: Cases 헤더가 다릅니다 ({header})")
    if [row[0] for row in rows] != CASE_IDS:
        problems.append(f"evaluation.md: Case 열은 {CASE_IDS} 순서여야 합니다 ({[row[0] for row in rows]})")
    for row in rows:
        if len(row) != 5 or any(not cell for cell in row):
            problems.append(f"evaluation.md: {row[0]} 행에 빈 셀이 있습니다")
        elif not re.match(r"`[a-z-]+`:", row[1]):
            problems.append(f"evaluation.md: {row[0]} Situation은 `태그`: 로 시작해야 합니다")
    return problems


def check_links(skill):
    problems = []
    for path in sorted(skill.rglob("*.md")):
        text = re.sub(r"`[^`\n]*`", "", path.read_text(encoding="utf-8"))  # 코드 안의 형식 예시는 링크가 아니다
        for target in re.findall(r"\]\(([^)\s]+)\)", text):
            if re.match(r"[a-z]+:|#", target):
                continue
            if not (path.parent / target.split("#")[0]).exists():
                problems.append(f"{path.relative_to(skill)}: 링크 대상이 없습니다 {target}")
    return problems


def check_hygiene(skill):
    problems = []
    for path in sorted(skill.rglob("*")):
        if path.is_file() and "__pycache__" not in path.parts:
            text = path.read_text(encoding="utf-8", errors="replace")
            problems.extend(f"{path.relative_to(skill)}: 금지 문자열 {item}" for item in FORBIDDEN if item in text)
    return problems


class StructureTests(unittest.TestCase):
    def test_required_files_and_invocation_flags(self):
        required = ["SKILL.md", "agents/openai.yaml", "references/attack-surface.md",
                    "references/tool-catalog.md", "references/validation.md", "references/evaluation.md",
                    *[f"references/verification/{n}.md" for n in VERIFICATION_FILES],
                    "scripts/detect_environment.py", "scripts/run_tool.py", "scripts/normalize_results.py",
                    "templates/audit-plan.md", "templates/finding.md", "templates/security-audit-report.md"]
        self.assertEqual([], [r for r in required if not (SKILL / r).is_file()])
        self.assertFalse((SKILL / "references/tools").exists())
        self.assertEqual(sorted(p.stem for p in (SKILL / "references/verification").glob("*.md")),
                         sorted(VERIFICATION_FILES))
        text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        front = text.split("---")[1]
        self.assertIn("\ndisable-model-invocation: true\n", front)
        self.assertLess(len(text.splitlines()), 500)
        policy = (SKILL / "agents/openai.yaml").read_text(encoding="utf-8")
        self.assertRegex(policy, r"(?m)^policy:\n  allow_implicit_invocation: false$")

    def test_surface_map_and_verification_files(self):
        problems, mapping = check_surface_map(SKILL)
        for stem in VERIFICATION_FILES:
            problems += check_verification(SKILL / f"references/verification/{stem}.md",
                                           mapping.get(stem, []), mapping)
        self.assertEqual([], problems, "\n".join(problems))

    def test_tool_catalog(self):
        problems = check_tool_catalog(SKILL / "references/tool-catalog.md", ROOT / "skills")
        self.assertEqual([], problems, "\n".join(problems))

    def test_validation_evaluation_and_templates(self):
        validation = (SKILL / "references/validation.md").read_text(encoding="utf-8")
        skill_text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        for word in STATUSES + EVIDENCE:
            self.assertIn(word, validation)
            self.assertIn(word, skill_text)
        problems = check_evaluation(SKILL / "references/evaluation.md")
        plan = (SKILL / "templates/audit-plan.md").read_text(encoding="utf-8")
        report = (SKILL / "templates/security-audit-report.md").read_text(encoding="utf-8")
        finding = (SKILL / "templates/finding.md").read_text(encoding="utf-8")
        problems += [f"audit-plan.md: {f}" for f in PLAN_FIELDS if f not in plan]
        problems += [f"security-audit-report.md: {f}" for f in REPORT_FIELDS + FINDING_FIELDS if f not in report]
        problems += [f"finding.md: {f}" for f in FINDING_FIELDS if f not in finding]
        self.assertEqual([], problems, "\n".join(problems))

    def test_links_and_hygiene(self):
        problems = check_links(SKILL) + check_hygiene(SKILL)
        self.assertEqual([], problems, "\n".join(problems))


class StructureCheckerTest(unittest.TestCase):
    """The checkers themselves must catch the mistakes they exist for."""

    def write(self, base, text):
        path = Path(base) / "sample.md"
        path.write_text(text, encoding="utf-8")
        return path

    def section(self, title, labels=LABELS, **override):
        values = {label: f"{label} text." for label in labels}
        values["Present when"] = "Signals. Absent when nothing is found."
        values["Depth by mode"] = "Quick: a; Standard: b; Deep: c."
        values["Sources"] = "None — general practice."
        values.update(override)
        return f"## {title}\n\n" + "\n".join(f"- **{label}:** {values[label]}" for label in labels) + "\n"

    def document(self, *sections_text, rows=None):
        rows = rows or ["| [Authentication](#authentication) | a | b | SAST (catalog) | d |"]
        return ("# Sample\n\nLinks verified on 2026-12-17.\n\n## Decision table\n\n"
                f"| {' | '.join(DECISION_HEADER)} |\n| --- | --- | --- | --- | --- |\n"
                + "\n".join(rows) + "\n\n" + "\n".join(sections_text))

    def check(self, text):
        with tempfile.TemporaryDirectory() as tmp:
            mapping = {"access-control": ["Authentication"], "input-output": ["External Input"]}
            return check_verification(self.write(tmp, text), ["Authentication"], mapping)

    def test_valid_document_passes(self):
        self.assertEqual([], self.check(self.document(self.section("Authentication"))))

    def test_detects_each_violation(self):
        swapped = [LABELS[1], LABELS[0], *LABELS[2:]]
        cases = {
            "라벨 목록·순서": self.document(self.section("Authentication", labels=swapped)),
            "알 수 없는 카테고리": self.document(self.section(
                "Authentication", **{"Automated checks": "Magic scanning (catalog) finds things."})),
            "본문 링크가 Sources에 없습니다": self.document(self.section(
                "Authentication", **{"Threats": "Spoofing: see [x](https://example.org/x)."})),
            "교차 참조": self.document(self.section(
                "Authentication", **{"Manual checks": "See Unknown Surface (input-output)."})),
            "Absent when": self.document(self.section("Authentication", **{"Present when": "Signals."})),
            "Quick/Standard/Deep": self.document(self.section("Authentication", **{"Depth by mode": "Quick: a."})),
            "판단표 행": self.document(self.section("Authentication"),
                                     rows=["| [Login](#login) | a | b | c | d |"]),
            "절 목록": self.document(self.section("Authentication"), self.section("Extra")),
        }
        for expected, text in cases.items():
            with self.subTest(expected=expected):
                self.assertTrue(any(expected in p for p in self.check(text)), self.check(text))

    def test_valid_cross_reference_and_category(self):
        text = self.document(self.section(
            "Authentication", **{"Manual checks": "See External Input (input-output).",
                                 "Automated checks": "Secret scanning (catalog) and API testing (catalog)."}))
        self.assertEqual([], self.check(text))


def make_fake_tool(directory, name):
    """Create an executable that only exists in DIRECTORY (a planted program)."""
    if os.name == "nt":
        path = Path(directory) / f"{name}.cmd"
        path.write_text("@echo planted\r\n", encoding="ascii")
    else:
        path = Path(directory) / name
        path.write_text("#!/bin/sh\necho planted\n", encoding="ascii")
        path.chmod(0o755)
    return path


class ExecutableResolutionTests(unittest.TestCase):
    """Programs in the current directory or project must never be picked up."""

    def test_find_executable_ignores_current_and_relative_entries(self):
        modules = [load_module("detect_environment"), load_module("run_tool")]
        with tempfile.TemporaryDirectory() as tmp:
            make_fake_tool(tmp, "plantedaudittool")
            previous = os.getcwd()
            os.chdir(tmp)
            try:
                for path_value in (os.environ.get("PATH", ""), "." + os.pathsep + os.environ.get("PATH", "")):
                    with mock.patch.dict(os.environ, {"PATH": path_value}):
                        for module in modules:
                            self.assertIsNone(module.find_executable("plantedaudittool"), module.__name__)
                with mock.patch.dict(os.environ, {"PATH": tmp + os.pathsep + os.environ.get("PATH", "")}):
                    for module in modules:
                        found = module.find_executable("plantedaudittool")
                        self.assertIsNotNone(found)
                        self.assertTrue(os.path.isabs(found))
            finally:
                os.chdir(previous)

    def test_run_tool_does_not_run_program_from_current_directory(self):
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as work:
            make_fake_tool(tmp, "plantedaudittool")
            proc = subprocess.run(
                [sys.executable, "-B", str(SCRIPTS / "run_tool.py"), "--work-dir", work, "--id", "p1",
                 "--", "plantedaudittool"],
                cwd=tmp, capture_output=True, text=True, encoding="utf-8", errors="replace",
                env={**os.environ, "PYTHONIOENCODING": "utf-8"}, timeout=60)
            self.assertEqual(proc.returncode, 127, proc.stderr)
            entry = json.loads((Path(work) / "manifest.jsonl").read_text(encoding="utf-8").splitlines()[0])
        self.assertEqual(entry["status"], "not_found")
        self.assertIsNone(entry["resolved"])

    @unittest.skipUnless(os.name == "nt", "Windows batch wrappers only")
    def test_windows_batch_wrapper_is_marked(self):
        with tempfile.TemporaryDirectory() as bindir, tempfile.TemporaryDirectory() as work:
            make_fake_tool(bindir, "batchaudittool")
            proc = subprocess.run(
                [sys.executable, "-B", str(SCRIPTS / "run_tool.py"), "--work-dir", work, "--id", "b1",
                 "--", "batchaudittool"],
                capture_output=True, text=True, encoding="utf-8", errors="replace",
                env={**os.environ, "PYTHONIOENCODING": "utf-8",
                     "PATH": bindir + os.pathsep + os.environ.get("PATH", "")}, timeout=60)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            entry = json.loads((Path(work) / "manifest.jsonl").read_text(encoding="utf-8").splitlines()[0])
        self.assertTrue(entry["windows_batch"])

    @unittest.skipUnless(os.name == "nt", "Windows taskkill only")
    def test_kill_tree_uses_taskkill_from_system_directory(self):
        module = load_module("run_tool")
        proc = mock.Mock(pid=4321)
        with mock.patch.object(module.subprocess, "run") as run:
            module.kill_tree(proc)
        command = run.call_args.args[0]
        self.assertTrue(os.path.isabs(command[0]), command[0])
        self.assertEqual(os.path.basename(command[0]).lower(), "taskkill.exe")
        system32 = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32")
        self.assertEqual(os.path.normcase(os.path.dirname(command[0])), os.path.normcase(system32))
        self.assertEqual(command[1:], ["/T", "/F", "/PID", "4321"])

    @unittest.skipUnless(os.name == "nt", "Windows taskkill only")
    def test_timeout_kills_grandchild_despite_planted_taskkill_in_cwd(self):
        import ctypes
        kernel32 = ctypes.windll.kernel32
        kernel32.OpenProcess.restype = ctypes.c_void_p
        kernel32.GetExitCodeProcess.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_ulong)]
        kernel32.TerminateProcess.argtypes = [ctypes.c_void_p, ctypes.c_uint]
        kernel32.CloseHandle.argtypes = [ctypes.c_void_p]

        def alive(pid):
            handle = kernel32.OpenProcess(0x1000 | 0x0001, False, pid)  # QUERY_LIMITED_INFORMATION | TERMINATE
            if not handle:
                return False
            try:
                code = ctypes.c_ulong()
                return bool(kernel32.GetExitCodeProcess(handle, ctypes.byref(code))) and code.value == 259
            finally:
                kernel32.CloseHandle(handle)

        def terminate(pid):
            handle = kernel32.OpenProcess(0x0001, False, pid)
            if handle:
                kernel32.TerminateProcess(handle, 1)
                kernel32.CloseHandle(handle)

        parent = ("import subprocess, sys, time; "
                  "p = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)']); "
                  "open(sys.argv[1], 'w').write(str(p.pid)); time.sleep(60)")
        hostname = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "hostname.exe"
        with tempfile.TemporaryDirectory() as planted, tempfile.TemporaryDirectory() as work:
            shutil.copy(hostname, Path(planted) / "taskkill.exe")  # harmless stand-in that kills nothing
            pid_file = Path(work) / "grandchild.pid"
            env = {k: v for k, v in os.environ.items() if k.lower() != "nodefaultcurrentdirectoryinexepath"}
            proc = subprocess.run(
                [sys.executable, "-B", str(SCRIPTS / "run_tool.py"), "--work-dir", work, "--id", "g1",
                 "--timeout", "3", "--", sys.executable, "-c", parent, str(pid_file)],
                cwd=planted, capture_output=True, text=True, encoding="utf-8", errors="replace",
                env=env, timeout=60)
            grandchild = int(pid_file.read_text()) if pid_file.exists() else 0
            try:
                self.assertEqual(proc.returncode, 124, proc.stderr)
                self.assertTrue(grandchild, "grandchild was not started")
                for _ in range(20):
                    if not alive(grandchild):
                        break
                    time.sleep(0.1)
                self.assertFalse(alive(grandchild), "grandchild survived the timeout kill")
            finally:
                if grandchild:
                    terminate(grandchild)

    def test_no_git_option_skips_git(self):
        with tempfile.TemporaryDirectory() as tmp:
            touch(tmp, "app.py")
            data = json.loads(run_script("detect_environment", tmp, "--no-tools", "--no-git").stdout)
        self.assertEqual(data["git"], {"available": False, "skipped": True})

    @unittest.skipUnless(os.name == "nt", "Windows junctions only")
    def test_junction_outside_project_is_not_followed(self):
        import _winapi
        with tempfile.TemporaryDirectory() as project, tempfile.TemporaryDirectory() as outside:
            touch(outside, "outside.py")
            touch(project, "inside.js")
            _winapi.CreateJunction(outside, str(Path(project) / "link"))
            data = json.loads(run_script("detect_environment", project, "--no-tools", "--no-git").stdout)
            os.rmdir(Path(project) / "link")
        self.assertEqual(data["skipped_outside_links"], ["link"])
        self.assertEqual(data["languages"], {"JavaScript": 1})


if __name__ == "__main__":
    unittest.main()
