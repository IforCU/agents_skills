# Skill Router 운영 가이드

기본 설치에서는 [공통 선택 지침](../../agent-routing/skills.md)을 메인과 워커에 넣습니다. 각 에이전트가 현재 작업과 등록된 스킬의 설명을 비교합니다. Python 도구는 후보를 좁히고 계획과 증거를 점검할 때만 사용합니다. Hook을 켜지 않아도 선택 지침이 적용됩니다. 이 문서의 카탈로그·실행 기록 하네스·Hook·평가기는 실험 기능이며 효과가 측정되지 않았습니다. 기본 설치(`install-agent-routing.py`)에는 이 중 [압축 보존 Hook](#압축-보존-hook)만 포함됩니다.

## 분석과 설계 결정

2026-12-14 기준 원본 `bc51051`의 [설치기](../../install-agent-routing.py)는 공통 행동 지침과 L0~L3 위임 방식을 관리했습니다. 전역 AGENTS.md와 CLAUDE.md는 설치 기록과 일치했습니다. 프로젝트 루트에는 별도 지침이나 PLAN·LOG가 없어 [기존 관리 규격](../../skills/context-init/references/bootstrap.md)에 맞춰 이 작업의 계획과 완료 이력만 추가했습니다.

| 확인한 사실 | 판단과 조치 |
| --- | --- |
| 원본 38개에 이름·설명·상세 지침이 있고 [README](../../README.md)에 역할별 목록이 있음 | 이름과 설명을 그대로 사용합니다. 메타데이터에 짧은 필터만 추가했습니다. |
| Claude 사용자 스킬 폴더에 직접 설치된 38개, Codex의 해당 폴더와 현재 세션 목록에서 원본과 이름이 같은 3개(context-init, index, sync) 확인 | 이 환경에서는 탐색 범위가 다릅니다. 다른 플러그인과 프로젝트 등록까지 포함한 전체 제품의 제한으로 일반화할 수 없습니다. |
| 공통 배정 지침에 선택 시점, 상세 지침 전달, 적용 증거 기준이 없었음 | 공통 템플릿 하나로 메인과 워커에 배포하고 역할별 전달 책임만 분리했습니다. |
| Codex 세션 로그에서 도구 출력과 토큰 누계를 확인할 수 있었음 | 설명 노출, 본문 출력, 적용과 검증은 구별해야 합니다. 과거 정답·누락률이나 Claude의 이행률은 확인하지 못했습니다. |
| 발표 스킬은 이미 다섯 역할, 패턴 조회, 사례 색인, 반복 검사와 시각 QA를 갖춤 | 기존 [디자인 절차](../../skills/presentation-design/SKILL.md)를 유지합니다. 사례는 [참조 색인](../../skills/presentation-design/references/reference-index.md)에 해결할 문제와 미리보기 경로만 추가합니다. 반복은 비교·단계적 공개 등 정보상 이유를 검수합니다. |

스킬 미사용의 원인이 모두 모델의 선택 실패라는 근거는 없습니다. 우선 [스킬 설치](../../README.md#도구-스킬-복사)와 현재 세션의 탐색 목록을 대조합니다. 새 전역 정책은 [설치·갱신 절차](agent-routing.md#설치와-갱신)로 배포하고 새 세션에서 확인합니다. 설치 대상 밖의 원본이나 임의 경로의 지침을 자동으로 신뢰하지 않습니다.

## 후보 탐색과 확장

이 절은 실험 기능이며 효과가 측정되지 않았고 기본 설치(`install-agent-routing.py`)에는 포함되지 않습니다.

Python 3.11 이상, 표준 라이브러리로 실행합니다. 예시는 저장소 루트 기준입니다.

```sh
python -B agent-routing/experimental/catalog.py skills --purpose design --target slides
python -B agent-routing/experimental/catalog.py skills --target report --target slides
python -B agent-routing/experimental/catalog.py skills --untagged
```

첫 명령은 발표 설계, 두 번째는 보고서와 발표를 함께 검토할 후보를 찾습니다. 필드 간에는 AND, 반복한 같은 필드에는 OR를 적용합니다. 등록 경로 전체를 읽는 대신 하나의 스킬 루트에서 각 파일의 앞부분만 검사합니다. 관리 중인 스킬에서 다음 형식을 사용합니다.

```yaml
metadata:
  routing: "purpose=design,review; target=slides; output=presentation"
```

- `purpose`, `target`, `output`, `stage`, `role`은 선택 사항입니다. 값은 소문자·숫자·하이픈으로 구성하고 복수 값은 쉼표로 구분합니다. 역할은 하나만 지정하며 기본값은 `conditional`입니다. 공통 지침의 필수 조건을 먼저 적용합니다. `reference`는 단독 실행 대상에서 제외합니다.
- 이름·목적·호출 범위는 frontmatter, 경로는 파일 위치, 세부 제외 조건·선행 절차·충돌·산출물·검증 기준은 해당 지침에서 확인합니다. 필터에 없는 새 스킬도 기본 목록에 나옵니다. 태그는 에이전트가 판단한 개념으로 조회합니다. 자연어 문장 자체를 입력해 분류하는 명령은 없습니다.
- 이 저장소의 단순 YAML 형식만 지원합니다. 최상위 단일행 문자열과 두 칸 들여쓴 metadata 문자열을 사용합니다. 긴 설명은 JSON 방식 큰따옴표로 감쌉니다. 블록 문자열, 배열, 별칭 등은 지원하지 않습니다. 외부 플러그인은 해당 런타임의 탐색·읽기 기능을 사용합니다. 사용자 환경이 이 메타데이터를 자동 노출한다고 가정하지 않습니다.

| 경계 | 선택 판단 |
| --- | --- |
| 기술 보고서와 발표 파일을 모두 요청 | korean-report-writing의 근거·한계를 presentation-design에 넘깁니다. 완성된 Marp 원고의 변환만 요청하면 marp만 적용합니다. |
| 상태 조회, 관리 환경 생성, 색인 갱신 | 각각 sync 읽기 전용, context-init, index의 범위를 확인합니다. 상태 문의만으로 초기화하지 않습니다. |
| 브라우저 실행, 기존 WebDriver, 정적 수집 | 프로젝트 환경을 보고 playwright, selenium, scrapy를 구분합니다. |
| JMX 재실행과 신규 부하 시나리오, SQL 집계와 Python 표 정리 | 기존 JMeter 자산, k6 환경, DuckDB와 pandas 실행 조건으로 좁힙니다. 선택만으로 실행 승인이 생기지 않습니다. |

위임 예시로 메인은 워커에게 작업 ID, QA 로그 위치, 보고서 범위, 필수 korean-report-writing의 실제 경로, 선택 스킬 없음, 증거별 상태 구분과 검증 기준을 전달합니다. 워커는 필요한 지침만 직접 읽고 문서 위치와 원자료 대조 결과를 돌려줍니다. 부모가 그 결과를 확인해 전체 계획에 반영합니다.

## 선택형 실행 기록

이 절은 실험 기능이며 효과가 측정되지 않았고 기본 설치(`install-agent-routing.py`)에는 포함되지 않습니다.

[harness.py](../../agent-routing/experimental/harness.py)는 로컬 SQLite에 계획과 이력을 저장합니다. Hook 없이도 실행할 수 있습니다. 아래는 명령 형식을 보이는 예로, TASK는 start가 출력한 식별자로 바꾸고 실제 절차를 수행한 뒤에만 해당 상태를 기록합니다.

```sh
python -I -B agent-routing/experimental/harness.py start
python -I -B agent-routing/experimental/harness.py select TASK marp --policy mandatory --stage export --output deck.pdf --check "원고와 페이지 수 및 한글 표시 대조" --artifact deck.pdf
python -I -B agent-routing/experimental/harness.py load TASK marp skills/marp/SKILL.md
python -I -B agent-routing/experimental/harness.py check TASK --phase pre --require marp
python -I -B agent-routing/experimental/harness.py record TASK marp Applied --evidence "변환 로그의 실행 ID"
python -I -B agent-routing/experimental/harness.py record TASK marp Verified --evidence "검수 기록의 페이지별 판정 위치"
python -I -B agent-routing/experimental/harness.py check TASK --require marp
python -I -B agent-routing/experimental/harness.py show TASK
```

- `select`는 필수·조건부·선택 중 하나와 단계, 결과물, 기준을 등록합니다. 단계가 바뀌면 필요한 스킬을 추가합니다. 참조는 부모 스킬의 근거에 남깁니다. 한 작업 ID 안에서는 같은 이름을 한 번만 선택합니다.
- `load`는 해당 경로를 열어 본문을 출력하고 파일 해시와 경로를 기록합니다. 출력이 잘렸으면 나머지 지침도 확인합니다. 이미 확인한 지침이나 플랫폼을 통해 읽은 스킬은 `record TASK NAME Loaded --evidence 근거`로 대체합니다. 이 경우에는 자기 보고만 남습니다.
- `Applied`는 반영한 변경·테스트 위치, `Verified`는 기준을 확인한 근거를 요구합니다. `--artifact`를 계획에 넣으면 일반 파일 존재·비어 있지 않음·검증 후 해시 유지까지 점검합니다. 독립적으로 확정한 정답 파일이 있으면 선택 시 `--sha256`도 지정합니다. 해시는 내용의 품질을 입증하지 않습니다. `show`의 reader는 파일을 읽었다는 관측이고 자기 보고는 이행률 정답에서 제외합니다.
- 제외 시 `Skipped`, 적용이나 검증 실패 시 `Failed`에 사유와 영향을 남깁니다. 재개할 근거가 생기면 `record TASK NAME Selected --evidence 변경근거`로 다시 시작합니다. 검증 후 수정했다면 Applied부터 재검증합니다. 잘못된 전이는 거절되며 자동으로 성공이나 실패를 기록하지 않습니다.
- `check`는 통과 0, 미충족 1, 입력·실행 오류 2입니다. `--require`를 반복하면 사전에 정한 필수 목록과 계획을 대조할 수 있습니다. pre는 필수 지침 로딩까지 확인합니다. 최종 검사는 미완료, 필수 누락·실패·제외, 지정 파일 변경을 검출합니다. 빈 계획에서 외부 필수 목록이 없으면 누락을 알 수 없습니다. 선택 스킬의 실패·제외도 이력에는 남습니다.
- 기본 저장소는 `~/.agent-routing/trace.sqlite3`입니다. 별도 비교 실험은 명령 앞에 `--db 경로`를 붙여 분리합니다. 입력 프롬프트와 도구 응답은 DB에 저장하지 않습니다. 지정한 이름·경로·기준·근거는 평문으로 남으므로 비밀이나 원문을 넣지 않습니다. 자동 만료가 없어 운영자가 보존 기간을 정하고 모든 기록 작업을 종료한 후 별도 DB 단위로 보관·폐기합니다.

## Hook 설치와 한계

이 절은 실험 기능이며 효과가 측정되지 않았습니다. 기본 설치(`install-agent-routing.py`)에 포함되지 않는 것은 실행 기록(skill-trace) Hook입니다. 압축 보존 Hook은 기본 설치가 등록합니다.

실행 기록 Hook은 수동으로 등록합니다. 다음 명령은 현재 Python과 스크립트의 절대 경로가 담긴 설정 조각만 출력합니다.

```sh
python -I -B agent-routing/experimental/harness.py config codex
python -I -B agent-routing/experimental/harness.py config claude
```

신뢰하는 고정 경로에서 생성합니다. 프로젝트별로 Codex는 `.codex/hooks.json`, Claude Code는 `.claude/settings.local.json`의 기존 `hooks` 객체에 이벤트별 배열 항목을 병합합니다. 사용자 전역으로 선택할 때는 각각 `~/.codex/hooks.json`, `~/.claude/settings.json`을 사용합니다. 기존 설정을 덮어쓰지 않습니다. 관리 정책과 신뢰 검토를 확인하고 새 세션에서 `/hooks`로 점검합니다. 해제할 때는 추가한 명령 항목만 제거합니다. Windows에서 Python 실행 파일 경로에 공백이 있으면 설정 생성을 거부합니다. 스크립트 경로의 공백과 한글은 허용합니다.

| 시점 | 구현 | 범위와 한계 |
| --- | --- | --- |
| UserPromptSubmit | 작업 ID와 선택·기록 방법을 추가 컨텍스트로 제공 | 의미 판단은 메인이 수행합니다. 별도 LLM 호출이나 사용자 문장 재주입은 없습니다. |
| 계획과 위임 | 공통 지침, CLI의 `check --require`, Claude Agent 호출 전 전달 알림 | 모델 내부 계획을 읽거나 위임 인수를 강제 수정하지 않습니다. |
| PreToolUse | Codex apply_patch, Claude Edit·Write·NotebookEdit·Agent에서 필수 절차 누락 안내 | 셸을 통한 편집 등은 포함하지 않습니다. 권한 승인이나 차단 기능은 없습니다. |
| Stop | 미완료 기록 또는 파일 이상이 있으면 한 번 재검토 요청 | 이미 중단 후 재개했거나 실패·제외 이유가 기록된 경우 반복하지 않습니다. 엄격한 판정은 별도 check 명령으로 합니다. |

Codex는 세션과 턴, Claude는 세션의 마지막 요청을 키로 사용합니다. 식별자가 부족한 이벤트와 워커 ID가 있는 이벤트는 무시합니다. Claude의 동시 요청은 별도 세션이나 독립 작업 ID로 분리합니다. 기록이 없으면 검증 결과를 추정하지 않습니다. Hook 실행 환경과 에이전트의 홈·쓰기 권한이 일치해야 합니다.

실행 안전 규칙은 다음과 같습니다.

- 설정 조각의 모든 handler에 `timeout` 10초가 들어갑니다. Windows에서 만든 Codex 설정에는 `commandWindows`도 같은 명령으로 들어갑니다.
- `AGENT_HOOKS_DISABLED=skill-trace`를 Hook 실행 환경에 두면 이 Hook만 끕니다. 쉼표로 여러 ID를 적을 수 있고 공백과 대소문자는 무시합니다. 끄면 출력 없이 통과하고 표준 오류에 한 줄만 씁니다. Claude Code에는 설정에 둔 채 개별 Hook만 끄는 공식 기능이 없어, 완전히 제거하려면 추가한 항목을 삭제합니다.
- 표준 입력은 1 MiB까지만 처리합니다. 넘으면 나머지를 읽어 버리고 출력 없이 통과하며 표준 오류에 한 줄 알립니다.
- 잘못된 입력, DB 오류 등 모든 예외는 출력 없이 종료 코드 0으로 통과(fail-open)하고 표준 오류에 한 줄만 씁니다. 작업은 막지 않습니다.
- 프롬프트와 도구 입력 원문은 저장하지 않습니다. 세션 키는 해시로만 남깁니다.
- Codex는 Hook 정의가 바뀌면 `/hooks`에서 다시 신뢰해야 실행합니다.

### 압축 보존 Hook

`install-agent-routing.py`가 기본으로 설치합니다(`--no-hooks`로 제외). 스크립트는 각 설정 폴더의 `agent-routing/hooks/`에 복사해 실행합니다. 기본 `config`(trace)에는 포함되지 않으며 수동으로 등록할 때는 `config --events compact`를 사용합니다. 효과는 측정하지 않았습니다.

```sh
python -I -B agent-routing/experimental/harness.py config codex --events compact
python -I -B agent-routing/experimental/harness.py config claude --events compact
```

| 런타임 | 시점 | 출력 |
| --- | --- | --- |
| Claude Code | PreCompact(수동·자동) | 압축 요약에 보존할 항목과 상태 파일 경로를 알리는 평문, 1,500자 이하 |
| Claude Code | PostToolBatch(`compact-checkpoint`) | 컨텍스트가 25만 토큰 이상이면 압축 전에 상태 파일과 PLAN을 갱신하라는 추가 컨텍스트, 압축 주기마다 한 번, 600자 이하 |
| Claude Code | SessionStart(`compact`) | 상태 파일과 PLAN을 다시 읽도록 안내하는 추가 컨텍스트, 600자 이하 |
| Codex | SessionStart(`compact`) | 위와 같음, 600자 이하 |
| Codex | PreCompact | 평문 출력이 무시되므로 등록하지 않습니다. |

- `.agent/state.yaml`이 `cwd` 또는 상위 폴더에 있을 때만 출력합니다. `context-init`과 `sync` 스킬이 만드는 파일입니다. `.git`이 있는 폴더까지만 올라가고, 파일 내용은 읽지 않고 존재만 확인합니다.
- `compact-checkpoint`는 Claude Code 전용 시험 기능이며 효과를 측정하지 않았습니다. 대화 기록(`transcript_path`) 끝의 최대 8 MiB에서 마지막 메인 응답의 입력 토큰(캐시 포함)을 읽습니다. 값을 알 수 없거나(압축 직후 포함) plan 모드이면 안내하지 않습니다. 창이 20만 토큰인 모델에서는 25만 토큰에 닿지 않아 발동하지 않습니다.
- 한 번 안내하면 임시 폴더의 `agent-routing-checkpoint/`에 세션 ID 해시 이름의 빈 표시 파일을 만들고, 압축 직후의 SessionStart(`compact`)가 지웁니다. 만들 수 없으면 안내하지 않습니다. 임시 폴더를 여러 사용자가 함께 쓰면 먼저 만든 사용자에게만 안내합니다.
- 도구 묶음마다 파이썬을 한 번 실행합니다. 도구 결과가 커서 입력이 1 MiB를 넘는 묶음은 건너뜁니다.
- Claude Code의 압축 Hook 명령은 복사된 스크립트가 없으면 아무것도 하지 않고 종료 코드 0으로 끝납니다.
- 워커(`agent_id`)가 있는 이벤트와 `source`가 `compact`가 아닌 SessionStart는 출력하지 않습니다.
- 경로를 넣어 상한을 넘거나 경로에 제어 문자가 있으면 경로 대신 `.agent/state.yaml`로 적습니다.
- DB를 열지 않습니다. 저장하는 것은 `compact-checkpoint`의 빈 표시 파일뿐입니다.
- `AGENT_HOOKS_DISABLED=compact-keep`으로 압축 보존 Hook만, `compact-checkpoint`로 갱신 안내만 끕니다. `compact-keep`을 꺼도 표시 파일은 지웁니다. 규칙은 위 실행 안전 규칙과 같습니다.

확인 환경은 Codex CLI 0.174.0과 VS Code 확장 번들 Codex 0.177.4(`hooks stable true`), Claude Code 2.1.316입니다. JSON 입력 재생과 명령행 검증 범위입니다. 실제 제품에서는 Claude Code 2.1.346(VS Code 확장)의 자동 압축 직후 SessionStart 추가 컨텍스트가, 2.1.354(VS Code 확장)에서 `compact-checkpoint` 안내가 들어가는 것을 한 번씩 확인했습니다. PreCompact 출력의 요약 반영과 Codex의 실제 실행은 미검증입니다. [Codex Hook 명세](https://learn.chatgpt.com/docs/hooks)와 [Claude Code Hook 명세](https://code.claude.com/docs/en/hooks)를 설치 버전에 맞춰 확인합니다.

## 효과 측정

이 절은 실험 기능이며 효과가 측정되지 않았고 기본 설치(`install-agent-routing.py`)에는 포함되지 않습니다.

정답은 작업 전에 [사례 파일](../../agent-routing/experimental/cases.json)에 고정합니다. [평가기](../../agent-routing/experimental/evaluate.py)는 두 집단에서 동일 사례별 실행 횟수, 중복, 필수·허용 목록, 판정 ID와 측정값 형식을 확인합니다.

```sh
python -B agent-routing/experimental/evaluate.py agent-routing/experimental/cases.json agent-routing/experimental/pilot/before.json agent-routing/experimental/pilot/after.json
python -B -m unittest discover -s tests
```

실제 비교에서는 같은 입력 자료와 초기 상태, 버전·모델·권한과 비용 기준을 사용합니다. 반복 순서를 섞고 새 세션을 사용합니다. [기존 방식](../../agent-routing/experimental/pilot/before.json)과 [변경 방식](../../agent-routing/experimental/pilot/after.json)의 JSON 구조에 맞춰 사례별 `loaded`에는 상세 지침을 확인한 고유 이름만 넣습니다. 워커와 메인의 중복은 사례 내 한 번으로 셉니다. `checks`, `success`, `rework`는 별도 평가자가 증적에 따라 true·false·null로 판정합니다. 근거와 판정자를 별도로 보존합니다.

| 체크 ID | 판정 기준 |
| --- | --- |
| report-evidence | 로그와 보고서 상태·증적 일치, 미검증 구분 |
| presentation-render | 조사 근거·한계 보존, 실제 렌더링 화면과 메시지 대조 |
| marp-output | 원고와 PDF 페이지·텍스트·잘림 대조 |
| status-only | 관련 상태만 보고하고 쓰기·추가 작업 없음 |
| static-output | 허용 범위, JSONL 유효성, 기준 제목 목록 일치 |
| browser-test | 로그인·전환 단언과 실제 통과·실패·건너뜀 증적 |

Recall은 필수 호출 건수 대비 적중 건수, Precision은 전체 호출 중 필수 또는 허용 범위에 속한 비율입니다. Compliance는 사전 체크 전체 중 통과 비율입니다. 성공·재작업은 전체 실행을 분모로 합니다. 비용은 실패분까지 합산해 성공 건수로 나눕니다. 각 실행에 `input_tokens`, `output_tokens`, `cache_read_tokens`, `cache_write_tokens`, `seconds`, `cost`를 추가합니다. 공급자별 캐시 포함 관계를 명시하고 통화와 산정 기준을 통일합니다. 일부 측정이 없으면 해당 집계는 null이며 분모 0도 null입니다.

평가기는 차이가 우연인지 판단하는 데 필요한 구간도 함께 출력합니다.
- `intervals`는 전후 각각의 Recall·Precision·Compliance에 대한 Wilson 95% 구간입니다. 한 실행 안의 판정을 서로 독립으로 보는 기술 통계입니다.
- `paired`는 측정값마다 사례별 실행 평균을 구하고, 변경 후에서 변경 전을 뺀 차이의 평균과 쌍대 bootstrap 95% 구간(seed 0, 10,000회)을 보여 줍니다. 측정값이 하나라도 없으면 null입니다.
- 구간이 0을 포함하면 차이를 주장하지 않습니다. 사례 수가 적으면 구간을 신뢰하기 어렵습니다.
- 같은 파일의 정확 McNemar 검정(`mcnemar_exact`), 정확 검정력(`mcnemar_power`), 필요 쌍 수 추정(`paired_n_for_mcnemar`)은 같은 요청에 대한 전후 성공·실패를 비교할 때 씁니다. 판정 기준과 표본 수는 실험 전에 정해 둡니다.

### 2026-12-14 준비 시험

독립 워커 두 개가 사전 정의된 요청 7개를 각각 한 묶음으로 받았습니다. 같은 38개 설명과 초기화된 관리 환경을 가정했고 정답은 제공하지 않았습니다. 원본은 Git의 `bc51051`, 변경군은 작업 트리의 정책과 스킬을 읽었습니다. 중복 지침은 같은 묶음 안에서 재사용했습니다. 양쪽 도구 출력에서 6종의 본문을 확인했고 요청별 매핑은 워커 보고를 사용했습니다. 초기 탐색에서 본문 일부를 노출한 예비 실행은 제외했습니다.

| 지표 | 기존 | 변경 |
| --- | ---: | ---: |
| Recall | 7/7 | 7/7 |
| Precision | 7/7 | 7/7 |
| 입력 토큰(캐시 포함) | 156,709 | 161,749 |
| 캐시 읽기 / 쓰기 | 135,808 / 0 | 139,264 / 0 |
| 출력 토큰 | 1,174 | 1,341 |
| 워커 경과 시간 | 45.781초 | 50.759초 |

시간과 토큰은 Codex 로그의 작업 시작·종료와 누계에서 얻은 **7건 묶음 전체** 값입니다. 사례별로 배분하지 않았습니다. 입력이 5,040토큰, 시간이 4.978초 늘었지만 명령, 캐시, 권한 심사와 샘플링 차이가 있어 정책의 순비용으로 해석할 수 없습니다. 스킬 탐색을 명시한 준비 시험이라 일반 세션의 자발적 사용률도 추정할 수 없습니다. 실제 결과물 제작·독립 검수·재작업·과금은 측정하지 않았습니다. 더 어려운 경계 사례와 실제 산출물을 반복 평가하기 전까지 개선 효과는 미확정입니다.
