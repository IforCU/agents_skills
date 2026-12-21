#!/usr/bin/env python3
"""Run one audit tool without a shell and record the run for later evidence.

Usage:
    python run_tool.py --work-dir DIR --id ID [--timeout SECONDS] [--cwd DIR]
        [--version-arg=--version]... -- COMMAND [ARGS...]

Use the `=` form for version arguments that start with a dash
(`--version-arg=--version`); put the tool command after `--`.

Behavior:
- ID must match ^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$ and <work-dir>/runs/<ID> must
  not exist yet (nothing is overwritten; exit code 2 otherwise).
- COMMAND is resolved from absolute PATH entries only (never from the current
  directory, which Windows would otherwise search first) and executed by
  absolute path with shell=False. A COMMAND that contains a path separator is
  used as given. stdout and stderr are streamed to runs/<ID>/stdout.txt and
  stderr.txt. Write tool reports into runs/<ID>/ so they are hashed.
- On Windows a resolved .bat or .cmd file runs through cmd.exe, so arguments
  may be interpreted by it; the manifest marks this with windows_batch: true.
  Do not pass untrusted values as arguments to such wrappers.
- On timeout the whole process tree is killed (Windows: taskkill /T /F, run
  by absolute path from the system folder; POSIX: new session + killpg) and
  the exit code is 124.
- One JSON line is appended to <work-dir>/manifest.jsonl with the argv,
  resolved path, tool version, timestamps, exit code, status and the size and
  sha256 of every file under runs/<ID>/ (including reports the tool wrote there).
  Environment variables are not recorded.

Exit code: the tool's own exit code; 124 on timeout; 127 when the command is
not found; 2 on usage errors.

Do not put secrets in command-line arguments: argv is stored in the manifest.

Limits: tools that daemonize or escape the process tree may outlive a timeout.
Output files are hashed after the run, not while it is running.
"""
import argparse
import hashlib
import json
import os
import re
import signal
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ID_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
TIMEOUT_CODE = 124
NOT_FOUND_CODE = 127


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


def utc_now():
    return datetime.now(timezone.utc)


def iso(moment):
    return moment.isoformat(timespec="seconds")


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def collect_outputs(work_dir, run_dir):
    outputs = []
    for path in sorted(p for p in run_dir.rglob("*") if p.is_file()):
        outputs.append({
            "path": path.relative_to(work_dir).as_posix(),
            "bytes": path.stat().st_size,
            "sha256": sha256_file(path),
        })
    return outputs


def system_taskkill():
    """Absolute path of taskkill.exe in the Windows system folder.

    A bare "taskkill" would run a taskkill.exe from the current directory first
    unless NoDefaultCurrentDirectoryInExePath is set. SystemRoot is not used
    because the environment can be changed by the caller.
    """
    import ctypes
    buffer = ctypes.create_unicode_buffer(260)
    length = ctypes.windll.kernel32.GetSystemDirectoryW(buffer, len(buffer))
    if not 0 < length < len(buffer):
        raise OSError("cannot find the Windows system directory")
    return os.path.join(buffer.value, "taskkill.exe")


def kill_tree(proc):
    try:
        if os.name == "nt":
            subprocess.run([system_taskkill(), "/T", "/F", "/PID", str(proc.pid)],
                           shell=False, capture_output=True, timeout=30)
        else:
            os.killpg(proc.pid, signal.SIGKILL)
    except (OSError, subprocess.SubprocessError):
        pass
    try:
        proc.kill()
    except OSError:
        pass
    try:
        proc.wait(timeout=10)
    except subprocess.TimeoutExpired:
        pass


def read_version(resolved, version_args):
    try:
        proc = subprocess.run(
            [resolved, *version_args], shell=False, capture_output=True,
            text=True, timeout=30, encoding="utf-8", errors="replace")
        text = ((proc.stdout or "") + (proc.stderr or "")).strip()[:500]
        return (text or None), (None if text else "empty output")
    except subprocess.TimeoutExpired:
        return None, "version command timed out"
    except (OSError, subprocess.SubprocessError) as exc:
        return None, f"{type(exc).__name__}: {exc}"


def split_argv(argv):
    if "--" in argv:
        i = argv.index("--")
        return argv[:i], argv[i + 1:]
    return argv, []


def main(argv=None):
    own, command = split_argv(list(sys.argv[1:] if argv is None else argv))
    parser = argparse.ArgumentParser(
        description="Run one tool without a shell and record it in manifest.jsonl.",
        epilog="Put the tool command after `--`. Use --version-arg=--version.")
    parser.add_argument("--work-dir", required=True)
    parser.add_argument("--id", required=True)
    parser.add_argument("--timeout", type=float, default=1800)
    parser.add_argument("--cwd")
    parser.add_argument("--version-arg", action="append", default=[])
    args = parser.parse_args(own)

    def fail(message):
        print(f"error: {message}", file=sys.stderr)
        return 2

    if not command:
        return fail("missing COMMAND after --")
    if not ID_PATTERN.match(args.id):
        return fail("invalid --id (allowed: [A-Za-z0-9][A-Za-z0-9._-]{0,63})")
    if args.timeout <= 0:
        return fail("--timeout must be positive")
    cwd = Path(args.cwd) if args.cwd else Path.cwd()
    if not cwd.is_dir():
        return fail(f"--cwd is not a directory: {args.cwd}")
    work_dir = Path(args.work_dir).resolve()
    run_dir = work_dir / "runs" / args.id
    if run_dir.exists():
        return fail(f"run already exists: {run_dir}")
    run_dir.mkdir(parents=True)

    resolved = find_executable(command[0])
    started = utc_now()
    entry = {
        "id": args.id, "argv": command, "resolved": resolved,
        "cwd": str(cwd.resolve()), "tool_version": None,
        "started_at": iso(started), "ended_at": None,
        "duration_seconds": None, "exit_code": None, "timed_out": False,
        "status": "completed", "platform": sys.platform, "outputs": [],
        "windows_batch": bool(resolved) and os.name == "nt"
        and os.path.splitext(resolved)[1].lower() in (".bat", ".cmd"),
    }
    exit_code = 0
    t0 = time.monotonic()
    if resolved is None:
        entry["status"], exit_code = "not_found", NOT_FOUND_CODE
        print(f"error: command not found: {command[0]}", file=sys.stderr)
    else:
        if args.version_arg:
            version, reason = read_version(resolved, args.version_arg)
            entry["tool_version"] = version
            if reason:
                entry["tool_version_error"] = reason
        t0 = time.monotonic()
        started = utc_now()
        entry["started_at"] = iso(started)
        kwargs = {}
        if os.name != "nt":
            kwargs["start_new_session"] = True
        try:
            with open(run_dir / "stdout.txt", "wb") as out, \
                    open(run_dir / "stderr.txt", "wb") as err:
                proc = subprocess.Popen(
                    [resolved, *command[1:]], shell=False, stdout=out,
                    stderr=err, stdin=subprocess.DEVNULL, cwd=str(cwd), **kwargs)
                try:
                    exit_code = proc.wait(timeout=args.timeout)
                except subprocess.TimeoutExpired:
                    kill_tree(proc)
                    entry["timed_out"], entry["status"] = True, "timeout"
                    exit_code = TIMEOUT_CODE
        except OSError as exc:
            entry["status"], exit_code = "error", 1
            entry["error"] = f"{type(exc).__name__}: {exc}"
            print(f"error: {exc}", file=sys.stderr)

    entry["duration_seconds"] = round(time.monotonic() - t0, 3)
    entry["ended_at"] = iso(utc_now())
    entry["exit_code"] = exit_code
    entry["outputs"] = collect_outputs(work_dir, run_dir)
    line = json.dumps(entry, ensure_ascii=False, sort_keys=True)
    with open(work_dir / "manifest.jsonl", "a", encoding="utf-8", newline="\n") as handle:
        handle.write(line + "\n")
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
