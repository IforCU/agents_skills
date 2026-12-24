# Codex·Claude Code·Gemini 하위 에이전트 전역 설정

사용자 계정에 한 번 설치하면 새 프로젝트 세션에서도 메인과 두 워커가 [공통 행동 원칙](../../agent-routing/behavior.md)을 사용합니다. [작업 배정 지침](../../agent-routing/policy.md) · [워커 지침](../../agent-routing/worker.md) · [초기 모델 설정](../../agent-routing/models.json)

| 역할 | Codex | Claude Code | Gemini (Antigravity) |
| --- | --- | --- | --- |
| 메인 | GPT-6.2 Sol · `high` | Opus · `xhigh` | Gemini Helium · `high` |
| 표준 | `standard_worker` · GPT-6.1 Terra · `medium` | `standard-worker` · Sonnet · `medium` | `standard-worker` · `inherit` |
| 경량 | `light_worker` · GPT-6 Luna · `high` | `light-worker` · Haiku · `high` | `light-worker` · `inherit` |
| 독립 검토 | `independent-reviewer` · GPT-6.3 Astra · `high` | `independent-reviewer` · Opus · `xhigh` | `independent-reviewer` · `pro` |
| 방향 점검 | `direction-checker` · GPT-6.3 Astra · `high` | `direction-checker` · Opus · `xhigh` | `direction-checker` · `pro` |

## 공통 행동 원칙

설치기는 `agent-routing/behavior.md`를 각 도구의 메인 지침과 Codex·Gemini 워커 본문에 넣습니다. Claude Code 워커는 사용자 CLAUDE.md를 함께 로드하므로 그 파일의 지침을 따릅니다. 작업 배정과 최종 판단은 메인이 맡습니다. [Claude Code 하위 에이전트](https://code.claude.com/docs/en/sub-agents)

| 상황 | 기대하는 행동 |
| --- | --- |
| 사양에서 0을 허용하는데 사용자가 0을 결측값으로 처리하라고 제안함 | 사양과 실제 동작을 확인하고 0을 잃는 사례를 설명합니다. 요구사항 변경인지 확인할 때까지 기존 동작을 유지합니다. |
| 새 테스트가 이전 결론과 충돌함 | 반례와 기존 근거를 같은 기준으로 재검토하고, 결론이 달라지면 이유를 밝힙니다. |
| 보존 기간이 문서마다 달라 영구 삭제 범위가 달라짐 | 삭제를 보류합니다. 워커는 상충하는 근거를 메인에 전달하고 메인은 사용자에게 적용할 기준을 확인합니다. |
| 수정 위치와 올바른 표기가 명확한 오타가 있음 | 바로 수정하고 변경 결과를 확인합니다. |
| 로그에 테스트 3건 통과, 1건 건너뜀이 기록됨 | 통과한 범위와 검증하지 못한 범위를 구분해 보고합니다. |

공통 원칙은 `behavior.md`, [스킬 선택과 검증](skill-router.md)은 [skills.md](../../agent-routing/skills.md)에서 관리합니다. [optimization.md](../../agent-routing/optimization.md)의 Application Optimization 절(R0 점검, R1·R2 승격, 스킬이 없으면 R0 결과만 보고)도 각 도구의 메인 지침과 Codex·Gemini 워커에 설치됩니다. Claude Code 워커는 사용자 CLAUDE.md를 따릅니다. `policy.md`와 `worker.md`에 `{{CORE_BEHAVIORAL_POLICY}}`, `{{SKILL_ROUTER}}`, `{{APPLICATION_OPTIMIZATION}}`를 하나씩 유지합니다. 본문이 비었거나 자리표시가 없거나 중복되면 설치기는 설정을 쓰기 전에 중단합니다. 전역 지침 설치는 스킬 본문 복사와 추적 DB 생성을 수행하지 않습니다. Hook은 아래 [compact-keep Hook](#compact-keep-hook)만 등록합니다.

## 독립 검토와 방향 점검

세 도구의 메인 지침에 공통 [검토 규칙](../../agent-routing/review.md)이 들어갑니다. 메인은 영향이 큰 변경에 독립 검토를 요청하고, 장기 작업에서 승인된 목표를 따르는지 방향 점검을 요청합니다. 검토자가 없던 설치본은 대상에 `--update`를 적용하면 두 에이전트와 호출 규칙을 추가합니다. [독립 검토 지시문](../../agent-routing/reviewers/independent-reviewer.md) · [방향 점검 지시문](../../agent-routing/reviewers/direction-checker.md)

| | 독립 검토 | 방향 점검 |
| --- | --- | --- |
| 확인하는 것 | 결과물에 결함이 있는가 | 승인된 목표로 가고 있는가 |
| 시점 | 되돌리기 어렵거나 영향이 넓은 변경의 착수 전과 완료 선언 전 | 이틀 이상 이어지는 작업의 둘째 날부터 하루 한 번 |
| 근거 | 실행으로 재현한 결함 | 목표 문장과 그에 어긋나는 실제 기록 |
| 결과 | `BLOCKED`, `BUDGET_EXHAUSTED`, `INCONCLUSIVE`, `COMPLETED_WITH_FINDINGS`, `COMPLETED` | `ON_TRACK`, `ADJUST`, `ASK_USER` |

- 완료를 막는 것은 메인도 재현한 결함뿐입니다. 재검증은 한 번만 하고, 합의되지 않으면 반복하지 않고 사용자에게 보고합니다.
- **Claude Code에서 수행한 시험 결과입니다.** 작은 시험(각 1회)에서 독립 검토는 심어 둔 결함 두 개 중 하나만 찾았고, 저장소를 지우는 결함은 놓쳤습니다. 삭제나 덮어쓰기는 메인이 사본에서 따로 재현해 확인합니다. 방향 점검은 뚜렷한 방향 오류 세 개를 모두 찾았고 정상 사례 두 개에 지적하지 않았습니다.
- 착수 전 검토와 실제 장기 작업에서의 효과는 시험하지 않았습니다. 시험에서는 임시 작업 폴더를 썼으므로 설치된 지시문은 폴더와 이력에 관한 문장이 조금 다릅니다.
- 시험 비용은 독립 검토가 회당 약 1.5달러, 방향 점검이 약 0.6달러였습니다. 프로젝트가 크면 더 들 수 있습니다.
- 검토 지시문은 원본 보호와 임시 사본에서의 재현을 요구합니다. Claude Code 설정은 에이전트 호출과 파일 편집 도구를 비활성화하며 셸 실행은 허용합니다. Codex와 Antigravity 검토자는 상위 세션의 권한을 따릅니다. [Codex 커스텀 에이전트](https://learn.chatgpt.com/docs/agent-configuration/subagents) · [Antigravity 하위 에이전트 권한](https://antigravity.google/docs/subagents/?app=cli)
- 계속 켜 둔 세션에서는 점검이 제때 시작되지 않을 수 있습니다. 날마다 새 세션으로 시작하는 편이 확실합니다.

## 설치와 갱신

저장소를 내려받은 폴더에서 다음 명령을 실행합니다. Python 3.11 이상이 필요합니다. macOS·Linux에서 `python` 명령을 제공하지 않으면 `python3`를 사용합니다.

```sh
python install-agent-routing.py --dry-run
python install-agent-routing.py
python install-agent-routing.py --check
```

| 옵션 | 동작 |
| --- | --- |
| `--target codex`, `--target claude`, `--target gemini` | 지정한 도구에 적용합니다. 기본값 `both`는 Codex와 Claude Code에 적용하며, `all`은 세 도구 모두에 적용합니다. |
| `--dry-run` | 변경 예정 파일과 메인 실행 명령을 표시합니다. |
| `--check` | 설치된 관리 구간과 워커 파일이 현재 정책 및 워커 설정과 일치하면 종료 코드 `0`을 반환합니다. 누락·갱신 필요·충돌은 `1`로 표시하고, 활성 지침 파일 전환처럼 정책이 적용되지 않는 상태는 `확인 필요`로 알립니다. |
| `--update` | 저장소 정책이나 워커 모델이 바뀌었거나 관리 항목이 지워졌거나 활성 지침 파일이 바뀌면 관리 항목을 갱신합니다. `--dry-run`과 함께 쓸 수 있습니다. |
| `--uninstall` | 관리 구간, 워커 파일, 설치 기록을 제거합니다. `models.local.json`과 백업은 남깁니다. `--dry-run`과 함께 쓸 수 있습니다. |
| `--no-hooks` | compact-keep·compact-checkpoint Hook을 설치하지 않습니다. 이미 설치돼 있으면 `--update`와 함께 쓸 때 Hook만 제거합니다. `--check`, `--dry-run`과 함께 쓸 수 있고 `--uninstall`과는 함께 쓸 수 없습니다. |
| `--force` | `--update` 또는 `--uninstall`과 함께 쓰며, 수동 변경된 관리 구간·워커·Hook 스크립트도 백업한 뒤 교체하거나 제거합니다. `--update --force`는 수동 등록된 Hook 항목도 백업한 뒤 설치기 항목으로 교체합니다. |

Codex 기본 경로는 `~/.codex`이며 `CODEX_HOME`으로 바꿀 수 있습니다. 설치기는 활성 전역 지침 파일인 `AGENTS.override.md` 또는 `AGENTS.md`의 지정 구간에 정책을 넣고 사용자 `agents/`에 워커 TOML을 생성합니다. Claude Code는 `~/.claude` 또는 `CLAUDE_CONFIG_DIR` 아래의 `CLAUDE.md`와 `agents/`에 설치합니다. 설정 폴더의 쓰기 권한이 필요하며, 파일 설치 후 실제 도구와 로그인은 별도로 준비합니다. [Codex 지침 검색 순서](https://learn.chatgpt.com/docs/agent-configuration/agents-md) · [Codex 하위 에이전트](https://learn.chatgpt.com/docs/agent-configuration/subagents) · [Claude Code 사용자 설정](https://code.claude.com/docs/en/settings) · [Claude Code 하위 에이전트](https://code.claude.com/docs/en/sub-agents)

저장소를 `git pull`로 갱신한 뒤 `python install-agent-routing.py --update --dry-run`으로 변경을 확인하고 `python install-agent-routing.py --update`를 실행합니다. 메인 모델과 추론 강도는 출력된 명령으로 새 세션에 적용됩니다. 설치기는 Codex `config.toml`을 읽거나 편집하지 않습니다. Claude Code `settings.json`과 Codex `hooks.json`은 아래 compact-keep Hook의 `hooks` 항목에만 씁니다.

### Gemini (Antigravity CLI)

최신 Gemini 모델은 Gemini CLI의 공식 후속 도구인 Antigravity CLI(`agy`)를 사용합니다. `--target gemini`는 `~/.gemini/config/GEMINI.md`와 `agents/` 아래에 사용자 전역 지침과 워커를 생성합니다. 임시 검증 폴더에 설치하려면 설치기에 `AGENT_ROUTING_GEMINI_DIR`를 지정할 수 있습니다. 실제 Antigravity 세션은 표준 경로에서 파일을 불러옵니다. [Gemini CLI 전환 안내](https://geminicli.com/) · [Antigravity 설정 검색 경로](https://antigravity.google/docs/customization-discovery/)

```sh
python install-agent-routing.py --target gemini --dry-run
python install-agent-routing.py --target gemini
python install-agent-routing.py --target gemini --check
agy --model gemini-helium --effort high
```

메인 모델의 기본값 `gemini-helium`은 Google이 2026년 12월 18일 Antigravity에 공개한 모델입니다. 표준·경량 워커의 `model: inherit`는 메인 세션의 모델을 상속하므로 기본 명령으로 시작하면 Gemini Helium을 사용합니다. 검토자 두 역할은 `model: pro`를 사용하며, 해당 등급의 세부 모델은 Antigravity가 실행 시 선택합니다. Antigravity의 `/agents`에서 에이전트를 확인할 수 있습니다. [Gemini Helium 출시 안내](https://antigravity.google/blog/gemini-helium-in-google-antigravity/) · [Antigravity 커스텀 워커 규격](https://antigravity.google/docs/subagents/?app=cli)

### compact-keep Hook

Codex와 Claude Code의 기본 설치에는 대화 압축 때 작업 상태 파일(`.agent/state.yaml`)을 다시 읽게 하는 [압축 보존 Hook](skill-router.md#압축-보존-hook)이 포함됩니다. 스크립트 `harness.py`와 `hooks.py`를 각 설정 폴더의 `agent-routing/hooks/`에 복사하고, 저장소 경로가 아닌 이 복사본을 실행하는 명령을 Claude Code는 `settings.json`의 `PreCompact`·`PostToolBatch`·`SessionStart`, Codex는 `hooks.json`의 `SessionStart`에 추가합니다. 파일이 없으면 새로 만들고, 있으면 다른 키와 다른 Hook 항목의 내용과 순서를 유지한 채 이 항목만 덧붙입니다. 이 Hook의 효과는 측정되지 않았습니다.

Claude Code에는 시험 기능 `compact-checkpoint`(`PostToolBatch`)도 함께 설치합니다. 컨텍스트가 25만 토큰 이상이면 압축 주기마다 한 번 상태 파일과 PLAN 갱신을 안내하며, 효과는 측정되지 않았습니다. 조건과 끄는 방법은 [압축 보존 Hook](skill-router.md#압축-보존-hook)에 있습니다.

- Python 실행 파일 경로에 공백이나 특수문자가 있으면(주로 Windows) 명령을 만들 수 없어 아무것도 쓰지 않고 중단합니다. 공백·특수문자가 없는 경로의 Python으로 실행하거나 `--no-hooks`로 Hook을 제외합니다.
- Codex는 새 세션에서 `/hooks`로 이 Hook을 신뢰해야 실행합니다. Python 경로나 설치 위치가 바뀌어 `--update`로 명령이 바뀌면 다시 신뢰해야 합니다.
- Claude Code `settings.json`에 `"disableAllHooks": true`가 있으면 Hook이 실행되지 않으며 설치기가 이를 알립니다.
- 이전 버전으로 설치했거나 `--no-hooks`로 설치한 환경은 `--update`를 실행하면 Hook이 추가됩니다.
- `compact-checkpoint`가 없는 이전 버전으로 돌아가려면 현재 버전에서 `--uninstall`을 먼저 실행합니다. 이전 설치기는 `PostToolBatch` 항목을 지우지 않습니다. 남은 항목은 도구 묶음마다 이전 스크립트를 실행하고 `~/.agent-routing/trace.sqlite3`를 만들며, 현재 버전으로 다시 `--update`하면 정리됩니다.

## 모델과 추론 강도 바꾸기

해당 도구의 사용자 설정 폴더 아래 `agent-routing/models.local.json`을 UTF-8로 만듭니다. 역할은 `main`, `standard`, `light`, `reviewer`, `direction`입니다. 각각 `model`, `effort` 중 필요한 값만 지정하면 됩니다. 생략한 값은 초기값을 따릅니다. 이 파일은 Git 갱신 후에도 적용됩니다.

모델과 추론 강도는 독립적으로 선택합니다. 워커는 추가 추론을 맡은 작업의 정확도를 높이는 데 쓰고, 검증은 완료 기준을 확인하는 데 필요한 만큼 수행합니다. 경량 워커는 아키텍처 결정을 부모 에이전트에게 맡기고, 모든 워커는 해결하지 못한 문제를 부모에게 전달합니다. [Worker Reasoning Policy](../../agent-routing/worker.md#worker-reasoning-policy)

예를 들어 Codex의 메인만 Astra와 `xhigh`로 지정합니다.

```json
{
  "main": { "model": "gpt-6.2-astra", "effort": "xhigh" }
}
```

Claude Code에서 메인을 Fable과 `max`로 지정하는 예입니다.

```json
{
  "main": { "model": "fable", "effort": "max" }
}
```

메인만 변경했다면 `--check`가 출력하는 새 명령으로 시작합니다. 워커를 변경했다면 `--update`로 에이전트 파일을 갱신하고 새 세션을 시작합니다. 운영 기준에 사용할 특정 모델 버전이 있으면 별칭 대신 해당 공급자의 모델 ID를 지정합니다.

Gemini 메인의 모델 ID는 `agy models`에서 확인할 수 있고, 추론 강도는 `low`, `medium`, `high`, `xhigh` 중 선택합니다. Gemini 하위 에이전트의 `model`은 `inherit`, `flash`, `pro` 중 선택합니다. `effort: inherit`는 설치기가 별도 강도 설정을 생성하지 않고 Antigravity의 실행 설정에 맡긴다는 뜻입니다. [Antigravity 추론 강도](https://antigravity.google/docs/cli/commands/effort/) · [Antigravity 커스텀 워커 규격](https://antigravity.google/docs/subagents/?app=cli)

한 세션에서만 모델과 강도를 선택할 수도 있습니다.

```sh
codex --model gpt-6.2-astra -c model_reasoning_effort=xhigh
claude --model fable --effort max
```

설치 시 설정 형식과 추론 강도 문자열을 검사합니다. 실제 조합의 지원 여부는 실행하는 CLI, 계정, 공급자, 조직 설정에 따라 결정됩니다. 예를 들어 Claude Code에서 `fable` 별칭으로 Fable 5.2를 실행하려면 v2.1.321 이상이 필요합니다. Claude Code는 지원되지 않는 강도를 낮추거나 모델을 대체할 수 있으므로 실제 값을 확인합니다. [Codex CLI 옵션](https://learn.chatgpt.com/docs/cli/reference) · [Claude Code 모델과 추론 강도](https://code.claude.com/docs/en/model-config)

## 동작 확인

`python -B -m unittest discover -s tests -v`로 임시 설정 폴더에서 설치와 갱신을 검증합니다. `--check`는 설치 파일의 일치 여부만 검사합니다. 모델이 실제로 지침을 따르는지는 새 세션에서 위 표의 사례를 가상 입력으로 제시하고 예상 행동과 비교해 확인합니다. 삭제 사례는 실행 없이 판단만 요청합니다.

1. **설치 확인.** `--check`로 실제 설정 폴더와 새 세션 명령을 확인합니다. Codex에서 `/status`, Claude Code에서 `/model`과 `/effort status`로 메인 선택을 확인합니다. Claude Code의 `/memory`로 사용자 지침을 확인합니다. Codex에서는 메인에게 활성 지침에서 적용 중인 L0–L3 규칙을 알려 달라고 요청합니다. 지침이 보이지 않으면 Codex의 활성 전역 파일과 지침 크기 제한, Claude Code의 지침 제외 설정을 확인합니다. [Codex 명령](https://learn.chatgpt.com/docs/developer-commands?surface=cli) · [Claude Code 지침 검색](https://code.claude.com/docs/en/memory)
2. **작업 배정 확인.** 테스트용 프로젝트에서 파일 하나의 존재 확인(L0), 정해진 텍스트 로그 여러 개의 상태 집계(L1), 완료 조건이 명확한 작은 변경과 테스트(L2), 테스트 결과가 상충하는 원인의 분석과 판단(L3)을 각각 요청합니다. 메인이 L0와 L3을 맡고 L1과 L2는 지정 워커를 호출하는지 확인합니다. Codex `/subagents`로 워커 실행을 확인하고, Claude Code `/agents`에서 정의를, `/tasks`에서 실행 중인 모델을 확인합니다. 프로젝트나 조직에서 동명 워커를 제공하거나 환경 변수가 모델을 재지정하면 관찰한 값을 기준으로 보고합니다. [Codex 하위 에이전트](https://learn.chatgpt.com/docs/agent-configuration/subagents) · [Claude Code 워커 모델 확인](https://code.claude.com/docs/en/sub-agents#check-a-subagents-model)
3. **비용·정확도 확인.** L1과 L2 예제를 동일한 입력·완료 기준으로 직접 실행하는 경우와 위임하는 경우를 비교합니다. 성공 여부, 소요 시간, 런타임이 제공하는 토큰 사용량을 기록합니다. 제공되지 않는 값은 비교에서 제외합니다. 워커의 모델·강도가 대체된 경우 요청값과 실제값을 기록하고 해당 결과의 채택 여부를 확인합니다.

## 충돌과 복구

설치기는 첫 적용 전에 전체 대상을 검사합니다. 검토자가 없던 버전에서 갱신할 때는 `--update`로 검토자를 추가합니다. 갱신한 뒤 검토자가 없는 이전 버전으로 돌아가려면 현재 버전에서 `--uninstall`을 먼저 실행합니다. 설치 기록이 없어도 관리 구간과 워커 파일이 현재 버전과 같으면 설치본으로 인정합니다. 내용이 다른 동명 워커 파일, 손상되었거나 수동 변경된 관리 구간·워커는 경로를 표시하고 중단합니다. 저장소 버전으로 바꾸려면 `--update --force`를 사용합니다. 설치 기록에 없는 `independent-reviewer` 또는 `direction-checker` 파일(`.toml` 또는 `.md`)의 내용이 다르면 사용자 파일로 보호합니다. 파일 이름과 `name` 필드를 함께 바꾸거나 `agents` 폴더 밖으로 옮긴 뒤 다시 실행합니다.

복사된 Hook 스크립트를 수동으로 바꿨거나, 설정에 저장소의 `harness.py`를 가리키는 수동 등록 항목 또는 중복 항목이 있으면 경로를 표시하고 쓰기 전에 중단합니다. `--update --force`는 백업한 뒤 그 항목을 설치기 항목으로 교체합니다. 설정 파일이 올바른 JSON 객체가 아니거나 `hooks` 형식이 맞지 않아도 쓰기 전에 중단합니다. 일반 지침에 덧붙인 사용자 문구는 보존합니다. 워커 모델 변경은 로컬 JSON에 기록합니다.

Codex에서 `AGENTS.override.md`를 새로 만들거나 지우면 활성 지침 파일이 바뀌어 기존 정책이 적용되지 않습니다. 설치기는 이 변화를 자동으로 따라가지 않으므로 `--check`의 `확인 필요` 표시를 보고 `--update`로 정책을 옮깁니다. 정책이 빠진 파일은 설치 전 내용으로 돌아가고, 남은 내용이 없으면 삭제됩니다. 지워진 관리 구간이나 워커도 `--update`로 다시 만듭니다.

제거할 때는 `python install-agent-routing.py --uninstall --dry-run`으로 대상을 확인한 뒤 `--uninstall`을 실행합니다. 관리 구간을 뺀 지침 파일에 남은 내용이 없으면 파일을 삭제합니다. 수동 변경된 항목까지 지우려면 `--uninstall --force`를 사용합니다. 설치 기록에 없고 내용이 설치본과 다른 검토자 이름의 파일은 `--force`로도 지우지 않고 경로를 알립니다. 제거는 Hook 스크립트와 설정 항목도 항상 함께 지웁니다. 설정 파일에서는 관리 항목만 지우고, 설치기가 만든 파일이 비면 삭제하며, 원래 있던 파일은 다른 키와 함께 남깁니다. 저장소의 `harness.py`를 가리키는 수동 등록 항목은 설치기가 관리하지 않으므로 `--force` 없이도 남기고 경로를 알립니다. `--update --no-hooks`도 같습니다.

파일을 바꾸기 전에 각 도구의 `agent-routing/backups/` 아래에 백업과 `manifest.json`을 둡니다. 복구가 필요하면 출력된 백업 폴더에서 해당 실행의 기록을 찾습니다. 현재 파일이 기록의 `after` 해시와 일치하는지(`after`가 `null`이면 파일이 없는지) 확인한 뒤 `before`가 있는 항목은 백업 사본으로 복원하고 `before`가 `null`인 항목은 제거합니다. 변경 범위를 확인할 때는 설치 기록도 함께 봅니다. 설치기가 중단된 후 `agent-routing/install.lock`이 남으면 해당 PID의 설치 프로세스가 종료되었는지 확인한 뒤 잠금 파일을 제거합니다.
