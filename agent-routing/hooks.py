"""Runtime hook adapter; policy and persistence live in the caller's store."""

import hashlib
import json
import os
import re
import shlex
import sys
from pathlib import Path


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
    handler = {"type": "command", "command": command}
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
