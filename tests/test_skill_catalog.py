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


if __name__ == '__main__':
    unittest.main()
