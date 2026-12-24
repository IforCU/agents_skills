#!/usr/bin/env python3
"""Install user-level Codex, Claude Code, and Gemini delegation guidance."""

import argparse
from codecs import BOM_UTF8
from contextlib import ExitStack, contextmanager
from dataclasses import dataclass
from datetime import UTC, datetime
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shlex
import stat
import sys
import tempfile


SOURCE = Path(__file__).resolve().parent / "agent-routing"
EXPERIMENTAL = SOURCE / "experimental"
STATE = Path("agent-routing/installed.json")
OVERRIDES = Path("agent-routing/models.local.json")
LOCK = Path("agent-routing/install.lock")
MARKERS = re.compile(rb"(?m)^<!-- agent-routing:(begin|end) -->(?=\r?$)")
HOOK_DIR = Path("agent-routing/hooks")
HOOK_FILES = ("harness.py", "hooks.py")
HOOK_SETTINGS = {"claude": "settings.json", "codex": "hooks.json"}
HOOK_EVENTS = {"claude": ("PreCompact", "PostToolBatch", "SessionStart"), "codex": ("SessionStart",)}
HOOK_NAMES = {"claude": "compact-keep, compact-checkpoint", "codex": "compact-keep"}
HOOK_COMMAND = re.compile(r"""harness\.py["']?\s+hook\s+(claude|codex)\b""")
ROLES = ("main", "standard", "light")
WORKERS = {
    "standard": "범위와 완료 기준이 정해진 구현, 기술 조사, 화면·브라우저 검증을 수행한다.",
    "light": "정해진 추출·변환, 반복 작업, 지정된 테스트와 명세가 분명한 소규모 변경을 수행한다.",
}
REVIEW_RUNTIMES = ("codex", "claude", "gemini")
REVIEWERS = {
    "reviewer": ("independent-reviewer",
                 "메인이 지정한 계획이나 변경을 새 맥락에서 재현 중심으로 검토한다. 메인이 명시적으로 지정할 때만 호출한다."),
    "direction": ("direction-checker",
                  "며칠 이어지는 작업이 승인된 목표를 향하는지 점검한다. 메인이 명시적으로 지정할 때만 호출한다."),
}
EFFORTS = {
    "codex": {"minimal", "low", "medium", "high", "xhigh", "max", "ultra"},
    "claude": {"low", "medium", "high", "xhigh", "max"},
    "gemini": {"low", "medium", "high", "xhigh"},
}
SHARED = (("{{CORE_BEHAVIORAL_POLICY}}", "behavior.md"), ("{{SKILL_ROUTER}}", "skills.md"),
          ("{{APPLICATION_OPTIMIZATION}}", "optimization.md"))
# Claude Code loads the user CLAUDE.md into custom subagents, so their bodies point to it
# instead of repeating the shared sections. Codex keeps them until subagent loading of
# AGENTS.md is documented.
INHERITED = {
    "claude": "공통 행동 원칙, Skill Router, Application Optimization은 함께 로드되는 사용자 지침(CLAUDE.md)의 내용을 따른다.",
}


class RoutingError(Exception):
    pass


@dataclass(frozen=True)
class File:
    data: bytes
    mode: int


@dataclass(frozen=True)
class Change:
    path: Path
    before: File | None
    after: bytes | None  # None removes the file.


@dataclass(frozen=True)
class Plan:
    runtime: str
    root: Path
    instruction: Path
    models: dict[str, dict[str, str]]
    changes: list[Change]
    update_reasons: list[str]
    notes: list[str]
    hook_events: tuple[str, ...] = ()
    hook_settings: Path | None = None
    hook_disabled: bool = False


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def json_bytes(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def read_json(data: bytes, path: Path) -> dict:
    try:
        value = json.loads(data.decode("utf-8-sig"))
    except (UnicodeError, json.JSONDecodeError) as error:
        raise RoutingError(f"유효한 UTF-8 JSON이 필요합니다. {path}") from error
    if not isinstance(value, dict):
        raise RoutingError(f"JSON 객체가 필요합니다. {path}")
    return value


def profile_root(runtime: str) -> Path:
    variable, default = {
        "codex": ("CODEX_HOME", Path(".codex")),
        "claude": ("CLAUDE_CONFIG_DIR", Path(".claude")),
        "gemini": ("AGENT_ROUTING_GEMINI_DIR", Path(".gemini") / "config"),
    }[runtime]
    configured = os.environ.get(variable)
    root = Path(configured).expanduser() if configured else Path.home() / default
    return Path(os.path.abspath(root))


def check_path(root: Path, relative: Path, *, directory: bool) -> os.stat_result | None:
    current = root
    parts = relative.parts
    for index in range(len(parts) + 1):
        try:
            info = current.lstat()
        except FileNotFoundError:
            return None
        reparse_point = getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
        valid_type = stat.S_ISDIR if index < len(parts) or directory else stat.S_ISREG
        if reparse_point or not valid_type(info.st_mode):
            raise RoutingError(f"일반 파일 또는 폴더가 필요합니다. 링크는 지원하지 않습니다. {current}")
        if index < len(parts):
            current /= parts[index]
    return info


def read_file(root: Path, relative: Path) -> File | None:
    info = check_path(root, relative, directory=False)
    if info is None:
        return None
    return File((root / relative).read_bytes(), stat.S_IMODE(info.st_mode))


def ensure_directory(root: Path, relative: Path) -> Path:
    path = root / relative
    if check_path(root, relative, directory=True) is None:
        path.mkdir(mode=0o700, parents=True, exist_ok=True)
        check_path(root, relative, directory=True)
    return path


def runtime_roles(runtime: str) -> tuple[str, ...]:
    return ROLES + (tuple(REVIEWERS) if runtime in REVIEW_RUNTIMES else ())


def load_models(runtime: str, root: Path, defaults: dict) -> dict[str, dict[str, str]]:
    roles = runtime_roles(runtime)
    local = read_file(root, OVERRIDES)
    overrides = read_json(local.data, root / OVERRIDES) if local else {}
    if overrides.keys() - set(roles):
        raise RoutingError(f"역할은 {', '.join(roles)} 중에서 지정하세요. {root / OVERRIDES}")

    models = {}
    for role in roles:
        changes = overrides.get(role, {})
        if not isinstance(changes, dict) or changes.keys() - {"model", "effort"}:
            raise RoutingError(f"{role}에는 model, effort를 지정할 수 있습니다. {root / OVERRIDES}")
        config = defaults[runtime][role] | changes
        model, effort = config["model"], config["effort"]
        if (not isinstance(model, str) or not model or model.startswith("-")
                or any(character.isspace() or not character.isprintable() for character in model)):
            raise RoutingError(f"{runtime}/{role}의 model에 모델 ID 또는 별칭을 지정하세요.")
        if runtime == "gemini" and role != "main" and model not in {"inherit", "flash", "pro"}:
            raise RoutingError(f"{runtime}/{role}의 model 허용값은 inherit, flash, pro입니다.")
        efforts = {"inherit"} if runtime == "gemini" and role != "main" else EFFORTS[runtime]
        if not isinstance(effort, str) or effort not in efforts:
            accepted = ", ".join(sorted(efforts))
            raise RoutingError(f"{runtime}/{role}의 effort 허용값은 {accepted}입니다.")
        models[role] = config
    return models


def worker_name(runtime: str, role: str) -> str:
    if role in REVIEWERS:
        return REVIEWERS[role][0]
    return f"{role}_worker" if runtime == "codex" else f"{role}-worker"


def read_template(name: str, *, inherited: str | None = None) -> str:
    """Fill the shared sections, or replace them with a pointer to inherited guidance."""
    path = SOURCE / name
    template = path.read_text(encoding="utf-8").strip()
    for index, (token, filename) in enumerate(SHARED):
        source = SOURCE / filename
        content = source.read_text(encoding="utf-8").strip()
        if not content:
            raise RoutingError(f"공통 지침이 비어 있습니다. {source}")
        if template.count(token) != 1:
            raise RoutingError(f"{token} 토큰이 정확히 하나 필요합니다. {path}")
        if inherited is not None:
            content = inherited if index == 0 else ""
        template = template.replace(token, content)
    if inherited is not None:
        template = re.sub(r"\n{3,}", "\n\n", template)
    return template


def render_agent(runtime: str, name: str, description: str, config: dict, prompt: str,
                 *, reviewer: bool = False) -> tuple[Path, bytes]:
    model, effort = config["model"], config["effort"]
    if runtime == "codex":
        fields = {
            "name": name, "description": description, "model": model,
            "model_reasoning_effort": effort, "developer_instructions": prompt,
        }
        body = "".join(f"{key} = {json.dumps(value, ensure_ascii=False)}\n"
                       for key, value in fields.items())
        path = Path(f"agents/{name}.toml")
    else:
        fields = {"name": name, "description": description, "model": model}
        if runtime == "claude":
            fields["effort"] = effort
        header = "".join(f"{key}: {json.dumps(value, ensure_ascii=False)}\n"
                         for key, value in fields.items())
        if runtime == "gemini":
            options = "mainAgent: false\nsubagent: true"
        else:
            options = "disallowedTools: Agent, Edit, Write, NotebookEdit" if reviewer else "disallowedTools: Agent"
        body = f"---\n{header}{options}\n---\n\n{prompt}\n"
        path = Path(f"agents/{name}.md")
    return path, body.encode("utf-8")


def render_workers(runtime: str, models: dict) -> dict[Path, bytes]:
    template = read_template("worker.md", inherited=INHERITED.get(runtime))
    workers = {}
    for role, description in WORKERS.items():
        name = worker_name(runtime, role)
        prompt = template.replace("{{ROLE_INSTRUCTIONS}}", description)
        path, body = render_agent(runtime, name, description, models[role], prompt)
        workers[path] = body
    return workers | render_reviewers(runtime, models)


def render_reviewers(runtime: str, models: dict) -> dict[Path, bytes]:
    """Reviewers use the piloted prompts as written instead of the worker template."""
    if runtime not in REVIEW_RUNTIMES:
        return {}
    reviewers = {}
    for role, (name, description) in REVIEWERS.items():
        prompt = read_section(f"reviewers/{name}.md")
        path, body = render_agent(runtime, name, description, models[role], prompt, reviewer=True)
        reviewers[path] = body
    return reviewers


def read_section(name: str) -> str:
    path = SOURCE / name
    content = path.read_text(encoding="utf-8").strip()
    if not content:
        raise RoutingError(f"지침이 비어 있습니다. {path}")
    return content


def render_policy(runtime: str) -> bytes:
    policy = read_template("policy.md")
    token = "{{INDEPENDENT_REVIEW}}"
    if policy.count(token) != 1:
        raise RoutingError(f"{token} 토큰이 정확히 하나 필요합니다. {SOURCE / 'policy.md'}")
    policy = policy.replace(token, read_section("review.md") if runtime in REVIEW_RUNTIMES else "").strip()
    for role, (name, _) in REVIEWERS.items():
        policy = policy.replace(f"{{{{{role.upper()}}}}}", name)
    for role in WORKERS:
        policy = policy.replace(f"{{{{{role.upper()}_WORKER}}}}", worker_name(runtime, role))
    native = {
        "codex": "Codex의 커스텀 에이전트를 이름으로 호출하고, 지원되는 경우 전체 이력 전달을 끈다.",
        "claude": "Claude Code의 Agent 도구로 커스텀 워커를 지정해 일반 서브에이전트로 호출한다.",
        "gemini": "Antigravity의 invoke_subagent 도구로 이름을 지정해 커스텀 워커를 호출한다.",
    }
    return (f"<!-- agent-routing:begin -->\n{policy}\n\n{native[runtime]}\n"
            "<!-- agent-routing:end -->").encode("utf-8")


def split_policy(data: bytes, path: Path) -> tuple[bytes, bytes | None, bytes]:
    try:
        data.decode("utf-8-sig")
    except UnicodeError as error:
        raise RoutingError(f"기존 지침 파일에 UTF-8 인코딩이 필요합니다. {path}") from error
    without_bom = data.removeprefix(BOM_UTF8)
    markers = list(MARKERS.finditer(without_bom))
    if not markers:
        return data, None, b""
    if [marker[1] for marker in markers] != [b"begin", b"end"]:
        raise RoutingError(f"위임 정책 표시가 손상되었거나 중복되었습니다. {path}")
    offset = len(data) - len(without_bom)
    start, end = markers[0].start() + offset, markers[1].end() + offset
    return data[:start], data[start:end], data[end:]


def merge_policy(data: bytes, parts: tuple, policy: bytes) -> bytes:
    before, old, after = parts
    if old is not None and old.replace(b"\r\n", b"\n") == policy:
        return data
    newline = b"\r\n" if b"\r\n" in data else b"\n"
    policy = policy.replace(b"\n", newline)
    if old is not None:
        return before + policy + after
    if before.removeprefix(BOM_UTF8) and not before.endswith(newline * 2):
        before += newline if before.endswith(newline) else newline * 2
    return before + policy + newline


def remove_policy(data: bytes, parts: tuple) -> bytes | None:
    """Remove the managed block and the separators merge_policy added; None if nothing remains."""
    before, _, after = parts
    newline = b"\r\n" if b"\r\n" in data else b"\n"
    after = after.removeprefix(newline)
    if after.strip():
        result = before + after
    else:
        body = before.rstrip(b"\r\n")
        result = body + newline if body.removeprefix(BOM_UTF8) else body
    return result if result.removeprefix(BOM_UTF8).strip() else None


def classify(data: bytes | None, desired: bytes, recorded: str | None) -> str:
    """current: equals this version; recorded: equals the installed version; modified: neither."""
    if data is None:
        return "missing"
    if data == desired:
        return "current"
    if recorded is not None and digest(data) == recorded:
        return "recorded"
    return "modified"


def reviewer_paths(workers: dict) -> set[Path]:
    return {path for path in workers if path.stem in {name for name, _ in REVIEWERS.values()}}


def validate_state(data: bytes, path: Path, instructions: tuple[Path, ...], workers: dict,
                   scripts: dict, runtime: str) -> dict:
    state = read_json(data, path)
    hashes = state.get("hashes")
    version = state.get("version")
    hooks = state.get("hooks")
    expected = {"policy", *(worker.as_posix() for worker in workers)}
    optional = {worker.as_posix() for worker in reviewer_paths(workers)}  # absent in records written before reviewers
    valid = version in (1, 2) and (version == 2) == ("hooks" in state)
    if valid and hooks is not None and runtime not in HOOK_SETTINGS:
        valid = False
    if valid and hooks is not None:
        events = hooks.get("events") if isinstance(hooks, dict) else None
        expected |= {script.as_posix() for script in scripts}
        valid = (isinstance(hooks, dict)
                 and hooks.keys() == {"settings", "command", "events", "created_settings"}
                 and hooks["settings"] == HOOK_SETTINGS[runtime]
                 and isinstance(hooks["command"], str) and bool(hooks["command"])
                 and isinstance(events, list) and bool(events)
                 and all(isinstance(event, str) for event in events)
                 and isinstance(hooks["created_settings"], bool))
    if (not valid or state.get("instruction") not in [p.name for p in instructions]
            or not isinstance(hashes, dict) or not expected - optional <= hashes.keys() <= expected
            or not all(isinstance(value, str) and re.fullmatch(r"[a-f0-9]{64}", value)
                       for value in hashes.values())):
        raise RoutingError(f"설치 기록이 손상되었거나 지원하지 않는 형식입니다. {path}")
    return state


def hook_scripts() -> dict[Path, bytes]:
    """Hook scripts copied into the profile so commands never point at the repository."""
    return {HOOK_DIR / name: (EXPERIMENTAL / name).read_bytes() for name in HOOK_FILES}


def hook_config(runtime: str, root: Path) -> dict:
    """Single source of the command format: the repository's hooks.config for the profile copy."""
    path = EXPERIMENTAL / "hooks.py"
    spec = importlib.util.spec_from_file_location("agent_routing_hook_config", path)
    module = importlib.util.module_from_spec(spec)
    previous, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    try:
        spec.loader.exec_module(module)
        return module.config(runtime, root / HOOK_DIR / "harness.py", "compact")
    except ValueError as error:
        raise RoutingError("Hook 명령을 만들 수 없습니다. 공백·특수문자가 없는 경로의 Python으로 실행하거나 "
                           f"--no-hooks로 Hook을 제외하세요. ({error})") from error
    finally:
        sys.dont_write_bytecode = previous


def hook_group_kind(group: object, wanted: list, recorded: str | None) -> str:
    if group in wanted:
        return "current"
    handlers = group.get("hooks") if isinstance(group, dict) else None
    if not isinstance(handlers, list):
        return "user"
    if (recorded is not None and handlers
            and all(isinstance(handler, dict) and handler.get("command") == recorded for handler in handlers)):
        return "recorded"
    for handler in handlers:
        if isinstance(handler, dict) and any(
                isinstance(handler.get(key), str) and HOOK_COMMAND.search(handler[key])
                for key in ("command", "commandWindows")):
            return "conflict"
    return "user"


def read_settings(file: File | None, path: Path, events: tuple[str, ...]) -> dict:
    obj = {} if file is None else read_json(file.data, path)
    hooks = obj.get("hooks", {})
    if not isinstance(hooks, dict):
        raise RoutingError(f"hooks는 객체여야 합니다. {path}")
    for event in events:
        if not isinstance(hooks.get(event, []), list):
            raise RoutingError(f"hooks.{event}는 배열이어야 합니다. {path}")
    return obj


def merge_settings(obj: dict, file: File | None, desired: dict | None, events: tuple[str, ...],
                   recorded: str | None, *, remove: bool, created: bool,
                   conflict) -> tuple[bool, bytes | None, bool, bool, bool]:
    """Return (changed, data, missing, recorded_found, unmanaged_kept); data None with changed deletes the file.

    Removal only touches groups the installer owns; manual registrations stay and are reported.
    An event that only the install record names is obsolete: it is treated as removal.
    """
    hooks = obj.get("hooks", {})
    new_hooks = dict(hooks)
    conflicts = missing = found = unmanaged = False
    for event in events:
        wanted = desired["hooks"].get(event, []) if desired else []
        obsolete = desired is not None and event not in desired["hooks"]
        kept, has_current = [], False
        for group in hooks.get(event, []):
            kind = hook_group_kind(group, wanted, recorded)
            if kind == "current" and not has_current:
                has_current = True
                if not remove:
                    kept.append(group)
            elif kind == "user":
                kept.append(group)
            elif kind == "recorded":
                found = True
            elif kind == "conflict" and (remove or obsolete):
                kept.append(group)
                unmanaged = True
            elif not (kind == "current" and remove):
                conflicts = True
        if wanted and not has_current:
            missing = True
        result = kept + ([] if remove or has_current else wanted)
        if result:
            new_hooks[event] = result
        else:
            new_hooks.pop(event, None)
    if conflicts:
        conflict()
    new = dict(obj)
    if new_hooks != hooks:
        if new_hooks:
            new["hooks"] = new_hooks
        else:
            new.pop("hooks", None)
    if file is not None and remove and not new and created:
        return True, None, missing, found, unmanaged
    if file is not None and new == obj or file is None and not new:
        return False, None, missing, found, unmanaged
    text = json.dumps(new, ensure_ascii=False, indent=2) + "\n"
    if file is not None and b"\r\n" in file.data:
        text = text.replace("\n", "\r\n")
    data = text.encode("utf-8")
    if file is not None and file.data.startswith(BOM_UTF8):
        data = BOM_UTF8 + data
    return True, data, missing, found, unmanaged


def plan_target(runtime: str, root: Path, defaults: dict, *,
                force: bool = False, uninstall: bool = False, hooks: bool = True) -> Plan:
    models = load_models(runtime, root, defaults)
    workers = render_workers(runtime, models)
    settings = Path(HOOK_SETTINGS[runtime]) if runtime in HOOK_SETTINGS else None
    scripts = hook_scripts() if settings is not None else {}
    policy = render_policy(runtime)
    instructions = ((Path("AGENTS.override.md"), Path("AGENTS.md")) if runtime == "codex"
                    else (Path("GEMINI.md" if runtime == "gemini" else "CLAUDE.md"),))
    current = {path: read_file(root, path)
               for path in (*instructions, *workers, *scripts, *((settings,) if settings else ()), STATE)}
    active = next((path for path in instructions[:-1]
                   if current[path] and current[path].data.removeprefix(BOM_UTF8).strip()),
                  instructions[-1])
    state = (validate_state(current[STATE].data, root / STATE, instructions, workers, scripts, runtime)
             if current[STATE] else None)
    previous = Path(state["instruction"]) if state else None
    hashes = state["hashes"] if state else {}
    recorded_hooks = state.get("hooks") if state else None
    desired: dict[Path, bytes | None] = {}
    update_reasons: list[str] = []
    notes: list[str] = []

    def modified(message: str) -> None:
        if not force:
            option = "--uninstall --force" if uninstall else "--update --force"
            raise RoutingError(f"{message} 백업 후 저장소 버전으로 처리하려면 {option}를 사용하세요.")
        notes.append(f"백업 후 {'제거' if uninstall else '교체'}  {message}")

    if previous is not None and previous != active and not uninstall:
        update_reasons.append(f"활성 지침 파일이 {previous}에서 {active}(으)로 바뀌어 현재 정책이 적용되지 않습니다. "
                              f"정책을 {active}(으)로 옮깁니다.")
    # A reviewer file missing from the record belongs to the user, so --force never replaces or removes it.
    unrecorded = {path for path in reviewer_paths(workers) if path.as_posix() not in hashes}
    foreign = {path for path in unrecorded if current[path] and (state or current[path].data != workers[path])}
    clashes = sorted(str(root / path) for path in foreign if current[path].data != workers[path])
    if clashes and not uninstall:
        raise RoutingError(f"설치 기록에 없는 파일이 검토자와 이름이 같아 설치하지 않습니다. {', '.join(clashes)} "
                           "파일 이름과 머리말의 name을 함께 바꾸거나 agents 폴더 밖으로 옮긴 뒤 다시 실행하세요.")

    for path in instructions:
        data = current[path].data if current[path] else b""
        parts = split_policy(data, root / path)
        block = parts[1]
        recorded = hashes.get("policy") if path == previous else None
        normalized = block.replace(b"\r\n", b"\n") if block is not None else None
        if classify(normalized, policy, recorded) == "modified":
            modified(f"관리 구간이 수동으로 변경되었거나 설치 기록과 다릅니다. {root / path}")
        if path == active and not uninstall:
            if block is None and path == previous:
                update_reasons.append(f"설치된 정책 구간이 없어 다시 넣습니다. {root / path}")
            desired[path] = merge_policy(data, parts, policy)
        elif block is not None:
            desired[path] = remove_policy(data, parts)

    for path, data in workers.items():
        installed = current[path]
        if uninstall and path in foreign:
            notes.append(f"설치 기록에 없는 파일은 남깁니다. {root / path}")
            continue
        kind = classify(installed.data if installed else None, data, hashes.get(path.as_posix()))
        if kind == "missing":
            if state and not uninstall:
                update_reasons.append(f"{'새 검토자를 설치합니다.' if path in unrecorded else '설치된 워커가 없어 다시 만듭니다.'} "
                                      f"{root / path}")
        elif kind == "modified":
            modified(f"워커 파일이 수동으로 변경되었거나 설치 기록과 다릅니다. {root / path}")
        if not uninstall:
            desired[path] = data
        elif kind != "missing":
            desired[path] = None

    remove = uninstall or not hooks
    hook_events: tuple[str, ...] = ()
    hook_disabled = False
    state_hooks = None
    if settings is not None and (not remove or uninstall or recorded_hooks is not None):
        wanted = None
        try:
            wanted = hook_config(runtime, root)
        except RoutingError:
            if not remove:
                raise
        command = wanted["hooks"][HOOK_EVENTS[runtime][-1]][0]["hooks"][0]["command"] if wanted else None
        events = tuple(wanted["hooks"]) if wanted else HOOK_EVENTS[runtime]
        recorded_events = tuple(recorded_hooks["events"]) if recorded_hooks else ()
        added = [event for event in events if event not in recorded_events]
        dropped = [event for event in recorded_events if event not in events]
        touched = (*events, *dropped)  # also clean up events an older or newer version registered
        scripts_missing = False
        for path, data in scripts.items():
            installed = current[path]
            kind = classify(installed.data if installed else None, data, hashes.get(path.as_posix()))
            if kind == "missing":
                scripts_missing = True
            elif kind == "modified":
                modified(f"Hook 스크립트가 수동으로 변경되었거나 설치 기록과 다릅니다. {root / path}")
            if not remove:
                desired[path] = data
            elif kind != "missing":
                desired[path] = None

        file = current[settings]
        obj = None
        try:
            obj = read_settings(file, root / settings, touched)
        except RoutingError:
            if not remove or recorded_hooks is not None:
                raise
        if obj is not None:
            created = recorded_hooks["created_settings"] if recorded_hooks else file is None
            changed, data, missing, found, unmanaged = merge_settings(
                obj, file, wanted, touched, recorded_hooks["command"] if recorded_hooks else None,
                remove=remove, created=created,
                conflict=lambda: modified(f"Hook 설정에 수동 등록되었거나 중복된 항목이 있습니다. {root / settings}"))
            if changed:
                desired[settings] = data
            if unmanaged:
                notes.append(f"설치기가 관리하지 않는 수동 등록 Hook 항목은 남깁니다. {root / settings}"
                             + (" Hook 스크립트는 지우므로 harness.py를 부르는 명령은 직접 지우세요. "
                                "그대로 두면 대화 압축이 막힐 수 있습니다." if remove else ""))
            hook_disabled = runtime == "claude" and not remove and obj.get("disableAllHooks") is True
            if not remove:
                state_hooks = {"settings": settings.as_posix(), "command": command,
                               "events": list(events), "created_settings": created}
                hook_events = events
                if state:
                    if recorded_hooks is None:
                        update_reasons.append(f"Hook({HOOK_NAMES[runtime]})을 새로 설치합니다.")
                    else:
                        if "PostToolBatch" in added:
                            update_reasons.append("Hook(compact-checkpoint, PostToolBatch)을 새로 더합니다.")
                        if dropped:
                            update_reasons.append(f"더는 쓰지 않는 Hook 시점을 지웁니다({', '.join(dropped)}).")
                        if recorded_hooks["command"] != command:
                            update_reasons.append("Hook 명령이 기록과 다릅니다. 저장소의 명령 형식, Python 경로 또는 "
                                                  "설치 위치가 바뀌어 새 명령으로 갱신합니다.")
                        elif scripts_missing or missing and not added:
                            update_reasons.append(f"설치된 Hook 설정 항목 또는 스크립트가 없어 다시 넣습니다. {root / settings}")
                        elif found and not dropped:
                            update_reasons.append(f"Hook 설정 항목이 저장소 버전과 다릅니다. {root / settings}")
            elif not uninstall and recorded_hooks is not None:
                update_reasons.append("Hook을 제거합니다(--no-hooks).")

    desired[STATE] = None if uninstall else json_bytes({
        "version": 1 if state and state["version"] == 1 and state_hooks is None else 2,
        "instruction": active.name,
        "hashes": {"policy": digest(policy), **{path.as_posix(): digest(data) for path, data in workers.items()},
                   **({path.as_posix(): digest(data) for path, data in scripts.items()} if state_hooks else {})},
        **({} if state and state["version"] == 1 and state_hooks is None else {"hooks": state_hooks}),
    })
    changes = [Change(path, current[path], data) for path, data in desired.items()
               if (current[path].data if current[path] else None) != data]
    return Plan(runtime, root, active, models, changes, update_reasons, notes,
                hook_events, root / settings if hook_events else None, hook_disabled)


def replace_file(root: Path, path: Path, data: bytes, mode: int) -> None:
    directory = ensure_directory(root, path.parent)
    descriptor, temporary_name = tempfile.mkstemp(prefix=".agent-routing-", dir=directory)
    temporary = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(data)
        temporary.chmod(mode)
        os.replace(temporary, root / path)
    finally:
        temporary.unlink(missing_ok=True)


@contextmanager
def install_lock(root: Path):
    ensure_directory(root, LOCK.parent)
    lock = root / LOCK
    try:
        stream = lock.open("x", encoding="utf-8")
    except FileExistsError as error:
        raise RoutingError(f"다른 설치가 실행 중이거나 잠금 파일이 남아 있습니다. {lock}") from error
    try:
        with stream:
            stream.write(f"{os.getpid()}\n")
        yield
    finally:
        lock.unlink()


def backup(plan: Plan) -> Path:
    destination = ensure_directory(plan.root, Path("agent-routing/backups"))
    timestamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ-")
    directory = Path(tempfile.mkdtemp(prefix=timestamp, dir=destination))
    entries = []
    for change in plan.changes:
        if read_file(plan.root, change.path) != change.before:
            raise RoutingError(f"설치 검토 중 파일이 변경되었습니다. {plan.root / change.path}")
        before_hash = None
        if change.before is not None:
            replace_file(directory, change.path, change.before.data, 0o600)
            before_hash = digest(change.before.data)
        after_hash = digest(change.after) if change.after is not None else None
        entries.append({"path": change.path.as_posix(), "before": before_hash, "after": after_hash})
    replace_file(directory, Path("manifest.json"), json_bytes(entries), 0o600)
    return directory


def apply_plans(plans: list[Plan]) -> None:
    applied = []
    for plan in plans:
        if plan.changes:
            print(f"[{plan.runtime}] 복구용 백업 {backup(plan)}")
    try:
        for plan in plans:
            for change in plan.changes:
                if read_file(plan.root, change.path) != change.before:
                    raise RoutingError(f"설치 검토 중 파일이 변경되었습니다. {plan.root / change.path}")
                if change.after is None:
                    (plan.root / change.path).unlink()
                else:
                    mode = change.before.mode if change.before else 0o600
                    replace_file(plan.root, change.path, change.after, mode)
                applied.append((plan.root, change))
    except BaseException:
        for root, change in reversed(applied):
            try:
                current = read_file(root, change.path)
                if (current is not None) if change.after is None else (current is None or current.data != change.after):
                    raise RoutingError("설치 후 다른 변경이 감지되었습니다.")
                if change.before is None:
                    (root / change.path).unlink()
                else:
                    replace_file(root, change.path, change.before.data, change.before.mode)
            except (OSError, RoutingError) as error:
                print(f"자동 복구 실패 {root / change.path} ({error})", file=sys.stderr)
        raise


def launch_command(plan: Plan) -> str:
    main = plan.models["main"]
    model, effort = main["model"], main["effort"]
    quoted = ("'" + model.replace("'", "''") + "'") if os.name == "nt" else shlex.quote(model)
    if plan.runtime == "codex":
        return f"codex --model {quoted} -c model_reasoning_effort={effort}"
    if plan.runtime == "gemini" and re.fullmatch(r"[A-Za-z0-9_./-]+", model):
        quoted = model
    executable = "agy" if plan.runtime == "gemini" else "claude"
    return f"{executable} --model {quoted} --effort {effort}"


def report(plan: Plan, *, preview: bool, uninstall: bool = False) -> None:
    print(f"[{plan.runtime}] 지침 {plan.root / plan.instruction}")
    if not uninstall:
        for role, config in plan.models.items():
            label = "메인" if role == "main" else worker_name(plan.runtime, role)
            print(f"  {label}  {config['model']} / {config['effort']}")
    for reason in plan.update_reasons:
        print(f"  확인 필요  {reason}")
    for note in plan.notes:
        print(f"  {note}")
    for change in plan.changes:
        action = "생성" if change.before is None else "삭제" if change.after is None else "갱신"
        print(f"  {action}{' 예정' if preview else ' 완료'}  {plan.root / change.path}")
    if not plan.changes:
        print("  제거할 설치 항목이 없습니다." if uninstall else "  설치 파일이 현재 설정과 일치합니다.")
    if plan.hook_events:
        print(f"  Hook  {HOOK_NAMES[plan.runtime]}  {', '.join(plan.hook_events)}  {plan.hook_settings}")
        if plan.runtime == "codex":
            print("  확인 필요  Codex는 새 세션에서 /hooks로 이 Hook을 신뢰해야 실행합니다. "
                  "정의가 바뀌면 다시 신뢰합니다.")
        if plan.hook_disabled:
            print(f"  확인 필요  settings.json에 disableAllHooks가 true라서 Hook이 실행되지 않습니다. {plan.hook_settings}")
    if not uninstall:
        print(f"  새 세션 명령  {launch_command(plan)}")


def verify_update_permission(plans: list[Plan], update: bool) -> None:
    if update:
        return
    for plan in plans:
        reasons = list(plan.update_reasons)
        if not reasons and any(change.path == STATE and change.before is not None for change in plan.changes):
            reasons.append("설치된 정책 또는 워커가 저장소 버전과 다릅니다.")
        if reasons:
            raise RoutingError(f"{' '.join(reasons)} --update로 적용하세요. {plan.root}")


def run(args: argparse.Namespace) -> int:
    targets = {"both": ("codex", "claude"), "all": ("codex", "claude", "gemini")}.get(args.target, (args.target,))
    roots = {runtime: profile_root(runtime) for runtime in targets}
    if len({root.resolve() for root in roots.values()}) != len(roots):
        raise RoutingError("각 대상의 사용자 설정 폴더를 서로 다르게 지정하세요.")
    defaults_path = SOURCE / "models.json"
    defaults = read_json(defaults_path.read_bytes(), defaults_path)
    options = {"force": args.force, "uninstall": args.uninstall, "hooks": not args.no_hooks}
    plans = [plan_target(runtime, roots[runtime], defaults, **options) for runtime in targets]
    permitted = args.update or args.uninstall

    pending = any(plan.changes for plan in plans)
    if args.check or args.dry_run or not pending:
        for plan in plans:
            report(plan, preview=True, uninstall=args.uninstall)
        if args.dry_run:
            verify_update_permission(plans, permitted)
        return int(args.check and pending)

    verify_update_permission(plans, permitted)
    with ExitStack() as locks:
        for root in sorted(roots.values()):
            locks.enter_context(install_lock(root))
        plans = [plan_target(runtime, roots[runtime], defaults, **options) for runtime in targets]
        verify_update_permission(plans, permitted)
        apply_plans(plans)
    for plan in plans:
        report(plan, preview=False, uninstall=args.uninstall)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Codex·Claude Code·Gemini 사용자 전역 위임 정책 설치")
    parser.add_argument("--target", choices=("codex", "claude", "gemini", "both", "all"), default="both", help="설치 대상")
    parser.add_argument("--dry-run", action="store_true", help="설치 예정 작업 확인")
    parser.add_argument("--update", action="store_true", help="기존 관리 항목의 새 버전 적용")
    parser.add_argument("--check", action="store_true", help="설치 파일과 현재 설정의 일치 여부 확인")
    parser.add_argument("--uninstall", action="store_true",
                        help="관리 구간, 워커, 설치 기록 제거 (models.local.json과 백업은 유지)")
    parser.add_argument("--no-hooks", action="store_true",
                        help="compact-keep·compact-checkpoint Hook 설치 제외 (이미 설치돼 있으면 --update와 함께 쓸 때 제거)")
    parser.add_argument("--force", action="store_true",
                        help="--update 또는 --uninstall과 함께 사용, 수동 변경된 관리 항목도 백업 후 교체·제거")
    args = parser.parse_args()
    if args.check and (args.update or args.dry_run or args.uninstall or args.force):
        parser.error("--check는 다른 실행 옵션과 함께 사용할 수 없습니다.")
    if args.uninstall and args.update:
        parser.error("--uninstall과 --update는 함께 사용할 수 없습니다.")
    if args.uninstall and args.no_hooks:
        parser.error("--uninstall은 Hook도 항상 함께 제거하므로 --no-hooks와 함께 사용할 수 없습니다.")
    if args.force and not (args.update or args.uninstall):
        parser.error("--force는 --update 또는 --uninstall과 함께 사용합니다.")
    try:
        return run(args)
    except (OSError, RoutingError, RuntimeError) as error:
        print(f"설치 확인 실패  {error}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("설치가 중단되었습니다.", file=sys.stderr)
        return 130


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    sys.exit(main())
