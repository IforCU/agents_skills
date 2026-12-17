#!/usr/bin/env python3
"""Read-only project environment detection for security audits.

Usage:
    python detect_environment.py PROJECT [--output FILE] [--max-files N] [--no-tools]

Walks PROJECT and records only file names and relative paths: languages by
extension, package manifests, lockfiles, containers, IaC, CI, API specs, SBOMs,
security configuration, and sensitive-looking file names (.env, keys, ...).
It never opens or reads a project file, does not follow symbolic links or
directories that resolve outside PROJECT (Windows junctions), and writes
nothing into the project. It also records git state (via the git CLI, unless
--no-git) and the versions of installed audit tools (unless --no-tools).

Executables are resolved only from absolute PATH entries and run by absolute
path, so a program planted in the current directory or the project (which
Windows would otherwise search first) is never executed.

Exit codes: 0 success, 2 usage error (for example PROJECT is not a directory).

Limits: detection is name-based, so a mis-named file is missed and a generic
name can be a false positive. Scanning stops after --max-files files
(truncated: true). git runs with --no-optional-locks and core.fsmonitor
disabled, but git still reads the repository's own configuration and may run
filters it defines; use --no-git for a repository you do not trust.
"""
import argparse
import fnmatch
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

EXCLUDED_DIRS = {
    ".git", ".hg", ".svn", "node_modules", "vendor", ".venv", "venv", "env",
    "__pycache__", "dist", "build", "target", ".tox", ".mypy_cache",
    ".pytest_cache", ".gradle", ".idea",
}

LANGUAGES = {
    ".py": "Python", ".pyi": "Python", ".js": "JavaScript", ".mjs": "JavaScript",
    ".cjs": "JavaScript", ".jsx": "JavaScript", ".ts": "TypeScript",
    ".tsx": "TypeScript", ".java": "Java", ".kt": "Kotlin", ".kts": "Kotlin",
    ".go": "Go", ".rs": "Rust", ".c": "C", ".h": "C", ".cc": "C++",
    ".cpp": "C++", ".cxx": "C++", ".hpp": "C++", ".hh": "C++", ".cs": "C#",
    ".rb": "Ruby", ".php": "PHP", ".swift": "Swift", ".scala": "Scala",
    ".sh": "Shell", ".bash": "Shell", ".zsh": "Shell", ".ps1": "PowerShell",
    ".psm1": "PowerShell", ".dart": "Dart", ".ex": "Elixir", ".exs": "Elixir",
}

# Each category: list of fnmatch patterns on the lowercase base name, and
# list of fnmatch patterns on the lowercase relative path (slash separated).
NAME_PATTERNS = {
    "manifests": [
        "package.json", "pyproject.toml", "setup.py", "setup.cfg",
        "requirements*.txt", "pipfile", "go.mod", "cargo.toml", "pom.xml",
        "build.gradle", "build.gradle.kts", "gemfile", "composer.json",
        "*.csproj", "packages.config", "mix.exs", "package.swift",
        "pubspec.yaml",
    ],
    "lockfiles": [
        "package-lock.json", "npm-shrinkwrap.json", "yarn.lock",
        "pnpm-lock.yaml", "bun.lockb", "poetry.lock", "pipfile.lock",
        "uv.lock", "pdm.lock", "go.sum", "cargo.lock", "gemfile.lock",
        "composer.lock", "packages.lock.json", "gradle.lockfile",
        "pubspec.lock", "mix.lock", "package.resolved",
    ],
    "containers": [
        "dockerfile", "dockerfile.*", "*.dockerfile", "containerfile",
        "docker-compose*.yml", "docker-compose*.yaml", "compose.yml",
        "compose.yaml",
    ],
    "iac": [
        "*.tf", "*.tfvars", "*.bicep", "chart.yaml", "kustomization.yaml",
        "serverless.yml",
    ],
    "ci": [
        ".gitlab-ci.yml", "jenkinsfile", "azure-pipelines.yml",
        "bitbucket-pipelines.yml",
    ],
    "api_specs": [
        "openapi*.json", "openapi*.yaml", "openapi*.yml", "swagger*.json",
        "swagger*.yaml", "swagger*.yml", "*.proto", "*.graphql",
    ],
    "sbom": ["*.cdx.json", "bom.json", "*.spdx.json", "*.spdx"],
    "security_config": [
        ".gitleaks.toml", ".semgrep.yml", ".semgrep.yaml", "osv-scanner.toml",
        ".trivyignore", ".snyk", "security.md",
    ],
    "sensitive_files": [
        ".env", ".env.*", "*.pem", "*.key", "*.p12", "*.pfx", "id_rsa*",
        "id_ed25519*", "*.kdbx", ".npmrc", ".pypirc",
    ],
}

PATH_PATTERNS = {
    "ci": [".github/workflows/*.yml", ".github/workflows/*.yaml",
           ".circleci/config.yml"],
    "security_config": [".github/dependabot.yml", ".github/codeql/*"],
}

CATEGORIES = list(NAME_PATTERNS)

TOOLS = {
    "semgrep": ["--version"], "gitleaks": ["version"], "trivy": ["--version"],
    "osv-scanner": ["--version"], "codeql": ["--version"],
    "bandit": ["--version"], "checkov": ["--version"], "kics": ["version"],
    "syft": ["version"], "cosign": ["version"], "trufflehog": ["--version"],
    "pip-audit": ["--version"], "schemathesis": ["--version"],
    "docker": ["--version"], "k6": ["version"], "git": ["--version"],
}


def find_executable(name):
    """Resolve NAME like shutil.which, but never from the current directory.

    On Windows, shutil.which (Python 3.11) and CreateProcess search the
    current directory before PATH. Only absolute PATH entries are used here.
    """
    if os.path.dirname(name):
        return os.path.abspath(name) if os.path.isfile(name) else None
    exts = [""]
    if os.name == "nt":
        pathext = [e for e in os.environ.get("PATHEXT", ".COM;.EXE;.BAT;.CMD").split(os.pathsep) if e]
        if os.path.splitext(name)[1].lower() not in {e.lower() for e in pathext}:
            exts = pathext
    for entry in os.environ.get("PATH", "").split(os.pathsep):
        entry = entry.strip().strip('"')
        if not entry or not os.path.isabs(entry):
            continue
        for ext in exts:
            candidate = os.path.join(entry, name + ext)
            if os.path.isfile(candidate) and os.access(candidate, os.X_OK):
                return candidate
    return None


def inside(path, root_real):
    real = os.path.normcase(os.path.realpath(path))
    return real == root_real or real.startswith(root_real.rstrip(os.sep) + os.sep)


def categorize(rel_path):
    """Return the categories a relative (slash separated) path belongs to."""
    rel = rel_path.lower()
    base = rel.rsplit("/", 1)[-1]
    found = []
    for category in CATEGORIES:
        patterns = NAME_PATTERNS[category]
        if any(fnmatch.fnmatchcase(base, p) for p in patterns) or any(
                fnmatch.fnmatchcase(rel, p) for p in PATH_PATTERNS.get(category, [])):
            found.append(category)
    return found


def scan_project(root, max_files=50000):
    """Scan names under root without opening any file. Returns a dict."""
    root = Path(root)
    root_real = os.path.normcase(os.path.realpath(root))
    result = {c: [] for c in CATEGORIES}
    languages, skipped, outside = {}, set(), []
    scanned, truncated = 0, False
    stack = [(str(root), "")]
    while stack and not truncated:
        current, prefix = stack.pop()
        try:
            with os.scandir(current) as it:
                entries = sorted(it, key=lambda e: e.name)
        except OSError:
            continue
        subdirs = []
        for entry in entries:
            try:
                is_link = entry.is_symlink()
                is_dir = entry.is_dir(follow_symlinks=False)
                is_file = entry.is_file(follow_symlinks=False)
            except OSError:
                continue
            if is_link:
                continue
            if is_dir:
                if entry.name in EXCLUDED_DIRS:
                    skipped.add(entry.name)
                elif not inside(entry.path, root_real):
                    outside.append(prefix + entry.name)
                else:
                    subdirs.append((entry.path, prefix + entry.name + "/"))
            elif is_file:
                if scanned >= max_files:
                    truncated = True
                    break
                scanned += 1
                rel = prefix + entry.name
                lang = LANGUAGES.get(os.path.splitext(entry.name)[1].lower())
                if lang:
                    languages[lang] = languages.get(lang, 0) + 1
                for category in categorize(rel):
                    result[category].append(rel)
        stack.extend(reversed(subdirs))
    out = {
        "files_scanned": scanned,
        "truncated": truncated,
        "skipped_dirs": sorted(skipped),
        "skipped_outside_links": sorted(outside),
        "languages": dict(sorted(languages.items())),
    }
    for category in CATEGORIES:
        out[category] = sorted(set(result[category]))
    return out


def run_git(git, project, args):
    proc = subprocess.run(
        [git, "--no-optional-locks", "-c", "core.fsmonitor=false", "-C", str(project), *args],
        shell=False, capture_output=True, text=True, timeout=10,
        encoding="utf-8", errors="replace")
    return proc.returncode, proc.stdout.strip()


def git_info(project):
    git = find_executable("git")
    if not git:
        return {"available": False}
    run = lambda args: run_git(git, project, args)  # noqa: E731
    try:
        code, _ = run(["rev-parse", "--is-inside-work-tree"])
        if code != 0:
            return {"available": False}
        code, head = run(["rev-parse", "HEAD"])
        head = head if code == 0 and head else None
        code, branch = run(["rev-parse", "--abbrev-ref", "HEAD"])
        branch = branch if code == 0 and branch and branch != "HEAD" else None
        if branch is None and head is None:
            code, branch = run(["symbolic-ref", "--short", "HEAD"])
            branch = branch if code == 0 and branch else None
        code, status = run(["status", "--porcelain"])
        changed = [line for line in status.splitlines() if line.strip()] if code == 0 else []
        return {"available": True, "head": head, "branch": branch,
                "dirty": bool(changed), "changed_files": len(changed)}
    except (OSError, subprocess.SubprocessError):
        return {"available": False}


def tool_info():
    info = {}
    for name in sorted(TOOLS):
        path = find_executable(name)
        entry = {"path": path, "version": None, "error": None}
        if path and TOOLS[name] is not None:
            try:
                proc = subprocess.run(
                    [path, *TOOLS[name]], shell=False, capture_output=True,
                    text=True, timeout=15, encoding="utf-8", errors="replace")
                text = (proc.stdout or proc.stderr or "").strip()
                entry["version"] = text.splitlines()[0][:200] if text else None
                if proc.returncode != 0:
                    entry["error"] = f"exit code {proc.returncode}"
            except subprocess.TimeoutExpired:
                entry["error"] = "timeout"
            except (OSError, subprocess.SubprocessError) as exc:
                entry["error"] = f"{type(exc).__name__}: {exc}"
        info[name] = entry
    return info


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Read-only project environment detection (names only).")
    parser.add_argument("project")
    parser.add_argument("--output", help="write JSON to FILE instead of stdout")
    parser.add_argument("--max-files", type=int, default=50000)
    parser.add_argument("--no-tools", action="store_true",
                        help="do not probe installed audit tools")
    parser.add_argument("--no-git", action="store_true",
                        help="do not run git in the project (for untrusted repositories)")
    args = parser.parse_args(argv)
    project = Path(args.project)
    if not project.is_dir():
        print(f"error: not a directory: {args.project}", file=sys.stderr)
        return 2
    if args.max_files < 1:
        print("error: --max-files must be >= 1", file=sys.stderr)
        return 2
    project = project.resolve()
    data = {
        "schema": 1,
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "project": str(project),
    }
    data.update(scan_project(project, args.max_files))
    data["git"] = {"available": False, "skipped": True} if args.no_git else git_info(project)
    data["tools"] = None if args.no_tools else tool_info()
    text = json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    if args.output:
        out = Path(args.output)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text, encoding="utf-8")
    else:
        sys.stdout.buffer.write(text.encode("utf-8"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
