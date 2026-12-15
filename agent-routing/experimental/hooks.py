"""Runtime hook adapter; policy and persistence live in the caller's store."""

import hashlib
import json
import os
import re
import shlex
import sys
from pathlib import Path


SKILL_TRACE_ID = "skill-trace"
DISABLE_ENV = "AGENT_HOOKS_DISABLED"
MAX_INPUT = 1024 * 1024
HOOK_TIMEOUT = 10


def _quote_path(path):
    value = str(Path(path).absolute())
    # Restrict shell syntax equally on both platforms; never interpolate user input.
    if any(ord(c) < 32 or c in "'\"`$\n\r" for c in value):
        raise ValueError("unsafe command path")
    if os.name == "nt":
        return '"' + value.replace("\\", "/") + '"'
    return shlex.quote(value)


def _python():
    if os.name != "nt":
        return _quote_path(sys.executable)
    value = str(Path(sys.executable).absolute()).replace("\\", "/")
    if not all(c.isalnum() or c in "_./:-" for c in value):
        raise ValueError("Windows Python executable path must contain no spaces or shell metacharacters")
    return value


def config(runtime, script: Path):
    if runtime not in ("codex", "claude"):
        raise ValueError("unsupported runtime")
    command = f"{_python()} -I -B {_quote_path(script)} hook {runtime}"
    handler = {"type": "command", "command": command, "timeout": HOOK_TIMEOUT}
    if runtime == "codex" and os.name == "nt":
        handler["commandWindows"] = command
    matcher = "apply_patch" if runtime == "codex" else "Edit|Write|NotebookEdit|Agent"
    return {"hooks": {
        "UserPromptSubmit": [{"hooks": [handler.copy()]}],
        "PreToolUse": [{"matcher": matcher, "hooks": [handler.copy()]}],
        "Stop": [{"hooks": [handler.copy()]}],
    }}


def _key(runtime, payload):
    session = payload.get("session_id")
    turn = payload.get("turn_id") if runtime == "codex" else None
    if not isinstance(session, str) or not session or (runtime == "codex" and (not isinstance(turn, str) or not turn)):
        return None
    raw = json.dumps([runtime, session, turn], ensure_ascii=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode("ascii")).hexdigest()


def _context(event, message):
    return {"hookSpecificOutput": {"hookEventName": event, "additionalContext": message}}


def handle(runtime, payload: dict, store, script: Path):
    if runtime not in ("codex", "claude") or not isinstance(payload, dict) or payload.get("agent_id"):
        return {}
    event = payload.get("hook_event_name")
    if event not in ("UserPromptSubmit", "PreToolUse", "Stop"):
        return {}
    key = _key(runtime, payload)
    if key is None:
        return {}
    if event == "UserPromptSubmit":
        task = store.start(key)
        if not isinstance(task, str) or not re.fullmatch(r"[0-9a-f]{32}", task):
            return {}
        path = _quote_path(script)
        command = f"{_python()} -I -B {path}"
        return _context(event, f"작업 {task}. 목적·대상·산출물로 판단해 필요한 스킬만 기록하세요. "
                        f"명령 접두사는 {command} 입니다. "
                        f"select {task} NAME --policy mandatory --output 결과 --check 기준 "
                        f"(상황에 따라 conditional 또는 optional). "
                        f"load {task} NAME 경로/SKILL.md 로 지침을 읽거나 이미 읽었으면 Loaded를 기록하세요. "
                        f"record {task} NAME STATE --evidence 근거 (STATE는 Loaded, Applied, Verified, "
                        "Skipped, Failed 중 하나). 민감한 내용은 제외하세요.")
    if event == "PreToolUse":
        tool = payload.get("tool_name")
        supported = ("apply_patch",) if runtime == "codex" else ("Edit", "Write", "NotebookEdit", "Agent")
        if tool not in supported:
            return {}
    task = store.lookup(key)
    if not isinstance(task, str) or not re.fullmatch(r"[0-9a-f]{32}", task):
        return {}
    if event == "PreToolUse":
        issues = store.issues(task, "pre")
        notices = ["스킬 기록 확인: " + ", ".join(issues)] if issues else []
        if runtime == "claude" and payload.get("tool_name") == "Agent":
            notices.append("하위 에이전트에 필수·선택 스킬, 경로와 완료 기준을 전달하세요.")
        return _context(event, " ".join(notices)) if notices else {}
    active = payload.get("stop_hook_active", False)
    if not isinstance(active, bool) or active:
        return {}
    issues = store.issues(task, "stop")
    if issues and store.once(task):
        return {"decision": "block", "reason": "스킬 기록을 확인하세요: " + ", ".join(issues)}
    return {}


def _disabled(hook_id, environ):
    names = str(environ.get(DISABLE_ENV, "")).split(",")
    return hook_id in {name.strip().lower() for name in names}


def _read_limited(stream):
    """Return up to MAX_INPUT bytes, or None if longer; always read to EOF."""
    data = b""
    while len(data) <= MAX_INPUT:
        chunk = stream.read(MAX_INPUT + 1 - len(data))
        if not chunk:
            return data
        data += chunk
    while stream.read(65536):
        pass
    return None


def run_hook(runtime, stdin_binary, open_store, script: Path, environ=None, log=None):
    """Return text for stdout; empty means print nothing. Never raises (fail-open)."""
    environ = os.environ if environ is None else environ
    log = log or (lambda line: sys.stderr.write(line + "\n"))

    def note(line):
        try:
            log(line)
        except Exception:
            pass

    try:
        data = _read_limited(stdin_binary)
        if data is None:
            note(f"{SKILL_TRACE_ID}: input over 1 MiB, skipped")
            return ""
        try:
            payload = json.loads(data.decode("utf-8"))
        except Exception:
            payload = None
        # Compact events are not handled here yet; every event uses the same ID.
        hook_id = SKILL_TRACE_ID
        if _disabled(hook_id, environ):
            note(f"{hook_id}: disabled by {DISABLE_ENV}")
            return ""
        if not isinstance(payload, dict):
            note(f"{hook_id}: invalid input, skipped")
            return ""
        with open_store() as store:
            result = handle(runtime, payload, store, script)
        return json.dumps(result, ensure_ascii=True) + "\n"
    except Exception as exc:
        note(f"{SKILL_TRACE_ID}: {type(exc).__name__}, skipped")
        return ""
