from pathlib import Path
import re
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/application-optimization"

EXPECTED = {
    "execution.md": ["Asynchronous Processing", "Non-blocking I/O", "Parallel Processing", "Coroutine",
                     "Virtual Thread", "Pipeline Processing", "Background Processing",
                     "Event-driven Processing", "Task Scheduling", "Speculative Execution"],
    "workload.md": ["Lazy Evaluation", "Early Exit", "Short-circuit Evaluation", "Pruning",
                    "Incremental Processing", "Delta Processing", "Dirty Checking",
                    "Selective Processing", "Algorithm and Data Structure Selection"],
    "redundancy.md": ["Caching", "Memoization", "Deduplication", "Singleflight", "Request Coalescing",
                      "Precomputation", "Result Reuse", "Idempotency-based Duplicate Prevention"],
    "data-processing.md": ["Batching", "Bulk Processing", "Streaming", "Chunking", "Pagination",
                           "Prefetching", "Projection", "Data Partitioning", "Compression"],
    "resource.md": ["Thread Pooling", "Connection Pooling", "Buffer Pooling", "Resource Reuse",
                    "Lazy Initialization", "Preallocation", "Zero-copy", "Resource Lifecycle Management",
                    "Lock Granularity", "Lock Striping"],
    "load-control.md": ["Backpressure", "Rate Limiting", "Bulkhead", "Load Balancing", "Adaptive Concurrency",
                        "Bounded Queue", "Load Shedding", "Debouncing", "Throttling"],
    "communication.md": ["Connection Reuse", "Multiplexing", "Buffered I/O", "I/O Pipelining",
                         "Data Locality", "Payload Reduction", "Serialization Optimization",
                         "Round-trip Reduction"],
}
TABLE_HEADER = ["Technique", "Signals", "Preconditions", "Avoid when", "Try first"]
LABELS = ["Concept", "Inefficiency", "Signals", "Preconditions", "Use when", "Avoid when",
          "Expected effect", "Cost and complexity", "Consistency and concurrency risks",
          "Failure modes", "Alternatives", "Implementation", "Stack lookup", "Verification", "Sources"]
CASE_HEADER = ["Case", "Situation", "Input", "Expected level", "Expected decision", "Must not"]
CASE_TAGS = ["needs-optimization", "already-optimized", "optimization-degrades", "correctness-risk",
             "scale-dependent", "runtime-provided", "plan-unmeasurable", "negative-control"]
DECISIONS = {"APPLY", "DEFER", "REJECT", "NOT_APPLICABLE"}
URL = re.compile(r"\]\((https?://[^)\s]+)\)")
AREA_MENTION = re.compile(r"\((execution|workload|redundancy|data-processing|resource|load-control|communication)\)")
FORBIDDEN = ["PLAN.md", "LOG.md", ".agent/", "docs/agent/", "harness-opt", "C:\\Users", "/c/Users", "/home/"]


def slugify(title):
    return re.sub(r"[^a-z0-9 \-]", "", title.lower()).replace(" ", "-")


def cells(line):
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def sections(text):
    """Return (title, body lines) for each level-2 heading, ignoring fenced code."""
    result, fenced = [], False
    for line in text.splitlines():
        if line.startswith("```"):
            fenced = not fenced
        if not fenced and line.startswith("## "):
            result.append((line[3:].strip(), []))
        elif result:
            result[-1][1].append(line)
    return result


def table_rows(body):
    rows = [line for line in body if line.lstrip().startswith("|")]
    if len(rows) < 2:
        return None, []
    return cells(rows[0]), [cells(row) for row in rows[2:]]


def check_reference(path, expected):
    """Return a list of violations for one reference file."""
    name = Path(path).name
    if not Path(path).is_file():
        return [f"{name}: 파일이 없습니다"]
    text = Path(path).read_text(encoding="utf-8")
    problems = []
    found = sections(text)
    titles = [title for title, _ in found]
    others = [title for title in titles if title != "Decision table" and title not in expected]
    if others:
        problems.append(f"{name}: 허용되지 않은 절 {others}")
    if titles.count("Decision table") != 1:
        problems.append(f"{name}: '## Decision table' 절이 정확히 하나 필요합니다")
    technique_titles = [title for title in titles if title in expected]
    if technique_titles != expected:
        missing = [t for t in expected if t not in technique_titles]
        problems.append(f"{name}: 기술 절 목록·순서 불일치 (누락 {missing}, 실제 {technique_titles})")
    body = dict(found).get("Decision table")
    if body is not None:
        header, rows = table_rows(body)
        if header != TABLE_HEADER:
            problems.append(f"{name}: 판단표 헤더가 {TABLE_HEADER}가 아닙니다 ({header})")
        names = []
        for row in rows:
            match = re.fullmatch(r"\[(.+?)\]\(#(.+?)\)", row[0]) if row else None
            if not match:
                problems.append(f"{name}: 판단표 첫 셀이 [기술](#slug) 형식이 아닙니다 ({row[:1]})")
                continue
            names.append(match.group(1))
            if match.group(2) != slugify(match.group(1)):
                problems.append(f"{name}: 앵커 불일치 {match.group(1)} -> #{match.group(2)} "
                                f"(기대 #{slugify(match.group(1))})")
            if len(row) != 5 or any(not cell for cell in row):
                problems.append(f"{name}: 판단표 {match.group(1)} 행에 비었거나 부족한 셀이 있습니다")
        if names != expected:
            problems.append(f"{name}: 판단표 행 순서·목록 불일치 (실제 {names})")
    for title, lines in found:
        if title not in expected:
            continue
        labels, contents = [], {}
        for line in lines:
            match = re.match(r"- \*\*([^*]+):\*\*\s*(.*)", line)
            if match:
                labels.append(match.group(1))
                contents[match.group(1)] = match.group(2)
                current = match.group(1)
            elif labels and line.strip() and not line.startswith("#"):
                contents[current] += " " + line.strip()
        if labels != LABELS:
            problems.append(f"{name}: [{title}] 라벨 목록·순서 불일치 (실제 {labels})")
        for label in LABELS:
            if label in contents and not contents[label].strip():
                problems.append(f"{name}: [{title}] {label} 내용이 비어 있습니다")
        sources = contents.get("Sources", "").strip()
        if sources and not (sources.startswith("None") or re.search(r"https?://", sources)):
            problems.append(f"{name}: [{title}] Sources는 링크 또는 None이어야 합니다")
        cited = {url for label, value in contents.items() if label != "Sources" for url in URL.findall(value)}
        unlisted = sorted(cited - set(URL.findall(sources)))
        if unlisted:
            problems.append(f"{name}: [{title}] 본문 링크가 Sources에 없습니다 {unlisted}")
    return problems


def check_cross_references(path):
    """`Technique (area)` mentions must name a technique that exists in that area file."""
    if not Path(path).is_file():
        return []
    problems = []
    text = Path(path).read_text(encoding="utf-8")
    for match in AREA_MENTION.finditer(text):
        before = text[:match.start()].rstrip()
        names = EXPECTED[match.group(1) + ".md"]
        if not any(before.endswith(n) for n in names):
            snippet = before[-40:].split("\n")[-1]
            problems.append(f"{Path(path).name}: 영역 참조 앞에 그 영역의 기술 이름이 없습니다 '...{snippet} ({match.group(1)})'")
    return problems


def check_links(skill):
    problems = []
    files = [skill / "SKILL.md", *sorted((skill / "references").glob("*.md"))]
    for path in files:
        if not path.is_file():
            problems.append(f"{path.name}: 파일이 없습니다")
            continue
        for target in re.findall(r"\]\(([^)\s]+)\)", path.read_text(encoding="utf-8")):
            if re.match(r"[a-z]+:|#", target):
                continue
            if not (path.parent / target.split("#")[0]).exists():
                problems.append(f"{path.name}: 링크 대상이 없습니다 {target}")
    for required in ("verification.md", "evaluation.md"):
        if not (skill / "references" / required).is_file():
            problems.append(f"references/{required}: 파일이 없습니다")
    return problems


def check_evaluation(path):
    if not Path(path).is_file():
        return ["evaluation.md: 파일이 없습니다"]
    cases = dict(sections(Path(path).read_text(encoding="utf-8"))).get("Cases")
    if cases is None:
        return ["evaluation.md: '## Cases' 절이 없습니다"]
    header, rows = table_rows(cases)
    problems = []
    if header != CASE_HEADER:
        problems.append(f"evaluation.md: Cases 헤더가 {CASE_HEADER}가 아닙니다 ({header})")
    ids = [row[0] for row in rows]
    if sorted(ids) != sorted(f"E{n}" for n in range(1, 9)):
        problems.append(f"evaluation.md: Case 열은 E1~E8이 한 번씩이어야 합니다 ({ids})")
    for row, tag in zip(rows, CASE_TAGS):
        if len(row) != 6:
            problems.append(f"evaluation.md: {row[0]} 행의 셀 수가 6이 아닙니다")
            continue
        if tag not in row[1]:
            problems.append(f"evaluation.md: {row[0]} Situation에 '{tag}' 태그가 필요합니다")
        if not re.match(r"R[012]\b", row[3]):
            problems.append(f"evaluation.md: {row[0]} Expected level은 R0/R1/R2로 시작해야 합니다")
        values = [value for value in re.split(r"[,/\s]+", row[4]) if value]
        if not values or not set(values) <= DECISIONS:
            problems.append(f"evaluation.md: {row[0]} Expected decision 값이 올바르지 않습니다 ({row[4]})")
    return problems


def check_hygiene(skill):
    problems = []
    for path in sorted(skill.rglob("*")):
        if path.is_file():
            text = path.read_text(encoding="utf-8", errors="replace")
            problems.extend(f"{path.relative_to(skill)}: 금지 문자열 {item}" for item in FORBIDDEN if item in text)
    return problems


def check_skill(skill):
    problems = []
    for filename, expected in EXPECTED.items():
        problems.extend(check_reference(skill / "references" / filename, expected))
        problems.extend(check_cross_references(skill / "references" / filename))
    problems.extend(check_links(skill))
    problems.extend(check_evaluation(skill / "references/evaluation.md"))
    problems.extend(check_hygiene(skill))
    return problems


def good_reference(names, mutate=None):
    rows = "\n".join(f"| [{n}](#{slugify(n)}) | s | p | a | t |" for n in names)
    text = f"# Title\n\n## Decision table\n\n| {' | '.join(TABLE_HEADER)} |\n|---|---|---|---|---|\n{rows}\n"
    for n in names:
        text += f"\n## {n}\n\n" + "\n".join(
            f"- **{label}:** " + ("None" if label == "Sources" else "text") for label in LABELS) + "\n"
    return mutate(text) if mutate else text


class StructureCheckerTest(unittest.TestCase):
    names = ["Caching", "Memoization"]

    def run_check(self, text):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "x.md"
            path.write_text(text, encoding="utf-8")
            return check_reference(path, self.names)

    def assertViolation(self, text, fragment):
        problems = self.run_check(text)
        self.assertTrue(any(fragment in problem for problem in problems), problems)

    def test_valid_reference_has_no_violations(self):
        self.assertEqual([], self.run_check(good_reference(self.names)))

    def test_missing_label(self):
        self.assertViolation(good_reference(self.names, lambda t: t.replace("- **Failure modes:** text\n", "", 1)),
                             "라벨 목록·순서 불일치")

    def test_label_order(self):
        def swap(text):
            return text.replace("- **Concept:** text\n- **Inefficiency:** text\n",
                                "- **Inefficiency:** text\n- **Concept:** text\n", 1)
        self.assertViolation(good_reference(self.names, swap), "라벨 목록·순서 불일치")

    def test_anchor_mismatch(self):
        self.assertViolation(good_reference(self.names, lambda t: t.replace("(#caching)", "(#cache)")), "앵커 불일치")

    def test_empty_cell(self):
        self.assertViolation(good_reference(self.names, lambda t: t.replace("| s | p | a | t |", "| s |  | a | t |", 1)),
                             "비었거나 부족한 셀")

    def test_empty_label_content(self):
        self.assertViolation(good_reference(self.names, lambda t: t.replace("- **Concept:** text", "- **Concept:**", 1)),
                             "Concept 내용이 비어")

    def test_section_order_and_extra_section(self):
        self.assertViolation(good_reference(self.names[::-1]), "기술 절 목록·순서 불일치")
        self.assertViolation(good_reference(self.names, lambda t: t + "\n## Extra\n"), "허용되지 않은 절")

    def test_sources_rule(self):
        self.assertViolation(good_reference(self.names, lambda t: t.replace("**Sources:** None", "**Sources:** nothing", 1)),
                             "Sources")

    def test_body_link_must_be_listed_in_sources(self):
        def cite(text):
            return text.replace("- **Avoid when:** text", "- **Avoid when:** text ([doc](https://example.org/a))", 1)
        self.assertViolation(good_reference(self.names, cite), "본문 링크가 Sources에 없습니다")

        def cite_and_list(text):
            return cite(text).replace("- **Sources:** None", "- **Sources:** [doc](https://example.org/a) — supports: x", 1)
        self.assertEqual([], self.run_check(good_reference(self.names, cite_and_list)))

    def test_cross_reference_names(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "x.md"
            path.write_text("Use Batching (data-processing) or Streaming (data-processing).", encoding="utf-8")
            self.assertEqual([], check_cross_references(path))
            path.write_text("Fewer queries (data-processing) help.", encoding="utf-8")
            self.assertTrue(check_cross_references(path))
            path.write_text("Batching (resource) is wrong.", encoding="utf-8")
            self.assertTrue(check_cross_references(path))

    def test_slug_examples(self):
        self.assertEqual("non-blocking-io", slugify("Non-blocking I/O"))
        self.assertEqual("io-pipelining", slugify("I/O Pipelining"))

    def test_expected_total(self):
        self.assertEqual(63, sum(len(names) for names in EXPECTED.values()))


class ApplicationOptimizationSkillTest(unittest.TestCase):
    def test_skill_structure(self):
        problems = check_skill(SKILL)
        self.assertEqual([], problems, "application-optimization 구조 위반:\n" + "\n".join(problems))


if __name__ == "__main__":
    unittest.main()
