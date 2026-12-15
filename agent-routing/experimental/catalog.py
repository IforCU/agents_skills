"""Discover skill frontmatter and filter structured routing hints.

Supported YAML subset: a top-level mapping of unquoted keys to single-line
plain, JSON double-quoted, or YAML single-quoted strings; metadata is a
two-space-indented mapping of the same scalar forms. No multiline scalars,
sequences, aliases, comments, or other YAML features are supported. Routing
is a semicolon-separated string of key=comma-separated lowercase tokens.
Filters OR values within a field and AND across fields. Hints do not authorize
or require skill use; agents decide relevance from names and descriptions.
--budget prints description and template sizes in characters (an approximation
of tokens). Cross-references are recognized only as lowercase `use NAME[ or NAME]`
followed by punctuation.
"""
from __future__ import annotations

import argparse
import json
import re
import stat
from pathlib import Path

FIELDS = ('purpose', 'target', 'output', 'stage', 'role')
ROLES = {'conditional', 'optional', 'mandatory', 'reference'}
TOKEN = re.compile(r'^[a-z0-9]+(?:-[a-z0-9]+)*$')
KEY = re.compile(r'^[a-z][a-z0-9_-]*$')
REFERENCE = re.compile(r'\buse ([a-z0-9]+(?:-[a-z0-9]+)*(?: or [a-z0-9]+(?:-[a-z0-9]+)*)*)(?=[.,;]|$)')
TEMPLATES = Path(__file__).resolve().parents[1]


def scalar(value: str) -> str:
    value = value.strip()
    if not value:
        raise ValueError('empty scalar')
    if value.startswith('"'):
        result = json.loads(value)
        if not isinstance(result, str):
            raise ValueError('expected string')
        return result
    if value.startswith("'"):
        if len(value) < 2 or not value.endswith("'"):
            raise ValueError('invalid quoted scalar')
        return value[1:-1].replace("''", "'")
    if any(c in value for c in '#{}[]&*!|>\'"') or ': ' in value:
        raise ValueError('unsupported scalar')
    return value


def routing(value: str) -> dict[str, list[str]]:
    result = {}
    for part in value.split(';'):
        key, sep, values = part.strip().partition('=')
        if not sep or key not in FIELDS or key in result:
            raise ValueError('invalid or duplicate routing field')
        tokens = [item.strip() for item in values.split(',')]
        if not all(TOKEN.fullmatch(item) for item in tokens) or len(set(tokens)) != len(tokens):
            raise ValueError('invalid or duplicate routing token')
        if key == 'role' and (len(tokens) != 1 or tokens[0] not in ROLES):
            raise ValueError('invalid role')
        result[key] = tokens
    return result


def read_skill(path: Path) -> dict:
    with path.open(encoding='utf-8-sig') as stream:
        return read_header(path, stream)


def read_header(path, stream):
    data, metadata = {}, {}
    if stream.readline().rstrip('\r\n') != '---':
        raise ValueError('missing frontmatter')
    section = None
    for line in stream:
        line = line.rstrip('\r\n')
        if line == '---':
            break
        if not line or line.startswith('#'):
            continue
        nested = line.startswith('  ') and not line.startswith('   ')
        key, sep, value = (line[2:] if nested else line).partition(':')
        if not sep or not KEY.fullmatch(key) or (nested and section != 'metadata'):
            raise ValueError('unsupported frontmatter')
        dest = metadata if nested else data
        if key in dest:
            raise ValueError('duplicate key')
        if not nested and key == 'metadata' and not value.strip():
            data[key] = metadata
            section = key
        else:
            dest[key] = scalar(value)
            if not nested:
                section = None
    else:
        raise ValueError('unterminated frontmatter')
    name, description = data.get('name'), data.get('description')
    if not isinstance(name, str) or not TOKEN.fullmatch(name) or name != path.parent.name:
        raise ValueError('invalid name or directory mismatch')
    if not isinstance(description, str) or not description.strip():
        raise ValueError('missing description')
    tags = routing(metadata['routing']) if 'routing' in metadata else {}
    return {'name': name, 'description': description, 'path': str(path), 'routing': tags,
            'tagged': 'routing' in metadata}


def linked(path):
    return path.is_symlink() or bool(getattr(path.lstat(), 'st_file_attributes', 0)
                                     & stat.FILE_ATTRIBUTE_REPARSE_POINT)


def discover(root: str | Path) -> list[dict]:
    root = Path(root).resolve(strict=True)
    if not root.is_dir():
        raise ValueError('skill root must be a directory')
    result, names = [], set()
    for directory in sorted(root.iterdir()):
        if linked(directory):
            raise ValueError(f'symlink skill directory: {directory}')
        if not directory.is_dir():
            continue
        path = directory / 'SKILL.md'
        if path.is_symlink() or (path.exists() and (linked(path) or not path.is_file())):
            raise ValueError(f'symlink skill file: {path}')
        if not path.exists():
            continue
        try:
            item = read_skill(path)
        except (ValueError, json.JSONDecodeError) as exc:
            raise ValueError(f'{path}: {exc}') from exc
        if item['name'] in names:
            raise ValueError(f'duplicate skill: {item["name"]}')
        names.add(item['name'])
        result.append(item)
    return result


def filter_skills(skills: list[dict], *, untagged: bool = False, **filters) -> list[dict]:
    if set(filters) - set(FIELDS):
        raise ValueError('unknown filter')
    for key, values in filters.items():
        if not values or any(not TOKEN.fullmatch(v) for v in values):
            raise ValueError(f'invalid {key} filter')
        if key == 'role' and not set(values) <= ROLES:
            raise ValueError('invalid role filter')
    def matches(skill):
        if untagged and skill['tagged']:
            return False
        for key, values in filters.items():
            actual = skill['routing'].get(key, ['conditional'] if key == 'role' else [])
            if not set(values).intersection(actual):
                return False
        return True
    return [skill for skill in skills if matches(skill)]


def references(description: str) -> list[str]:
    found = {}
    for match in REFERENCE.finditer(description):
        for name in match.group(1).split(' or '):
            found.setdefault(name, None)
    return list(found)


def budget(skills: list[dict], templates: str | Path | None = None) -> dict:
    per_skill = {skill['name']: len(skill['description']) for skill in skills}
    names = set(per_skill)
    longest = max(per_skill, key=per_skill.get) if per_skill else None
    refs, missing = {}, []
    for skill in skills:
        found = references(skill['description'])
        if found:
            refs[skill['name']] = found
        missing.extend({'skill': skill['name'], 'reference': ref} for ref in found if ref not in names)
    folder = Path(templates) if templates is not None else TEMPLATES
    if not folder.is_dir():
        raise ValueError('templates must be a directory')
    files = {path.name: len(path.read_text(encoding='utf-8-sig'))
             for path in sorted(folder.glob('*.md'), key=lambda p: p.name) if path.is_file()}
    return {'skills': len(skills),
            'description_chars': {'total': sum(per_skill.values()),
                                  'max': per_skill[longest] if longest else 0,
                                  'max_skill': longest, 'per_skill': per_skill},
            'references': refs,
            'missing_references': missing,
            'templates': {'total': sum(files.values()), 'files': files}}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('skills', type=Path, help='skills directory')
    for field in FIELDS:
        parser.add_argument('--' + field, action='append', help='repeat to match any value')
    parser.add_argument('--untagged', action='store_true')
    parser.add_argument('--budget', action='store_true', help='print description and template size budget')
    parser.add_argument('--templates', type=Path, metavar='DIR',
                        help='template folder for --budget (default: agent-routing)')
    args = parser.parse_args()
    filters = {key: getattr(args, key) for key in FIELDS if getattr(args, key) is not None}
    if args.budget and (filters or args.untagged):
        parser.error('--budget cannot be combined with filters or --untagged')
    if args.templates is not None and not args.budget:
        parser.error('--templates requires --budget')
    try:
        skills = discover(args.skills)
        if args.budget:
            result = budget(skills, args.templates)
        else:
            result = filter_skills(skills, untagged=args.untagged, **filters)
        print(json.dumps(result, ensure_ascii=True, indent=2))
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
