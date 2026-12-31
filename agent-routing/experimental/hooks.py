"""Runtime hook adapter.

The trace hook keeps its policy and persistence in the caller's store. The compact hooks open no store.
"""

import hashlib
import json
import os
import re
import shlex
import sys
from pathlib import Path


SKILL_TRACE_ID = "skill-trace"
COMPACT_KEEP_ID = "compact-keep"
PRECOMPACT_MAX = 1500
SESSION_CONTEXT_MAX = 600
DISABLE_ENV = "AGENT_HOOKS_DISABLED"
MAX_INPUT = 1024 * 1024
HOOK_TIMEOUT = 10
# Exit 0 when the script is missing without shell syntax: Git Bash, cmd or PowerShell may run the command.
# Keep this free of double quotes, $, backticks, ! and %.
_IF_PRESENT = ("import os,runpy,sys; del sys.argv[0]; "
               "os.path.isfile(sys.argv[0]) and runpy.run_path(sys.argv[0], run_name='__main__')")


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


def config(runtime, script: Path, events="trace"):
    if runtime not in ("codex", "claude"):
        raise ValueError("unsupported runtime")
    if events not in ("trace", "compact"):
        raise ValueError("unsupported events")
    guard = f'-c "{_IF_PRESENT}" ' if runtime == "claude" and events == "compact" else ""
    command = f"{_python()} -I -B {guard}{_quote_path(script)} hook {runtime}"
    handler = {"type": "command", "command": command, "timeout": HOOK_TIMEOUT}
    if runtime == "codex" and os.name == "nt":
        handler["commandWindows"] = command
    if events == "compact":
        start = {"matcher": "compact", "hooks": [handler.copy()]}
        if runtime == "codex":
            return {"hooks": {"SessionStart": [start]}}
        return {"hooks": {"PreCompact": [{"hooks": [handler.copy()]}], "SessionStart": [start]}}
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


_PRECOMPACT = ("압축 요약에 다음을 빠짐없이 보존하세요. (1) 사용자의 요구사항과 승인·거절·정정 발화(가능하면 원문 그대로) "
               "(2) 확정된 결정과 이유 (3) 작업 계획과 항목별 상태 (4) 실행한 검증 명령과 결과(통과·실패 수, 미검증 항목) "
               "(5) 수정했거나 수정 중인 파일 경로 (6) 실패한 접근과 원인, 기각한 대안과 이유, 현재 결론에 반하는 근거 "
               "(7) 미완료 항목, 차단 요소, 다음 행동. "
               "확인된 사실과 추론·미확인 사항을 구분하세요. 작업 상태 파일: {state}")
_SESSION = ("대화가 압축됐습니다. 이전에 읽은 파일 내용은 요약에 남아 있지 않을 수 있습니다. "
            "이어서 작업하기 전에 작업 상태 파일 {state}의 active_group·active_task·next_action과, "
            ".agent/config.yaml의 paths.plan이 가리키는 PLAN에서 해당 그룹을 다시 읽으세요. "
            "파일을 편집하기 전에는 대상 파일을 다시 읽으세요.")


def find_project(cwd):
    """Nearest dir at or above cwd holding .agent/state.yaml; stops at a .git boundary."""
    if not isinstance(cwd, str) or not cwd:
        return None
    try:
        current = Path(cwd)
        if not current.is_absolute() or not current.is_dir():
            return None
        for directory in (current, *current.parents):
            if (directory / ".agent" / "state.yaml").is_file():
                return directory
            if (directory / ".git").exists():
                return None
    except OSError:
        return None
    return None


def compact_message(template, limit, state):
    """Fill the template; fall back to a relative state path for control chars or overflow."""
    text = template.format(state=state)
    if any(ord(c) < 32 or ord(c) == 127 for c in state) or len(text) > limit:
        text = template.format(state=".agent/state.yaml")
    return text


def compact(runtime, payload):
    """stdout text for PreCompact/SessionStart; empty when nothing applies.

    Uses no store and writes nothing.
    """
    if not isinstance(payload, dict) or payload.get("agent_id") or runtime not in ("codex", "claude"):
        return ""
    event = payload.get("hook_event_name")
    if event == "PreCompact":
        if runtime != "claude":
            return ""
        template, limit = _PRECOMPACT, PRECOMPACT_MAX
    elif event == "SessionStart" and payload.get("source") == "compact":
        template, limit = _SESSION, SESSION_CONTEXT_MAX
    else:
        return ""
    root = find_project(payload.get("cwd"))
    if root is None:
        return ""
    message = compact_message(template, limit, str(root / ".agent" / "state.yaml"))
    if event == "PreCompact":
        return message
    return json.dumps(_context(event, message), ensure_ascii=True) + "\n"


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

    hook_id = SKILL_TRACE_ID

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
        event = payload.get("hook_event_name") if isinstance(payload, dict) else None
        if event == "PostToolBatch":
            # Sessions holding older settings still send this; opening the store would create the trace DB.
            return ""
        if event in ("PreCompact", "SessionStart"):
            hook_id = COMPACT_KEEP_ID
        if _disabled(hook_id, environ):
            note(f"{hook_id}: disabled by {DISABLE_ENV}")
            return ""
        if not isinstance(payload, dict):
            note(f"{hook_id}: invalid input, skipped")
            return ""
        if hook_id == COMPACT_KEEP_ID:
            return compact(runtime, payload)
        with open_store() as store:
            result = handle(runtime, payload, store, script)
        return json.dumps(result, ensure_ascii=True) + "\n"
    except Exception as exc:
        note(f"{hook_id}: {type(exc).__name__}, skipped")
        return ""
