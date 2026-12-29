#!/usr/bin/env python3
"""색인(.agent/index.yaml)이 코드보다 뒤처졌는지 검사한다. 읽기 전용이며 표준 라이브러리만 쓴다.

사용법: python -B check_index.py [--root 프로젝트_루트] [--json]
종료 코드: 0 뒤처진 항목 없음, 1 확인할 항목 있음, 2 검사하지 못함

기준 시점은 지식 문서가 마지막으로 바뀐 때다.
- 문서가 Git에 커밋돼 있고 수정되지 않았으면 그 커밋 이후의 변경을 본다.
- 문서가 Git 밖에 있거나 수정 중이면 파일 수정 시각을 비교한다.
  이때 checked_revision이 유효하면 그 커밋과 내용이 같은 파일은 바뀌지 않은 것으로 본다.

알려진 한계
- 문서를 고쳤다고 내용까지 맞는다는 뜻은 아니다. 이 검사는 갱신이 빠진 곳을 찾는 용도다.
- 문서를 먼저, 코드를 나중에 따로 커밋하면 이미 반영한 변경도 뒤처졌다고 나온다.
- 문서가 Git 밖에 있으면 수정 시각에 기댄다. checked_revision 이후 바뀐 파일은 브랜치 전환으로 시각만
  새로워져도 나오고, 시각이 유지된 채 옮겨진 파일과 문서에 이름이 없는 삭제 파일은 놓칠 수 있다.
  그래서 확인이 필요 없다고 본 항목도 checked_revision 이후 바뀐 파일 수를 참고로 알린다.
- 얕은 복제본에서는 받은 이력보다 앞선 변경을 알 수 없다.
- core.splitIndex를 켠 저장소에서는 Git이 .git/sharedindex 파일의 수정 시각을 갱신할 수 있다.
"""
import argparse
import collections
import fnmatch
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

CODE_SUFFIXES = {
    '.c', '.cc', '.cjs', '.cpp', '.cs', '.dart', '.go', '.h', '.hpp', '.java', '.js', '.jsx', '.kt', '.kts',
    '.lua', '.mjs', '.php', '.ps1', '.py', '.rb', '.rs', '.scala', '.sh', '.sql', '.svelte', '.swift', '.ts',
    '.tsx', '.vue',
}
SKIP_DIRS = {
    '.git', '.svn', '.hg', '.agent', '.idea', '.vscode', '.venv', 'venv', '__pycache__', 'node_modules',
    'vendor', 'dist', 'build', 'target', 'out', '.next', '.cache', 'coverage', 'site-packages',
}
FIELDS = {'document', 'source_paths', 'status', 'checked_revision', 'checked_at'}
SHOWN = 5


class CheckError(Exception):
    """검사를 진행할 수 없는 상태."""


# --- 색인 읽기 -------------------------------------------------------------
# 관리 규격이 쓰는 형태만 읽는다. 모르는 형태는 추측하지 않고 오류로 끝낸다.

def strip_comment(text):
    quote = None
    for i, ch in enumerate(text):
        if quote:
            if ch == quote:
                quote = None
        elif ch in '"\'' and (i == 0 or text[i - 1] in ' [,:'):
            quote = ch
        elif ch == '#' and (i == 0 or text[i - 1] in ' \t'):
            return text[:i].rstrip()
    return text.rstrip()


def scalar(text):
    text = text.strip()
    if len(text) >= 2 and text[0] == text[-1] and text[0] in '"\'':
        return text[1:-1]
    return None if text in ('', '~', 'null', 'Null', 'NULL') else text


def flow_list(text, number):
    """한 줄로 모은 [a, "b, c"]를 목록으로 바꾼다."""
    if not text.endswith(']'):
        raise CheckError(f'index.yaml {number}행: 닫히지 않은 목록입니다')
    items, current, quote = [], '', None
    for ch in text[1:-1]:
        if quote:
            quote = None if ch == quote else quote
        elif ch in '"\'' and not current.strip():
            quote = ch
        elif ch in '[{':
            raise CheckError(f'index.yaml {number}행: 중첩된 목록은 지원하지 않습니다')
        elif ch == ',':
            items.append(current)
            current = ''
            continue
        current += ch
    items.append(current)
    return [value for value in map(scalar, items) if value is not None]


def parse_index(text):
    """{종류: {id: {필드: 값}}}. FIELDS에 없는 필드는 건너뛴다."""
    records = {'common': {}, 'domains': {}}
    section = record = key = None
    id_indent = field_indent = None
    lines = text.lstrip('\ufeff').splitlines()
    seen = set()
    i = 0
    while i < len(lines):
        number, raw = i + 1, lines[i]
        i += 1
        line = strip_comment(raw)
        body = line.strip()
        if not body or body in ('---', '...'):
            continue
        lead = line[:len(line) - len(line.lstrip())]
        if '\t' in lead:
            raise CheckError(f'index.yaml {number}행: 탭 들여쓰기는 지원하지 않습니다')
        indent = len(lead)
        if indent == 0:
            match = re.fullmatch(r'''(["']?)([A-Za-z_][\w-]*)\1:(?:\s+(.*))?''', body)
            if not match:
                raise CheckError(f'index.yaml {number}행: 최상위 항목을 해석할 수 없습니다: {body[:60]}')
            name, value = match[2], match[3] or ''
            section = record = key = id_indent = None
            if name in seen:
                raise CheckError(f'index.yaml {number}행: {name}이 두 번 나옵니다')
            seen.add(name)
            if name in records:
                if value.strip() not in ('', '{}'):
                    raise CheckError(f'index.yaml {number}행: {name}을 한 줄 형식으로 쓴 색인은 지원하지 않습니다')
                section = name
            continue
        if section is None:
            if not seen:
                raise CheckError(f'index.yaml {number}행: 최상위 항목이 들여쓰기돼 있습니다')
            continue
        if id_indent is None:
            id_indent = indent
        if indent == id_indent:
            match = re.fullmatch(r'''["']?([^"':\s]+)["']?:\s*(\{\})?''', body)
            if not match:
                raise CheckError(f'index.yaml {number}행: 항목 ID를 읽을 수 없습니다: {body[:60]}')
            if match[1] in records[section]:
                raise CheckError(f'index.yaml {number}행: {section}에 {match[1]}이 두 번 나옵니다')
            record = records[section][match[1]] = {}
            field_indent = key = None
            continue
        if indent < id_indent or record is None:
            raise CheckError(f'index.yaml {number}행: 들여쓰기를 해석할 수 없습니다')
        if field_indent is None:
            field_indent = indent
        if body.startswith('- ') and indent >= field_indent:
            if key in FIELDS:
                if not isinstance(record.get(key), list):
                    record[key] = []
                value = scalar(body[2:])
                if value is not None:
                    record[key].append(value)
            continue
        if indent > field_indent:  # 건너뛰는 필드의 이어지는 줄
            continue
        name, colon, value = body.partition(':')
        if not colon or indent < field_indent:
            raise CheckError(f'index.yaml {number}행: 필드를 해석할 수 없습니다: {body[:60]}')
        key, value = name.strip().strip('"\''), value.strip()
        if key not in FIELDS:
            continue
        if value.startswith('['):
            while not value.endswith(']') and i < len(lines):
                value += ' ' + strip_comment(lines[i]).strip()
                i += 1
            record[key] = flow_list(value, number)
        elif value[:1] in ('{', '&', '*', '|', '>'):
            raise CheckError(f'index.yaml {number}행: {key} 값의 형식을 지원하지 않습니다')
        else:
            record[key] = scalar(value)
    missing = [name for name in records if name not in seen]
    if missing:
        raise CheckError(f"index.yaml에 {', '.join(missing)} 항목이 없습니다")
    for section in records.values():
        for name, record in section.items():
            if any(isinstance(value, list) for field, value in record.items() if field != 'source_paths'):
                raise CheckError(f'index.yaml의 {name}: source_paths가 아닌 필드에 목록이 있습니다')
    return records


def read_config(root):
    """config.yaml에서 (context.exclude, PLAN·LOG 경로)를 읽는다. 없으면 기본값."""
    try:
        text = (root / '.agent/config.yaml').read_text(encoding='utf-8')
    except (OSError, UnicodeDecodeError):
        text = ''
    match = re.search(r'^\s+exclude:\s*(\[[^\]\n]*\])', text, re.M)
    try:
        excludes = flow_list(match[1], 0) if match else []
    except CheckError:
        excludes = []
    match = re.search(r'^[ ]+exclude:[ ]*(?:#.*)?\r?\n((?:[ ]+- .*(?:\r?\n|$))+)', text, re.M)
    if match:
        excludes += filter(None, (scalar(strip_comment(line.strip()[2:])) for line in match[1].splitlines()))
    logs = {'PLAN.md', 'LOG.md'}
    for value in re.findall(r'^  (?:plan|log):(.*)$', text, re.M):
        logs.add(norm(scalar(strip_comment(value)) or 'PLAN.md'))
    return excludes, logs


# --- 파일과 Git ------------------------------------------------------------

def norm(path):
    path = path.replace('\\', '/')
    while path.startswith('./'):
        path = path[2:]
    return path.rstrip('/')


def covered(path, pattern):
    if pattern in ('', '.'):
        return True
    if path == pattern or path.startswith(pattern + '/'):
        return True
    return any(ch in pattern for ch in '*?[') and (
        fnmatch.fnmatchcase(path, pattern) or fnmatch.fnmatchcase(path, pattern.replace('**/', '')))


class Project:
    def __init__(self, root, scratch):
        self.root = root
        self.env = dict(os.environ, GIT_OPTIONAL_LOCKS='0')
        excludes, self.logs = read_config(root)
        self.excludes = SKIP_DIRS | set(excludes)
        self.tracked, self.visible, self.dirty = set(), set(), set()
        self.is_git = self.git('rev-parse', '--is-inside-work-tree') is not None
        if not self.is_git and any((folder / '.git').exists() for folder in (root, *root.parents)):
            raise CheckError('Git 저장소인데 git을 실행할 수 없습니다. 설치, PATH, safe.directory 설정을 확인하세요')
        self.has_commit = self.is_git and self.git('rev-parse', '--verify', '-q', 'HEAD') is not None
        if self.is_git:
            # git diff는 비교하면서 .git/index를 새로 쓴다. 대상 저장소를 바꾸지 않도록 사본으로 비교한다.
            index = self.root / (self.git('rev-parse', '--git-path', 'index') or '').strip()
            self.env['GIT_INDEX_FILE'] = str(Path(scratch) / 'index')
            if index.is_file():
                shutil.copyfile(index, self.env['GIT_INDEX_FILE'])
            self.tracked = set(self.paths('ls-files', '-z'))
            self.visible = self.tracked | set(self.paths('ls-files', '-o', '--exclude-standard', '-z'))
        if self.has_commit:
            self.dirty = set(self.paths('diff', '--name-only', '--relative', '-z', 'HEAD'))
        self._diffs, self._deleted, self._walks = {}, {}, {}

    def git(self, *args):
        try:
            # 두 설정은 읽기 명령에서도 .git에 파일을 만들 수 있어 끈다(fsmonitor는 감시 프로세스도 남긴다).
            result = subprocess.run(['git', '-C', str(self.root), '-c', 'core.fsmonitor=false',
                                     '-c', 'core.splitIndex=false', *args], capture_output=True, env=self.env,
                                    stdin=subprocess.DEVNULL, timeout=60)
        except FileNotFoundError:
            return None
        except subprocess.TimeoutExpired as error:
            raise CheckError(f'git {args[0]}이 60초 안에 끝나지 않았습니다') from error
        return result.stdout.decode('utf-8', 'replace') if result.returncode == 0 else None

    def paths(self, *args):
        output = self.git(*args)
        if output is None:
            raise CheckError(f'git {args[0]} 실행에 실패했습니다')
        return [p for p in output.split('\0') if p]

    def mtime(self, path):
        try:
            return (self.root / path).stat().st_mtime
        except OSError:
            return None

    def excluded(self, path, start=''):
        """start: 색인에 직접 등록한 폴더. 그 폴더 자체에 걸리는 제외 규칙은 적용하지 않는다."""
        parts = path[len(start):].strip('/').split('/')
        for pattern in map(norm, self.excludes):
            if '/' not in pattern:
                if any(fnmatch.fnmatchcase(part, pattern) for part in parts):
                    return True
            elif covered(path, pattern) and not (start and covered(start, pattern)):
                return True
        return False

    def walk(self, start=''):
        start = '' if start == '.' else start
        if start not in self._walks:
            found = []
            for folder, dirs, files in os.walk(self.root / start):
                base = norm(os.path.relpath(folder, self.root))
                dirs[:] = [d for d in dirs if not self.excluded(d if base == '.' else f'{base}/{d}', start)]
                found += [f if base == '.' else f'{base}/{f}' for f in files]
            self._walks[start] = found
        return self._walks[start]

    def files_under(self, pattern):
        """Git이 보는 파일을 우선한다. 경로 전체가 .gitignore 대상이면 폴더를 직접 읽는다."""
        files = [p for p in self.visible if covered(p, pattern)]
        if files:
            return files
        if (self.root / pattern).is_file():
            return [pattern]
        if (self.root / pattern).is_dir():
            return self.walk(pattern)
        return [p for p in self.walk() if covered(p, pattern)]

    def changed_since_commit(self, commit):
        if commit not in self._diffs:
            # --no-renames: 다른 폴더로 옮긴 파일을 원래 폴더의 삭제로도 보이게 한다.
            self._diffs[commit] = set(self.paths('diff', '--name-only', '--no-renames', '--relative', '-z', commit))
        return self._diffs[commit]

    def deleted_since_commit(self, commit):
        if commit not in self._deleted:
            self._deleted[commit] = set(self.paths('diff', '--name-only', '--no-renames', '--diff-filter=D',
                                                   '--relative', '-z', commit))
        return self._deleted[commit]

    def baseline(self, path):
        """(커밋, 시각). 커밋이 None이면 파일 수정 시각으로 비교한다."""
        if self.has_commit and path in self.tracked and path not in self.dirty:
            commit, _, stamp = (self.git('log', '-1', '--format=%H %ct', '--', path) or '').strip().partition(' ')
            if commit:
                return commit, float(stamp)
        return None, self.mtime(path)

    def newer(self, files, baseline):
        commit, stamp = baseline
        changed = self.changed_since_commit(commit) if commit else set()
        result = []
        for path in files:
            if commit and path in self.tracked:
                hit = path in changed
            else:
                time = self.mtime(path)
                hit = time is not None and time > stamp
            if hit:
                result.append(path)
        return sorted(result)


# --- 검사 ------------------------------------------------------------------

def check_record(project, kind, name, record, managed):
    """managed: 작업할 때마다 바뀌는 관리 문서(PLAN·LOG·지식 문서). 코드 변경으로 세지 않는다."""
    sources = record.get('source_paths') or []
    sources = [norm(s) for s in ([sources] if isinstance(sources, str) else sources)]
    document = norm(record.get('document') or '')
    result = {'id': name, 'kind': kind, 'status': record.get('status'), 'document': document,
              'document_missing': not document or not (project.root / document).is_file(),
              'no_sources': not sources, 'missing_paths': [], 'changed': [], 'revision': 'ok',
              'changed_since_revision': None}

    files = set()
    for source in sources:
        found = project.files_under(source)
        files.update(found)
        if not found and not (project.root / source).exists():
            result['missing_paths'].append(source)

    changed = set()
    if not result['document_missing']:
        baseline = project.baseline(document)
        changed = set(project.newer(files, baseline))
        if baseline[0]:  # 지워진 파일은 files에 없으므로 커밋 비교에서 가져온다
            changed |= {p for p in project.changed_since_commit(baseline[0]) if any(covered(p, s) for s in sources)}

    if project.has_commit:
        revision = record.get('checked_revision')
        if not revision:
            result['revision'] = 'missing'
        elif revision.startswith('-') or project.git('cat-file', '-e', revision + '^{commit}') is None:
            result['revision'] = 'invalid'
        else:
            since = project.changed_since_commit(revision)
            result['changed_since_revision'] = sum(any(covered(p, s) for s in sources) and p not in managed
                                                   for p in since)
            if not result['document_missing'] and not baseline[0]:
                # 확인한 커밋과 내용이 같으면 브랜치 전환 등으로 시각만 새로워진 것이다.
                changed = {p for p in changed if p not in project.tracked or p in since}
                # 지워진 파일은 수정 시각이 없다. 문서가 아직 그 이름을 말하고 있으면 확인 대상으로 본다.
                text = (project.root / document).read_text(encoding='utf-8', errors='replace')
                changed |= {p for p in project.deleted_since_commit(revision)
                            if any(covered(p, s) for s in sources) and p.split('/')[-1] in text}

    result['changed'] = sorted(p for p in changed if p not in managed and not p.startswith('.agent/'))
    # checked_revision 문제는 따로 모아 알린다. 비교는 문서 시점으로 하므로 이것만으로 뒤처졌다고 보지 않는다.
    result['needs_review'] = bool(result['status'] == 'stale' or result['document_missing'] or result['no_sources']
                                  or result['missing_paths'] or result['changed'])
    return result


def check(root):
    with tempfile.TemporaryDirectory(prefix='check-index-', ignore_cleanup_errors=True) as scratch:
        return build_report(root, scratch)


def build_report(root, scratch):
    index = root / '.agent/index.yaml'
    try:
        records = parse_index(index.read_text(encoding='utf-8'))
    except FileNotFoundError as error:
        raise CheckError(f'색인이 없습니다: {index}. context-init으로 초기화하세요') from error
    except (OSError, UnicodeDecodeError) as error:
        raise CheckError(f'색인을 읽을 수 없습니다: {error}') from error

    project = Project(root, scratch)
    managed = project.logs | {norm(r['document']) for kind in records.values() for r in kind.values() if r.get('document')}
    results = [check_record(project, kind, name, record, managed)
               for kind in ('common', 'domains') for name, record in records[kind].items()]

    sources = [norm(s) for kind in records.values() for record in kind.values()
               for s in ([record['source_paths']] if isinstance(record.get('source_paths'), str)
                         else record.get('source_paths') or [])]
    candidates = project.visible if project.is_git else project.walk()
    loose = [p for p in candidates
             if os.path.splitext(p)[1].lower() in CODE_SUFFIXES and not project.excluded(p)
             and not any(covered(p, s) for s in sources) and (root / p).is_file()]
    recent = project.newer(loose, project.baseline('.agent/index.yaml'))
    folders = collections.Counter('/'.join(p.split('/')[:-1][:2]) or '.' for p in loose)
    return {'root': str(root), 'records': results,
            'unregistered': {'total': len(loose), 'recent': recent,
                             'folders': [{'path': p, 'files': n} for p, n in folders.most_common(SHOWN)]},
            'needs_review': any(r['needs_review'] for r in results) or bool(recent)}


def listing(paths):
    more = f' 외 {len(paths) - SHOWN}개' if len(paths) > SHOWN else ''
    return ', '.join(paths[:SHOWN]) + more


def render(report):
    records = report['records']
    review = [r for r in records if r['needs_review']]
    lines = [f'색인 검사: 항목 {len(records)}개 중 확인 필요 {len(review)}개']
    for r in review:
        lines.append(f"- {r['id']} ({r['kind']}, status: {r['status']})")
        if r['status'] == 'stale':
            lines.append('  - 색인에 재확인 필요(stale)로 표시돼 있음')
        if r['no_sources']:
            lines.append('  - source_paths가 비어 있어 비교할 수 없음')
        if r['document_missing']:
            lines.append(f"  - 지식 문서 없음: {r['document'] or '(미기재)'}")
        if r['missing_paths']:
            lines.append(f"  - 없는 source_paths: {listing(r['missing_paths'])}")
        if r['changed']:
            lines.append(f"  - 문서를 고친 뒤 바뀐 파일 {len(r['changed'])}개: {listing(r['changed'])}")
        if r['changed_since_revision']:
            lines.append(f"  - 참고: checked_revision 이후 바뀐 파일 {r['changed_since_revision']}개")
    older = [f"{r['id']} {r['changed_since_revision']}개" for r in records
             if not r['needs_review'] and r['changed_since_revision']]
    if older:
        lines.append(f'참고: 뒤처졌다고 보지 않았지만 checked_revision 이후 바뀐 파일이 있는 항목: {listing(older)}')
    for state, label in (('missing', '비어 있음'), ('invalid', '이 저장소에 없는 커밋')):
        names = [r['id'] for r in records if r['revision'] == state]
        if names:
            lines.append(f'checked_revision {label} {len(names)}개: {listing(names)}')
    loose = report['unregistered']
    if loose['total']:
        folders = ', '.join(f"{f['path']} {f['files']}" for f in loose['folders'])
        lines.append(f"등록되지 않은 코드 {loose['total']}개: {folders}")
        if loose['recent']:
            lines.append(f"  - 색인을 고친 뒤 생기거나 바뀐 것 {len(loose['recent'])}개: {listing(loose['recent'])}")
    return '\n'.join(lines)


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, 'reconfigure'):
            stream.reconfigure(encoding='utf-8', errors='replace')
    parser = argparse.ArgumentParser(description='색인이 코드보다 뒤처졌는지 검사한다(읽기 전용).')
    parser.add_argument('--root', default='.', help='프로젝트 루트(기본값: 현재 폴더)')
    parser.add_argument('--json', action='store_true', help='JSON으로 출력')
    args = parser.parse_args(argv)
    try:
        report = check(Path(args.root).resolve())
    except CheckError as error:
        print(f'검사하지 못함: {error}', file=sys.stderr)
        return 2
    except Exception as error:  # 종료 코드 1(확인할 항목 있음)과 섞이지 않게 한다
        print(f'검사하지 못함: 예상하지 못한 오류 {type(error).__name__}: {error}', file=sys.stderr)
        return 2
    print(json.dumps(report, ensure_ascii=False, indent=2) if args.json else render(report))
    return 1 if report['needs_review'] else 0


if __name__ == '__main__':
    sys.exit(main())
