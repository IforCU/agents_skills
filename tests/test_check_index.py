import contextlib
import hashlib
import importlib.util
import io
import json
import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'skills/index/scripts/check_index.py'
BOOTSTRAP = ROOT / 'skills/context-init/references/bootstrap.md'
spec = importlib.util.spec_from_file_location('check_index', SCRIPT)
check_index = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check_index)

BASE = 1_800_000_000  # 파일 시각과 커밋 시각의 기준. 실제 시계와 무관하게 순서를 정한다
INDEX = '''schema_version: 3
coverage: partial
common: {{}}
domains:
  auth:
    description: 로그인 "인증" # 설명
    document: docs/agent/domains/auth.md
    source_paths: [src/auth]
    status: verified
    checked_revision: {revision}
    checked_at: null
'''


class Fixture:
    def __init__(self, base, git=True, ignore_docs=False):
        self.root = Path(base)
        self.use_git = git
        if git:
            self.git('init', '-q')
        if ignore_docs:
            self.write('.gitignore', '/.agent/\n/docs/agent/\n', 0)
        self.write('src/auth/login.py', 'v1\n', 0)
        self.write('docs/agent/domains/auth.md', '# auth\n', 10)
        self.index()

    def git(self, *args, at=0):
        stamp = f'{BASE + at} +0000'
        env = dict(os.environ, GIT_AUTHOR_DATE=stamp, GIT_COMMITTER_DATE=stamp, GIT_CONFIG_GLOBAL=os.devnull,
                   GIT_CONFIG_NOSYSTEM='1')
        return subprocess.run(['git', '-C', str(self.root), '-c', 'user.name=t', '-c', 'user.email=t@example.invalid',
                               '-c', 'core.autocrlf=false', *args], env=env, capture_output=True, text=True,
                              encoding='utf-8', check=True).stdout.strip()

    def commit(self, at):
        self.git('add', '-A', at=at)
        self.git('commit', '-q', '-m', 'c', at=at)
        return self.git('rev-parse', '--short', 'HEAD')

    def write(self, path, text, at):
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding='utf-8')
        os.utime(target, (BASE + at, BASE + at))

    def index(self, revision='null', text=INDEX, at=10):
        self.write('.agent/index.yaml', text.format(revision=revision), at)

    def report(self):
        return check_index.check(self.root)

    def record(self):
        return self.report()['records'][0]


class CheckIndexTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)

    def test_ignored_documents_compare_modification_time(self):
        f = Fixture(self.base, ignore_docs=True)
        f.index(f.commit(20))  # 문서를 쓴 뒤 커밋해도 뒤처진 것으로 보지 않는다
        self.assertEqual([], f.record()['changed'])
        self.assertFalse(f.report()['needs_review'])
        f.write('src/auth/token.py', 'new\n', 30)  # 다른 PC의 커밋을 받은 경우와 같다
        f.commit(25)
        self.assertEqual(['src/auth/token.py'], f.record()['changed'])
        self.assertEqual(1, f.record()['changed_since_revision'])

    def test_committed_documents_compare_commits(self):
        f = Fixture(self.base)
        f.commit(20)
        self.assertEqual([], f.record()['changed'])
        os.utime(f.root / 'src/auth/login.py', (BASE + 999, BASE + 999))  # 새로 복제해 시각만 바뀐 경우
        self.assertEqual([], f.record()['changed'])
        f.write('src/auth/login.py', 'v2\n', 5)
        self.assertEqual(['src/auth/login.py'], f.record()['changed'])  # 미커밋 변경
        f.commit(30)
        self.assertEqual(['src/auth/login.py'], f.record()['changed'])
        f.write('src/auth/login.py', 'v1\n', 40)
        f.commit(40)
        self.assertEqual([], f.record()['changed'])  # 내용이 되돌아왔다
        f.write('src/auth/keep.py', '', 45)
        f.write('docs/agent/domains/auth.md', '# auth v2\n', 46)
        f.commit(50)
        self.assertEqual([], f.record()['changed'])
        (f.root / 'src/auth/login.py').unlink()
        self.assertEqual(['src/auth/login.py'], f.record()['changed'])
        f.commit(60)
        self.assertEqual(['src/auth/login.py'], f.record()['changed'])  # 커밋된 삭제

    def test_deleted_file_still_mentioned_by_ignored_document(self):
        f = Fixture(self.base, ignore_docs=True)
        f.write('src/auth/keep.py', '', 0)
        f.write('src/auth/quiet.py', '', 0)
        f.write('docs/agent/domains/auth.md', '`src/auth/login.py`가 로그인을 처리한다\n', 10)
        f.index(f.commit(20))
        (f.root / 'src/auth/login.py').unlink()
        (f.root / 'src/auth/quiet.py').unlink()
        f.commit(30)
        self.assertEqual(['src/auth/login.py'], f.record()['changed'])
        f.write('docs/agent/domains/auth.md', '로그인은 keep.py가 처리한다\n', 40)
        self.assertEqual([], f.record()['changed'])

    def test_document_updated_with_code_before_commit(self):
        f = Fixture(self.base)
        f.commit(20)
        f.write('src/auth/login.py', 'v2\n', 30)
        f.write('docs/agent/domains/auth.md', '# auth v2\n', 40)
        self.assertEqual([], f.record()['changed'])
        f.commit(50)
        self.assertEqual([], f.record()['changed'])

    def test_revision_state(self):
        f = Fixture(self.base)
        self.assertEqual('ok', f.record()['revision'])  # 커밋이 없으면 비워 둘 수 있다
        head = f.commit(20)
        for value, expected in (('null', 'missing'), ('deadbee', 'invalid'), ('"--all"', 'invalid'), (head, 'ok')):
            with self.subTest(value=value):
                f.index(value)
                self.assertEqual(expected, f.record()['revision'])
                self.assertFalse(f.record()['needs_review'])

    def test_missing_document_and_source(self):
        f = Fixture(self.base)
        (f.root / 'docs/agent/domains/auth.md').unlink()
        (f.root / 'src/auth/login.py').unlink()
        (f.root / 'src/auth').rmdir()
        record = f.record()
        self.assertTrue(record['document_missing'])
        self.assertEqual(['src/auth'], record['missing_paths'])
        self.assertTrue(record['needs_review'])

    def test_unregistered_code(self):
        f = Fixture(self.base, git=False)
        f.write('src/pay/old.py', '', 0)
        f.write('node_modules/x/index.js', '', 99)
        f.write('notes.txt', '', 99)
        loose = f.report()['unregistered']
        self.assertEqual((1, []), (loose['total'], loose['recent']))
        self.assertFalse(f.report()['needs_review'])
        f.write('src/pay/new.py', '', 99)
        f.write('gen/skip.py', '', 99)
        f.write('src/made/skip.py', '', 99)
        f.write('.agent/config.yaml', "context:\n  exclude:\n    - gen # 생성물\n    - 'src/made'\n  other: 1\n", 0)
        self.assertEqual(['src/pay/new.py'], f.report()['unregistered']['recent'])
        f.write('.agent/config.yaml', "context:\n  exclude: [gen, '*.key', src/made/]\n", 0)
        report = f.report()
        self.assertEqual(['src/pay/new.py'], report['unregistered']['recent'])
        self.assertEqual([{'path': 'src/pay', 'files': 2}], report['unregistered']['folders'])
        self.assertTrue(report['needs_review'])

    def test_managed_documents_are_not_code_changes(self):
        f = Fixture(self.base, git=False)
        f.index(text=INDEX.replace('[src/auth]', '[src/auth, PLAN.md, WORK.md, docs/agent]'))
        f.write('.agent/config.yaml', 'paths:\n  plan: WORK.md # 재사용\n', 0)
        for path in ('PLAN.md', 'WORK.md', 'docs/agent/domains/auth.md'):
            f.write(path, 'x', 99)
        f.write('docs/agent/domains/auth.md', 'x', 50)
        self.assertEqual([], f.record()['changed'])

    def test_ignored_source_folder_is_still_checked(self):
        f = Fixture(self.base, ignore_docs=True)
        f.write('.gitignore', '/.agent/\n/docs/agent/\n/local/\n', 0)
        f.write('local/tool.py', '', 99)
        f.index(text=INDEX.replace('src/auth', 'local'))
        f.commit(20)
        self.assertEqual(['local/tool.py'], f.record()['changed'])

    def test_registered_folder_overrides_exclusion(self):
        f = Fixture(self.base, git=False)
        f.write('.agent/config.yaml', "context:\n  exclude: [legacy/app, 'legacy/app/core/gen']\n", 0)
        for folder in ('vendor/mylib', 'build', 'legacy/app/core'):
            f.write(f'{folder}/sub/a.py', '', 99)
            f.write(f'{folder}/node_modules/x.js', '', 99)
        f.write('legacy/app/core/gen/b.py', '', 99)
        for folder in ('vendor/mylib', 'build'):
            with self.subTest(folder=folder):
                f.index(text=INDEX.replace('src/auth', folder))
                self.assertEqual([f'{folder}/sub/a.py'], f.record()['changed'])
        f.index(text=INDEX.replace('src/auth', 'legacy/app/core'))
        self.assertIn('legacy/app/core/sub/a.py', f.record()['changed'])
        self.assertNotIn('legacy/app/core/node_modules/x.js', f.record()['changed'])
        self.assertNotIn('legacy/app/core/gen/b.py', f.record()['changed'])
        f.index(text=INDEX.replace('src/auth', '.'))
        self.assertEqual([], f.record()['changed'])

    def test_index_forms(self):
        text = '''\ufeff# 주석
schema_version: 3
common:
    backend:
        description: >
            여러 줄: 설명
            - 목록처럼 보이는 줄
        keywords: ["a, b", 'c']
        source_paths:
        - "api/한글 폴더" # 주석
        - api/x#y.py
        document: 'docs/a.md'
        checked_revision: 1234567
domains:
    ui:
        source_paths: [
          web/src,
          "web, etc",
        ]
        document: null
'''
        records = check_index.parse_index(text)
        self.assertEqual({'source_paths': ['api/한글 폴더', 'api/x#y.py'], 'document': 'docs/a.md',
                          'checked_revision': '1234567'}, records['common']['backend'])
        self.assertEqual({'source_paths': ['web/src', 'web, etc'], 'document': None}, records['domains']['ui'])

    def test_unknown_forms_are_refused(self):
        head = 'schema_version: 3\ncommon: {}\n'
        self.assertEqual({'a': {'document': 'x'}},
                         check_index.parse_index(head + '"domains":\n  a:\n    document: x\n')['domains'])
        for text in ('domains: {a: {document: x}}\n', 'domains:\n  a: {document: x}\n', 'domains:\n\ta:\n',
                     'domains:\n  a:\n    source_paths: [x, [y]]\n', 'domains:\n  a:\n    source_paths: [x\n',
                     'domains:\n  a:\n    document: *ref\n', 'domains:\n  - a\n', 'domains:\n- id: a\n',
                     'domains:\n  a:\n    document: [x]\n', 'domain:\n  a:\n    document: x\n', 'domains :\n  a:\n',
                     '<<<<<<< HEAD\ndomains:\n  a:\n    document: x\n', 'domains:\n  a:\n=======\n    document: x\n',
                     'domains: {}\ndomains: {}\n', '',
                     'domains:\n  a:\n    document: x\n  a:\n    document: y\n'):
            with self.subTest(text=text), self.assertRaises(check_index.CheckError):
                check_index.parse_index(head + text)
        for text in ('', '{"common": {}, "domains": {}}', '  common: {}\n  domains: {}\n', 'domains: {}\n'):
            with self.subTest(text=text), self.assertRaises(check_index.CheckError):
                check_index.parse_index(text)

    def test_file_moved_to_another_feature(self):
        f = Fixture(self.base)
        f.write('src/auth/keep.py', '', 0)
        f.write('src/auth/login.py', 'def login():\n    return 1\n' * 9, 0)
        f.commit(20)
        (f.root / 'src/pay').mkdir()
        (f.root / 'src/auth/login.py').rename(f.root / 'src/pay/login.py')
        f.commit(30)
        self.assertEqual(['src/auth/login.py'], f.record()['changed'])

    def test_branch_round_trip_only_touches_time(self):
        f = Fixture(self.base, ignore_docs=True)
        f.index(f.commit(20))
        os.utime(f.root / 'src/auth/login.py', (BASE + 99, BASE + 99))
        self.assertEqual([], f.record()['changed'])

    def test_records_that_cannot_be_trusted_need_review(self):
        f = Fixture(self.base, git=False)
        f.index(text=INDEX.replace('status: verified', 'status: stale'))
        self.assertTrue(f.record()['needs_review'])
        f.index(text=INDEX.replace('[src/auth]', '[]'))
        self.assertTrue(f.record()['no_sources'] and f.record()['needs_review'])

    def test_unusable_git_is_reported(self):
        f = Fixture(self.base)
        f.commit(20)
        with mock.patch.dict(os.environ, {'GIT_TEST_ASSUME_DIFFERENT_OWNER': '1'}), \
                self.assertRaisesRegex(check_index.CheckError, 'git을 실행할 수 없습니다'):
            f.report()
        with mock.patch.object(check_index.subprocess, 'run', side_effect=FileNotFoundError), \
                self.assertRaisesRegex(check_index.CheckError, 'git을 실행할 수 없습니다'):
            f.report()

    def test_cli_exit_codes_and_read_only(self):
        def run(*args):
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                code = check_index.main(['--root', str(self.base / 'p'), *args])
            return code, out.getvalue(), err.getvalue()

        def digest():
            return {str(p): (hashlib.sha256(p.read_bytes()).hexdigest(), p.stat().st_mtime_ns)
                    for p in sorted((self.base / 'p').rglob('*')) if p.is_file()}

        (self.base / 'p').mkdir()
        code, _, error = run()
        self.assertEqual(2, code)
        self.assertIn('색인이 없습니다', error)
        f = Fixture(self.base / 'p')
        f.index(f.commit(20))
        f.commit(20)
        os.utime(f.root / 'src/auth/login.py', (BASE + 77, BASE + 77))  # Git이 색인을 새로 쓰고 싶어지는 상태
        before = digest()
        self.assertEqual(0, run()[0])
        self.assertEqual(before, digest())
        f.write('src/auth/login.py', 'v2\n', 99)
        changed = digest()
        code, output, _ = run()
        self.assertEqual(1, code)
        self.assertIn('문서를 고친 뒤 바뀐 파일 1개: src/auth/login.py', output)
        self.assertEqual('auth', json.loads(run('--json')[1])['records'][0]['id'])
        self.assertEqual(changed, digest())  # .git 안까지 바뀌지 않는다
        with mock.patch.object(check_index, 'check', side_effect=RuntimeError('x')):
            self.assertEqual(2, run()[0])
        self.assertEqual(set(before), set(changed))


class TemplateTests(unittest.TestCase):
    """검사 스크립트와 관리 규격, 세 스킬의 약속이 어긋나지 않게 한다."""

    def test_bootstrap_index_example_is_readable(self):
        text = BOOTSTRAP.read_text(encoding='utf-8')
        blocks = [b for b in re.findall(r'```yaml\n(.*?)```', text, re.S) if '\ndomains:' in b]
        self.assertEqual(2, len(blocks))
        records = [check_index.parse_index(b) for b in blocks]
        self.assertEqual({'common': {}, 'domains': {}}, records[0])
        self.assertEqual(['backend/src/auth'], records[1]['domains']['auth']['source_paths'])

    def test_rationale_has_a_place_in_every_template(self):
        text = BOOTSTRAP.read_text(encoding='utf-8')
        blocks = re.findall(r'```markdown\n(.*?)```', text, re.S)
        for title, heading in (('# 공통 기술 영역명', '## 설계 판단과 이유'), ('# 도메인명', '## 설계 판단과 이유'),
                               ('## spec-example-001', '### 설계 판단'), ('# 프로젝트 개발 지침', '## 설계 판단 기록')):
            with self.subTest(title=title):
                self.assertTrue(any(b.startswith(title) and heading in b for b in blocks))
        for skill in ('index', 'sync'):
            body = (ROOT / f'skills/{skill}/SKILL.md').read_text(encoding='utf-8')
            self.assertIn('### 설계 판단', body)
            self.assertIn('scripts/check_index.py', body)
            self.assertIn('`추정`', body)


if __name__ == '__main__':
    unittest.main()
