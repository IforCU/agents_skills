import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('catalog', ROOT / 'agent-routing/experimental/catalog.py')
catalog = importlib.util.module_from_spec(spec)
spec.loader.exec_module(catalog)

DESCRIPTION_MAX = 400
DESCRIPTION_TOTAL_BASELINE = 9400
TEMPLATE_TOTAL_BASELINE = 5569
REVIEWER_PROMPT_MAX = 2200  # 호출할 때만 읽는 지시문이라 상시 템플릿 합계와 따로 제한한다
BASELINE_REASON = ('2026-12-15 OPT-013 승인: description 개별 400자 이하, 합계·템플릿은 기준값 +10% 이내; '
                   '2026-12-17 application-optimization 상위 지침 절 추가 승인(템플릿 기준값 4209→4744); '
                   '2026-12-21 독립 검토와 방향 점검 절 추가 승인(템플릿 기준값 4744→5569); '
                   '2026-12-31 art-assets 추가 승인(설명 합계 기준값 9137→9400)')


def budget_violations(result):
    violations = []
    chars = result['description_chars']
    for name, length in chars['per_skill'].items():
        if length > DESCRIPTION_MAX:
            violations.append(f'{name}: description {length}자 > {DESCRIPTION_MAX}자. 설명을 줄이세요')
    limit = DESCRIPTION_TOTAL_BASELINE * 11 // 10
    if chars['total'] > limit:
        violations.append(f"description 합계 {chars['total']}자 > 상한 {limit}자(기준 {DESCRIPTION_TOTAL_BASELINE}자 +10%). "
                          '기존 설명을 줄이거나, 증가가 필요하면 DESCRIPTION_TOTAL_BASELINE과 BASELINE_REASON을 함께 갱신하세요')
    limit = TEMPLATE_TOTAL_BASELINE * 11 // 10
    if result['templates']['total'] > limit:
        violations.append(f"템플릿 합계 {result['templates']['total']}자 > 상한 {limit}자(기준 {TEMPLATE_TOTAL_BASELINE}자 +10%). "
                          '기존 템플릿을 줄이거나, 증가가 필요하면 TEMPLATE_TOTAL_BASELINE과 BASELINE_REASON을 함께 갱신하세요')
    for item in result['missing_references']:
        violations.append(f"{item['skill']}: 존재하지 않는 스킬 참조 '{item['reference']}'")
    return violations


def write_skill(base, name, description):
    directory = Path(base) / name
    directory.mkdir(parents=True)
    (directory / 'SKILL.md').write_text(f'---\nname: {name}\ndescription: {description}\n---\nBody', encoding='utf-8')


class CatalogTests(unittest.TestCase):
    def test_repository_and_boundaries(self):
        skills = catalog.discover(ROOT / 'skills')
        self.assertEqual({p.parent.name for p in (ROOT / 'skills').glob('*/SKILL.md')},
                         {s['name'] for s in skills})
        def names(**kwargs):
            return {s['name'] for s in catalog.filter_skills(skills, **kwargs)}
        self.assertEqual({'presentation-design'}, names(purpose=['design'], target=['slides']))
        self.assertEqual({'scrapy'}, names(purpose=['collect'], target=['static-web']))
        self.assertEqual({'playwright', 'selenium'}, names(target=['browser-ui']))
        self.assertEqual({'context-init'}, names(purpose=['initialize'], target=['project-context']))
        self.assertEqual({'sync'}, names(purpose=['status']))
        self.assertEqual(set(), names(target=['unrelated']))
        self.assertEqual({'marp', 'pandoc'}, names(target=['markdown-slides', 'document'], purpose=['convert']))

    def test_untagged_and_default_role(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp) / 'new-skill'
            directory.mkdir()
            (directory / 'SKILL.md').write_text('---\nname: new-skill\ndescription: "New"\n---\nBody', encoding='utf-8')
            skills = catalog.discover(tmp)
            self.assertEqual(1, len(catalog.filter_skills(skills, untagged=True)))
            self.assertEqual(1, len(catalog.filter_skills(skills, role=['conditional'])))
            self.assertEqual([], catalog.filter_skills(skills, role=['mandatory']))

    def test_invalid_frontmatter_and_routing(self):
        for front in ('name: wrong\ndescription: test', 'name: skill\nname: skill\ndescription: test',
                      'name: skill\ndescription: test\nmetadata:\n  routing: "role=unknown"',
                      'name: skill\ndescription: test\nmetadata:\n  routing: "target=x; target=y"'):
            with self.subTest(front=front), tempfile.TemporaryDirectory() as tmp:
                directory = Path(tmp) / 'skill'
                directory.mkdir()
                (directory / 'SKILL.md').write_text(f'---\n{front}\n---\n', encoding='utf-8')
                with self.assertRaises(ValueError):
                    catalog.discover(tmp)

    def test_cli(self):
        result = subprocess.run([sys.executable, '-B', str(ROOT / 'agent-routing/experimental/catalog.py'),
                                 str(ROOT / 'skills'), '--target', 'static-web'],
                                capture_output=True, text=True, encoding='utf-8', check=True)
        self.assertEqual(['scrapy'], [s['name'] for s in json.loads(result.stdout)])


class BudgetTests(unittest.TestCase):
    def test_repository_budget(self):
        result = catalog.budget(catalog.discover(ROOT / 'skills'), ROOT / 'agent-routing')
        violations = budget_violations(result)
        self.assertEqual([], violations, '\n'.join(violations))
        self.assertTrue(BASELINE_REASON.strip())
        prompts = {p.name: len(p.read_text(encoding='utf-8')) for p in (ROOT / 'agent-routing/reviewers').glob('*.md')}
        self.assertEqual({'independent-reviewer.md', 'direction-checker.md'}, set(prompts))
        self.assertEqual({}, {name: size for name, size in prompts.items() if size > REVIEWER_PROMPT_MAX})

    def test_budget_boundaries(self):
        self.assertEqual(['k6', 'jmeter'], catalog.references('use k6 or jmeter.'))
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            write_skill(base / 'len', 'skill-a', 'a' * 400)
            write_skill(base / 'len', 'skill-b', 'b' * 401)
            skills = catalog.discover(base / 'len')
            templates = base / 'templates'
            templates.mkdir()
            (templates / '가나다.md').write_text('가나다', encoding='utf-8')
            (templates / 'abcd.md').write_text('abcd', encoding='utf-8')
            (templates / 'ignore.txt').write_text('z' * 100, encoding='utf-8')
            (templates / 'sub').mkdir()
            (templates / 'sub' / 'nested.md').write_text('z' * 100, encoding='utf-8')
            result = catalog.budget(skills, templates)
            self.assertEqual({'skill-a': 400, 'skill-b': 401}, result['description_chars']['per_skill'])
            self.assertEqual(['skill-b: description 401자 > 400자. 설명을 줄이세요'], budget_violations(result))
            self.assertEqual({'total': 7, 'files': {'abcd.md': 4, '가나다.md': 3}}, result['templates'])

            result['description_chars']['total'] = 9400 * 11 // 10 + 1
            self.assertTrue(any(v.startswith('description 합계 10341자 > 상한 10340자') for v in budget_violations(result)))
            result['templates']['total'] = 5569 * 11 // 10 + 1
            self.assertTrue(any(v.startswith('템플릿 합계 6126자 > 상한 6125자') for v in budget_violations(result)))

            refs = base / 'refs'
            write_skill(refs, 'a', 'plain')
            write_skill(refs, 'ref-ghost', 'For x, use ghost-skill.')
            write_skill(refs, 'ref-mixed', 'use a or zzz.')
            write_skill(refs, 'ref-none', 'use for testing now')
            write_skill(refs, 'ref-capital', 'Use a.')
            result = catalog.budget(catalog.discover(refs), templates)
            self.assertEqual({'ref-ghost': ['ghost-skill'], 'ref-mixed': ['a', 'zzz']}, result['references'])
            self.assertEqual([{'skill': 'ref-ghost', 'reference': 'ghost-skill'},
                              {'skill': 'ref-mixed', 'reference': 'zzz'}], result['missing_references'])
            self.assertEqual(["ref-ghost: 존재하지 않는 스킬 참조 'ghost-skill'",
                              "ref-mixed: 존재하지 않는 스킬 참조 'zzz'"], budget_violations(result))

    def test_cli_budget(self):
        cli = str(ROOT / 'agent-routing/experimental/catalog.py')
        result = subprocess.run([sys.executable, '-B', cli, str(ROOT / 'skills'), '--budget'],
                                capture_output=True, text=True, encoding='utf-8', check=True)
        expected = catalog.budget(catalog.discover(ROOT / 'skills'), ROOT / 'agent-routing')
        self.assertEqual(expected, json.loads(result.stdout))
        bad = subprocess.run([sys.executable, '-B', cli, str(ROOT / 'skills'), '--budget', '--target', 'x'],
                             capture_output=True, text=True, encoding='utf-8')
        self.assertNotEqual(0, bad.returncode)


if __name__ == '__main__':
    unittest.main()
