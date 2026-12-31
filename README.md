# Agent Skills

요청을 받은 AI 에이전트가 알맞은 작업 절차와 도구를 골라 쓰도록 돕는 스킬 모음입니다. 스킬을 프로젝트에 한 번 등록한 뒤에는 원하는 작업과 결과물을 평소처럼 요청하면 됩니다. 아래 표는 어떤 스킬을 활용할 수 있는지 찾아보는 용도입니다.

**작업별로 찾기**

[프로젝트 관리](#프로젝트-관리) · [보고서 작성](#보고서-작성) · [성능 최적화 판단](#성능-최적화-판단) · [보안 감사](#보안-감사) · [웹 검색](#웹-검색) · [2D 아트 에셋](#2d-아트-에셋) · [웹 자동화](#웹-자동화) · [이미지·영상·음성](#이미지-영상-음성) · [문서 변환과 OCR](#문서-변환과-ocr) · [코드 탐색](#코드-탐색) · [데이터 처리](#데이터-처리) · [QA 테스트](#qa-테스트) · [보안 검사](#보안-검사) · [네트워크와 성능 측정](#네트워크와-성능-측정) · [다이어그램·영상·발표자료](#다이어그램-영상-발표자료)

[자연어로 요청하기](#사용-방법) · [스킬 한 번에 등록하기](#도구-스킬-복사) · [Skill Router와 검증](docs/ko/skill-router.md) · [하위 에이전트 전역 설정](docs/ko/agent-routing.md) · [라이선스 및 의존성](docs/tool-catalog.md)

## 프로젝트 관리

| 하려는 작업 | 스킬 | 결과 |
| --- | --- | --- |
| 새 앱·개발 환경의 뼈대를 만들거나 기존 프로젝트에 컴포넌트·API 클라이언트·ORM·테스트 코드를 추가한다 | [project-scaffolding](skills/project-scaffolding/SKILL.md) | 프로젝트 표준과 공식 생성기를 활용한 기본 코드, 필요한 수정과 빌드·실행 검증 결과 |
| 에이전트가 프로젝트 지침과 작업 기록을 관리할 환경을 갖춘다 | [context-init](skills/context-init/SKILL.md) | 기존 기록을 보존하며 프로젝트 지침, 작업 계획, 변경 이력, 지식 색인 준비 |
| 인증 같은 기능의 문서와 관련 코드 위치를 정리한다 | [index](skills/index/SKILL.md) | 공통 기술과 기능별 지식 색인 생성 또는 변경된 영역 갱신 |
| 새 대화에서 작업 상태를 확인하거나 이어서 작업한다 | [sync](skills/sync/SKILL.md) | 상태 확인만 요청하면 현황 보고, 작업을 재개하면 진행 결과와 복구 지점 저장 |

프로젝트에 맞는 초기화 명령은 [프레임워크별 생성기 목록](skills/project-scaffolding/references/generator-index.md)에서 비교할 수 있습니다.

## 보고서 작성

| 하려는 작업 | 스킬 | 결과 |
| --- | --- | --- |
| 기술 조사, PoC, 개발·QA·성능 시험 결과를 한국어 보고서나 발표자료 초안으로 정리한다 | [korean-report-writing](skills/korean-report-writing/SKILL.md) | 결론, 근거, 실패·미검증 항목과 적용 한계를 구분한 보고서 또는 장표 초안 |

보고서의 [작성 근거](skills/korean-report-writing/references/sources.md)와 [시각 자료·도구 선택 기준](skills/korean-report-writing/references/visual-strategy.md#기존-도구-스킬-활용)을 확인할 수 있습니다. 실제 화면 증적은 Playwright, 이미지 사본 가공은 ImageMagick, 기술 도식은 Mermaid·Graphviz·PlantUML, Markdown 장표 출력은 Marp처럼 등록된 스킬을 필요한 단계에서 함께 활용합니다.

## 성능 최적화 판단

| 하려는 작업 | 스킬 | 결과 |
| --- | --- | --- |
| 대량 데이터·외부 I/O·동시성 작업을 계획하거나 구현하면서, 확인된 비효율이나 성능 문제에 최적화를 적용할지 판단한다 | [application-optimization](skills/application-optimization/SKILL.md) | 후보별 적용·보류·거절·해당 없음 결정과 근거, 실측·구조적 확인·추정을 구분한 검증 결과 |

최적화 기술을 적용하는 스킬이 아니라 적용 여부를 판단하는 스킬이며, 최적화하지 않는 결정도 결과로 남깁니다. 검토는 R0 점검, R1 해당 영역 검토, R2 여러 영역과 측정의 세 수준으로 나눠 필요한 참조만 읽습니다. 하위 에이전트 전역 설정을 설치하면 R0 점검 기준이 메인과 워커 지침에 함께 들어갑니다. 실행 시간과 부하 측정에는 hyperfine, k6, JMeter 스킬을 함께 활용합니다. [판단 사례와 평가 기준](skills/application-optimization/references/evaluation.md)

## 보안 감사

| 하려는 작업 | 스킬 | 결과 |
| --- | --- | --- |
| 기능 구현을 마친 프로젝트 전체를 배포 전에 보안 감사한다 | [security-audit](skills/security-audit/SKILL.md) | 공격 표면과 제외 근거, 도구 실행 기록, 검증 상태(Confirmed·Potential·False Positive 등)와 위험도를 나눈 탐지 항목, 미검증 범위를 밝힌 보고서 |

이 스킬은 자연어 요청으로 자동 선택되지 않습니다. Claude Code에서는 `/security-audit`, Codex에서는 `$security-audit`로 직접 호출합니다(Claude Code `disable-model-invocation`, Codex `agents/openai.yaml`의 `allow_implicit_invocation: false`). 개발 중 변경분 리뷰나 취약점 수정에는 쓰지 않으며, 감사 결과를 보고한 뒤 사용자가 승인한 항목만 수정하고 다시 검증합니다. 기본은 Standard 모드이고 Quick·Deep을 지정할 수 있습니다. 프로젝트에 실제로 있는 공격 표면만 검사하고, 도구 설치·DB 다운로드·외부 송신·동적 검사는 감사 계획에서 승인받은 뒤에만 실행합니다. 아래 보안 검사 도구 스킬(Semgrep, Trivy, OSV-Scanner, Gitleaks)과 Schemathesis·k6·JMeter·curl은 각 스킬의 기본 범위에서 활용합니다. [도구 카탈로그](skills/security-audit/references/tool-catalog.md) · [평가 사례](skills/security-audit/references/evaluation.md)

## 웹 검색

| 하려는 작업 | 스킬 | 결과 |
| --- | --- | --- |
| 최신 정보, 공식 자료, 커뮤니티 후기를 찾아 원문과 날짜를 확인한다 | [web-search](docs/ko/skills/web-search.md) | 출처 링크와 날짜가 붙은 답변, 확인하지 못한 내용 |

에이전트의 내장 검색을 먼저 쓰고, 부족하면 Python 3.11 이상으로 실행하는 스크립트가 공식 API와 무료 검색 서비스로 보완합니다. 외부 검색 서비스에는 세션마다 한 번 승인받은 뒤에만 검색어나 주소를 보냅니다.

## 2D 아트 에셋

| 하려는 작업 | 스킬 | 결과 |
| --- | --- | --- |
| 게임 캐릭터와 동작, 아이콘, 일러스트, 타일과 맵 배경을 그려 바로 쓸 수 있는 에셋으로 만든다 | [art-assets](docs/ko/skills/art-assets.md) | 투명 배경 PNG, 스프라이트 시트, 타일셋, Tiled 맵과 검사 보고서 |

그림은 구독 중인 이미지 AI(Codex CLI 등)가 그리고, 투명 배경·크기·픽셀 격자·이음새·충돌은 Python 3.11 이상과 numpy, Pillow, scipy로 실행하는 스크립트가 재서 고칩니다. 요청문과 참조 그림은 장수와 받는 곳을 알리고 승인받은 뒤에만 보냅니다.

## 오픈소스 도구 스킬

도구 이름을 누르면 한국어로 사용 조건, 실행 예시, 검증 방법을 읽을 수 있습니다. 각 문서 상단에서 영어 에이전트 지침도 열 수 있습니다.

### 웹 자동화

| 하려는 작업 | 스킬 | 결과 |
| --- | --- | --- |
| 로그인처럼 클릭, 입력, 화면 전환이 이어지는 동작을 테스트한다 | [Playwright](docs/ko/skills/playwright.md) | UI 테스트 결과와 실패 시 동작 기록 |
| 이미 작성된 WebDriver 테스트를 여러 브라우저에서 확인한다 | [Selenium](docs/ko/skills/selenium.md) | 브라우저별 테스트 결과 |
| 여러 정적 웹 페이지에서 제목이나 항목 목록을 반복 수집한다 | [Scrapy](docs/ko/skills/scrapy.md) | 추출한 항목을 담은 JSON Lines 등 구조화 파일 |

### 이미지, 영상, 음성

| 하려는 작업 | 스킬 | 결과 |
| --- | --- | --- |
| 녹화 영상을 MP4로 변환하거나 영상에서 오디오를 추출한다 | [FFmpeg](docs/ko/skills/ffmpeg.md) | 변환된 영상·오디오와 코덱·길이 정보 |
| 이미지 크기나 파일 형식을 바꾸고 썸네일을 만든다 | [ImageMagick](docs/ko/skills/imagemagick.md) | 변환된 정지 이미지 |
| 이미지를 보정하거나 픽셀·영상 프레임을 분석한다 | [OpenCV](docs/ko/skills/opencv.md) | 전처리 이미지, 검출 결과 또는 측정값 |
| 녹음이나 영상 속 말에서 자막 초안을 만든다 | [Whisper](docs/ko/skills/whisper.md) | 시간 정보가 포함된 SRT 또는 전사 텍스트 |

### 문서 변환과 OCR

| 하려는 작업 | 스킬 | 결과 |
| --- | --- | --- |
| PDF 보고서의 본문과 표를 읽는 순서대로 추출한다 | [Docling](docs/ko/skills/docling.md) | Markdown 또는 구조화된 문서 데이터 |
| Markdown 문서를 제목과 표 구조를 살려 Word 문서로 바꾼다 | [Pandoc](docs/ko/skills/pandoc.md) | DOCX·HTML 등 변환 문서 |
| Word나 오피스 문서를 실제 페이지 모양대로 PDF로 내보낸다 | [LibreOffice](docs/ko/skills/libreoffice.md) | 검토 또는 배포용 PDF |
| 스캔 이미지에서 한글이나 영문 텍스트를 읽는다 | [Tesseract](docs/ko/skills/tesseract.md) | 인식 텍스트와 단어 위치·신뢰도 데이터 |

### 코드 탐색

| 하려는 작업 | 스킬 | 결과 |
| --- | --- | --- |
| 함수 이름이나 문자열이 어느 파일에 있는지 빠르게 찾는다 | [ripgrep](docs/ko/skills/ripgrep.md) | 일치한 파일과 줄 번호 |
| 코드가 파서에서 어떤 구문 구조로 해석되는지 살펴본다 | [Tree-sitter](docs/ko/skills/tree-sitter.md) | 구문 트리와 쿼리에 일치한 노드 |
| 이름이나 공백이 달라도 같은 형태의 코드를 찾는다 | [ast-grep](docs/ko/skills/ast-grep.md) | 구조가 같은 코드 위치와 변경 미리보기 |

### 데이터 처리

| 하려는 작업 | 스킬 | 결과 |
| --- | --- | --- |
| API 응답 JSON에서 필요한 필드만 골라 낸다 | [jq](docs/ko/skills/jq.md) | 필터링한 JSON 또는 조건 검사 결과 |
| YAML 설정을 읽거나 특정 값의 변경을 확인한다 | [yq](docs/ko/skills/yq.md) | 키 조회 결과 또는 변경한 YAML 미리보기 |
| 로컬 CSV·Parquet 파일을 SQL로 조인하거나 집계한다 | [DuckDB](docs/ko/skills/duckdb.md) | 쿼리 결과와 데이터 품질 지표 |
| Python에서 표를 정리하고 결측값을 처리하거나 그룹별 통계를 낸다 | [Pandas](docs/ko/skills/pandas.md) | 정리한 표와 집계 결과 |

### QA 테스트

| 하려는 작업 | 스킬 | 결과 |
| --- | --- | --- |
| 승인된 테스트 서버에서 정해진 부하로 응답 시간과 오류율을 확인한다 | [k6](docs/ko/skills/k6.md) | 요청 지표와 성능 기준 통과 여부 |
| 기존 JMeter 시나리오 파일로 테스트를 다시 실행한다 | [JMeter](docs/ko/skills/jmeter.md) | 요청별 성공 여부와 응답 시간을 담은 JTL |
| 로컬 API의 고정 예제 응답이 명세와 맞는지 확인한다 | [Schemathesis](docs/ko/skills/schemathesis.md) | OpenAPI에 정의된 상태 코드·응답 형식과 실제 결과의 차이 |

### 보안 검사

| 하려는 작업 | 스킬 | 결과 |
| --- | --- | --- |
| 소스 코드에서 승인된 규칙에 해당하는 결함 후보를 찾는다 | [Semgrep CE](docs/ko/skills/semgrep.md) | 검토할 규칙 ID, 파일, 줄 번호 |
| 로컬 프로젝트 의존성에서 알려진 취약점이 있는지 점검한다 | [Trivy](docs/ko/skills/trivy.md) | 패키지별 검출 항목, 설치 버전, 수정 버전 |
| 잠금 파일이나 SBOM의 의존성에서 OSV 기준 알려진 취약점이 있는지 점검한다 | [OSV-Scanner](docs/ko/skills/osv-scanner.md) | 패키지별 검출 항목, 설치 버전, 수정 버전, OSV ID |
| Git 작업 트리에 토큰이나 키를 실수로 넣었는지 점검한다 | [Gitleaks](docs/ko/skills/gitleaks.md) | 원문을 가린 자격 증명 노출 후보와 위치 |

### 네트워크와 성능 측정

| 하려는 작업 | 스킬 | 결과 |
| --- | --- | --- |
| 로컬 서버에 HTTP 요청을 한 번 보내 응답을 확인한다 | [cURL](docs/ko/skills/curl.md) | 응답 상태 코드, 헤더, 본문 |
| 이미 확보한 패킷 파일에서 통신 타이밍과 프로토콜을 확인한다 | [TShark](docs/ko/skills/tshark.md) | PCAP에서 추출한 프레임·시간·프로토콜 필드 |
| 로컬 명령 두 개의 실행 시간을 같은 조건에서 비교한다 | [Hyperfine](docs/ko/skills/hyperfine.md) | 반복 측정한 실행 시간과 변동 폭 |

### 다이어그램, 영상, 발표자료

| 하려는 작업 | 스킬 | 결과 |
| --- | --- | --- |
| Markdown 문서에 넣을 요청 흐름도나 시퀀스 도식을 만든다 | [Mermaid](docs/ko/skills/mermaid.md) | 흐름도·시퀀스 다이어그램 SVG 등 |
| 모듈 간 의존 관계를 노드와 연결선으로 그린다 | [Graphviz](docs/ko/skills/graphviz.md) | 방향과 배치를 지정한 그래프 |
| 클래스나 컴포넌트 구조를 UML 형식으로 표현한다 | [PlantUML](docs/ko/skills/plantuml.md) | UML 클래스·시퀀스·컴포넌트 도식 |
| 알고리즘이나 데이터 흐름의 변화를 움직임으로 설명한다 | [Manim](docs/ko/skills/manim.md) | 장면별 애니메이션과 기술 설명 MP4 |
| HTML·CSS로 모션 그래픽이나 타이틀 카드, 자막·오버레이가 있는 짧은 영상을 만든다 | [HyperFrames](docs/ko/skills/hyperframes.md) | 로컬에서 렌더링한 MP4 등 영상과 ffprobe 검증 결과 |
| 보고서·데이터로 발표를 설계하거나 완성 장표를 검수한다 | [presentation-design](docs/ko/skills/presentation-design.md) | 출처가 연결된 장표, HTML 기본 출력과 요청 형식, 렌더링 검수 결과 · [8가지 장표 미리보기](skills/presentation-design/examples/pattern-gallery/preview.md) |
| Markdown으로 작성한 기술 설명을 발표 슬라이드로 내보낸다 | [Marp](docs/ko/skills/marp.md) | HTML·PDF·PPTX 발표자료 |

## 문서 구성

에이전트는 `skills/<스킬명>/SKILL.md`와 필요한 참조 자료를 읽습니다. 도구 스킬의 실행 지침은 영어로 작성하며, 한국어 안내는 `docs/ko/skills/`에서 읽을 수 있습니다. 프로젝트 관리와 한국어 보고서 작성 스킬의 지침은 한국어입니다. 성능 최적화 판단과 보안 감사 스킬은 한국어 지침과 영어 참조 자료로 구성됩니다. 하위 에이전트 설정은 `install-agent-routing.py`가 `agent-routing/`의 지침과 모델 설정을 사용자 설정 폴더에 설치합니다.

```text
.
├── README.md
├── skills/
│   └── <스킬명>/
│       ├── SKILL.md                   # 에이전트가 읽는 실행 지침
│       └── references/ 등             # 필요할 때 여는 참조 자료, 스크립트, 예제
├── docs/
│   ├── tool-catalog.md                # 도구별 라이선스, 의존성, 공식 근거
│   ├── ko/
│   │   ├── skills/<스킬명>.md         # 도구 스킬 한국어 안내
│   │   ├── agent-routing.md           # 하위 에이전트 설치·모델 변경·검증 가이드
│   │   └── skill-router.md            # Skill Router 운영 가이드
│   └── examples/presentation-design/  # 발표 예제 PDF·PPTX와 평가 자료
├── agent-routing/
│   ├── behavior.md                    # 공통 행동 원칙
│   ├── skills.md                      # Skill Router 공통 선택 지침
│   ├── optimization.md                # 최적화 검토 수준(R0~R2) 공통 지침
│   ├── policy.md                      # 메인 작업 배정 지침
│   ├── worker.md                      # 워커 지침
│   ├── review.md                      # 독립 검토와 방향 점검 공통 규칙
│   ├── reviewers/                     # 검토자 지시문
│   ├── models.json                    # 기본 모델과 추론 강도
│   └── experimental/                  # 실험 기능: 카탈로그, 실행 기록 하네스, Hook, 평가기
├── tests/                             # 설치기, 실험 기능, 스킬 구조 테스트
├── install-skills.ps1                 # 스킬 복사 (PowerShell)
├── install-skills.sh                  # 스킬 복사 (Bash)
└── install-agent-routing.py           # 하위 에이전트 전역 설정
```

## 사용 방법

스킬을 탐색 폴더에 등록한 뒤에는 스킬 이름을 고르지 않고 원하는 작업을 말하면 됩니다. 자동 선택을 지원하는 에이전트는 등록된 스킬의 `name`과 `description`을 보고, 요청에 맞는 스킬의 `SKILL.md`를 읽을 수 있습니다. 선택 여부는 요청과 에이전트의 판단에 달려 있습니다. Codex CLI는 0.176.0부터 이름만 보고 고르므로 [설명 표시 설정](#codex-스킬-설명-표시)을 권장합니다. [Codex 스킬 문서](https://learn.chatgpt.com/docs/build-skills#how-chatgpt-and-codex-use-skills) · [Agent Skills 자동 선택 방식](https://agentskills.io/client-implementation/adding-skills-support)

| 에이전트에게 이렇게 요청하세요 | 관련 스킬 |
| --- | --- |
| “이 저장소에 새 웹 프로젝트 뼈대를 만들고, 기존 개발 환경에서 빌드할 수 있는지 확인해줘.” | project-scaffolding |
| “이 QA 로그를 바탕으로 통과, 실패, 미검증 범위를 구분해 한국어 결과 보고서를 써줘.” | korean-report-writing |
| “캐시에서 값을 찾고 없으면 원본에서 가져오는 과정을 30초 설명 영상으로 만들어줘.” | Manim |
| “이 기술 문서를 8장 발표로 설계하고 PDF에서 한글 줄바꿈까지 확인해줘.” | presentation-design |
| “완성된 Marp 원고를 PDF로 변환해줘.” | Marp |
| “주문 목록 API가 느려졌어. 원인을 찾고 최적화가 필요한지 판단해줘.” | application-optimization |
| “/security-audit 이 프로젝트를 배포 전에 Standard 모드로 감사해줘.” (직접 호출 필요) | security-audit |
| “이 휴대폰의 배터리 후기를 국내외 커뮤니티에서 올해 글만 찾아 정리해줘.” | web-search |
| “등불을 든 소년 캐릭터를 그리고 8컷 걷기 동작 시트로 만들어줘.” | art-assets |
| “로컬 헬스 체크 API의 응답 상태 코드와 헤더를 확인해줘.” | cURL |
| “이 코드와 구조가 같은 곳을 찾아서 변경할 위치를 미리 보여줘.” | ast-grep |

Codex에서는 `/skills`로 등록 여부를 확인할 수 있습니다. [Skill Router](docs/ko/skill-router.md)를 적용하면 메인과 워커가 목적·대상·결과물에 따라 필요한 절차를 고르고 단계별로 재검토합니다. 전역 지침 갱신과 스킬 복사는 별도입니다. 압축 보존 Hook은 하위 에이전트 전역 설정에서 기본으로 설치되며 `--no-hooks`로 제외할 수 있고, 로컬 실행 기록 Hook은 선택 사항입니다. Claude Code의 압축 전 갱신 안내(compact-checkpoint)를 포함해 모두 효과가 측정되지 않은 실험 기능입니다.

### 도구 스킬 복사

스킬 폴더를 에이전트가 스킬을 찾는 위치에 복사합니다. 대상 프로젝트를 터미널의 현재 폴더로 열고, 설치 스크립트 경로를 이 저장소를 내려받은 곳으로 바꿔 실행합니다. 스킬 이름을 생략하면 `skills/`의 모든 스킬을 복사하고, 위치를 생략하면 현재 프로젝트의 `.agents/skills/`에 복사합니다.

| 에이전트 | 현재 프로젝트에만 | 모든 프로젝트(사용자 폴더) |
| --- | --- | --- |
| Codex | `.agents/skills` (기본값) | `~/.agents/skills` |
| Claude Code | `.claude/skills` | `~/.claude/skills` |
| Google Antigravity | `.agents/skills` | `~/.gemini/config/skills` |
| GitHub Copilot (VS Code·CLI) | `.github/skills` | `~/.copilot/skills` |

[Codex 스킬 경로](https://learn.chatgpt.com/docs/build-skills) · [Claude Code 스킬 경로](https://code.claude.com/docs/en/skills) · [Antigravity 스킬 경로](https://antigravity.google/docs/skills/) · [GitHub Copilot 스킬 경로](https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/add-skills) · [VS Code 스킬 경로](https://code.visualstudio.com/docs/agents/reference/agent-skills-reference)

아래 예시는 Claude Code의 사용자 폴더에 복사합니다. 다른 도구에 복사하려면 PowerShell의 `$target` 또는 Bash의 `target`을 표에 나온 경로로 지정합니다.

Windows PowerShell

```powershell
$installer = 'C:\path\to\agent-skills\install-skills.ps1'
$target = "$HOME\.claude\skills"

& $installer -Destination $target -DryRun           # 복사 대상 확인
& $installer -Destination $target                   # 복사
& $installer -Destination $target -Update -DryRun   # 저장소를 갱신한 뒤 교체 대상 확인
& $installer -Destination $target -Update           # 저장소 버전으로 교체
```

macOS 또는 Linux의 Bash

```bash
installer=/path/to/agent-skills/install-skills.sh
target=~/.claude/skills

bash "$installer" --destination "$target" --dry-run           # 복사 대상 확인
bash "$installer" --destination "$target"                     # 복사
bash "$installer" --destination "$target" --update --dry-run  # 저장소를 갱신한 뒤 교체 대상 확인
bash "$installer" --destination "$target" --update            # 저장소 버전으로 교체
```

복사할 때 같은 내용의 스킬은 건너뜁니다. 같은 이름의 폴더 내용이 다르면 아무것도 복사하지 않고 충돌한 폴더를 모두 알립니다. 교체 옵션(`-Update`, `--update`)은 내용이 다른 스킬 폴더를 저장소 버전으로 통째로 바꾸므로 설치 폴더에서 직접 고친 내용도 사라집니다. 링크나 파일처럼 일반 폴더가 아닌 대상은 교체하지 않습니다. 일부 스킬만 복사하려면 `-Skill manim,marp` 또는 `--skill manim --skill marp`를 붙입니다. 스크립트는 스킬 폴더와 실행에 필요한 참조 문서만 복사하며, 한국어 안내 문서는 GitHub에서 읽을 수 있습니다. 사용할 도구와 브라우저·모델 등 실행 의존성은 각 스킬의 환경 확인 및 설치 승인 절차를 따릅니다.

### Codex 스킬 설명 표시

Codex CLI는 0.176.0부터 처음에 읽는 스킬 목록에 이름과 위치만 넣고 설명은 뺍니다. 그래서 `manim`이나 `marp`처럼 이름만으로 용도를 알기 어려운 스킬은 자동으로 선택되지 않을 수 있습니다. 설명도 읽게 하려면 아래 명령을 한 번 실행하고 Codex를 다시 시작합니다. 설치 스크립트는 이 설정을 바꾸지 않습니다.

```bash
codex features disable omit_skill_descriptions
```

이름 그대로 "설명을 빼는 기능"을 끄는 명령이며, `~/.codex/config.toml`의 `[features]`에 `omit_skill_descriptions = false`를 기록합니다. 되돌리려면 `disable` 대신 `enable`로 실행합니다. `codex features list`에서 값이 `false`인지 확인할 수 있습니다.

설명을 넣으면 세션마다 읽는 목록이 길어집니다. 이 저장소의 스킬을 모두 설치한 Codex CLI 0.178.0에서는 약 2,400자에서 13,700자로 늘었고, 잘린 설명은 없었습니다. 목록이 한도(기본값은 모델 컨텍스트의 2%)를 넘으면 Codex가 설명부터 줄입니다. 직접 호출 전용인 `security-audit`은 설정과 관계없이 목록에 나오지 않습니다. [Codex 스킬 문서](https://learn.chatgpt.com/docs/build-skills#skill-descriptions-in-codex-cli)

Codex 0.178.0은 문서에 없는 `~/.codex/skills`의 스킬도 읽습니다. 이미 그곳에 설치했다면 갱신할 때도 대상 경로를 `~/.codex/skills`로 지정하고, `~/.agents/skills`에는 또 복사하지 마세요. 이름이 같은 스킬은 합쳐지지 않아 두 번 나올 수 있습니다.

### 하위 에이전트 전역 설정

Codex, Claude Code, Google Antigravity의 메인과 워커에 [공통 행동 원칙](agent-routing/behavior.md)과 [최적화 검토 기준](agent-routing/optimization.md)을 적용하고 작업 분류와 위임 방식을 설정합니다. 이 저장소 폴더에서 실행하며 Python 3.11 이상이 필요합니다. Windows에서는 `py -3.11`, macOS·Linux에서 `python` 명령이 없으면 `python3`를 사용할 수 있습니다.

| 역할 | Codex | Claude Code | Gemini (Antigravity) |
| --- | --- | --- | --- |
| 메인 | GPT-6.2 Sol · `high` | Opus · `xhigh` | Gemini Helium · `high` |
| 표준 워커 | GPT-6.1 Terra · `medium` | Sonnet · `medium` | `inherit` |
| 경량 워커 | GPT-6 Luna · `high` | Haiku · `high` | `inherit` |
| 독립 검토·방향 점검 | GPT-6.2 Sol · `high` | Opus · `xhigh` | `inherit` 등급 |

Gemini의 `inherit`는 메인 세션에서 선택한 모델을 워커와 검토자가 상속한다는 뜻입니다. 기본 세션에서는 Gemini Helium을 상속합니다. [Antigravity 하위 에이전트 모델 설정](https://antigravity.google/docs/subagents/?app=cli)

```shell
# 설치
python install-agent-routing.py --dry-run             # 변경 예정 파일 확인
python install-agent-routing.py
python install-agent-routing.py --check               # 설치 상태 확인

# Gemini 또는 세 도구 모두 설치
python install-agent-routing.py --target gemini
python install-agent-routing.py --target all

# 세 도구의 검토자 설정을 갱신한 뒤 확인
python install-agent-routing.py --target all --update --dry-run
python install-agent-routing.py --target all --update
python install-agent-routing.py --target all --check

# compact-keep Hook 없이 설치하거나, 설치된 Hook을 제거
python install-agent-routing.py --no-hooks
python install-agent-routing.py --update --no-hooks

# 제거
python install-agent-routing.py --uninstall --dry-run
python install-agent-routing.py --uninstall
```

손으로 고친 관리 구간이나 워커가 있으면 설치기는 해당 경로를 표시하고 중단합니다. 백업한 뒤 저장소 버전으로 바꾸거나 지우려면 `--update --force` 또는 `--uninstall --force`를 사용합니다. 제거해도 `models.local.json`과 백업은 남습니다. 메인 모델과 추론 강도는 설치기가 출력하는 명령으로 새 세션에 적용합니다. [설치·모델 변경·검증 가이드](docs/ko/agent-routing.md)

`--target`을 생략하면 Codex와 Claude Code에 적용합니다. `--target gemini`는 Antigravity CLI(`agy`)용 지침과 워커를 설치하며, 출력된 세션 명령은 Gemini Helium을 사용합니다. [Antigravity CLI 설치 안내](https://antigravity.google/docs/getting-started/?tab=cli)

세 도구에서 `independent-reviewer`는 영향이 큰 변경의 계획과 결과를 검토하고, `direction-checker`는 장기 작업이 승인된 목표를 향하는지 점검합니다. [호출 조건과 검증 범위](docs/ko/agent-routing.md#독립-검토와-방향-점검)

Codex와 Claude Code에는 정책과 워커에 더해 대화 압축 때 작업 상태 파일을 다시 읽게 하는 compact-keep Hook도 기본으로 설치합니다. Hook 스크립트는 저장소 경로가 아니라 각 설정 폴더의 `agent-routing/hooks/`에 복사해 실행하고, 명령은 Claude Code `settings.json`과 Codex `hooks.json`의 `hooks` 항목에 추가합니다. 기존 설정과 다른 Hook은 그대로 둡니다. 제외하려면 `--no-hooks`를 붙이고, 설치된 Hook은 `--update --no-hooks`로 제거합니다. Claude Code에는 컨텍스트가 커지면 압축 전에 상태 파일 갱신을 안내하는 시험 기능 compact-checkpoint도 함께 설치합니다. Codex는 새 세션에서 `/hooks`로 이 Hook을 신뢰해야 실행하며 정의가 바뀌면 다시 신뢰해야 합니다. Windows에서는 Python 실행 파일 경로에 공백이나 특수문자가 없어야 하고, 그렇지 않으면 설치기가 아무것도 쓰지 않고 중단합니다. `--uninstall`은 Hook 스크립트와 설정 항목도 함께 지우며 사용자의 다른 설정은 남깁니다. 이 Hook의 효과는 측정되지 않았습니다. 동작 범위는 [압축 보존 Hook](docs/ko/skill-router.md#압축-보존-hook)에 있습니다.

## 스킬 추가 및 관리

1. 스킬은 `skills/<스킬명>/`에 추가하고 폴더명과 `SKILL.md`의 `name`을 맞춥니다. `description`은 작업이나 결과물로 시작해 기능과 사용 조건을 영어로 설명하고, 사용자가 도구 이름을 몰라도 요청할 법한 한국어 표현을 덧붙입니다. 구조화 필터가 필요하면 [선택 메타데이터](docs/ko/skill-router.md#후보-탐색과-확장)를 추가합니다. 이 메타데이터 필터는 효과가 측정되지 않은 실험 기능입니다. 사용자가 직접 호출할 때만 실행해야 하는 스킬은 frontmatter에 `disable-model-invocation: true`(Claude Code)를, 스킬 폴더에 `agents/openai.yaml`의 `policy.allow_implicit_invocation: false`(Codex)를 둡니다. [Agent Skills 표준](https://agentskills.io/specification) · [Claude Code 스킬](https://code.claude.com/docs/en/skills) · [Codex 스킬](https://learn.chatgpt.com/docs/build-skills)
2. 도구 스킬 본문에는 활성화 조건, 환경과 의존성, 설치 승인, 검증과 대안을 영어로 간결하게 작성합니다. 실행에 필요한 긴 예시는 스킬의 `references/`에 둡니다.
3. 한국어 사용 안내는 `docs/ko/skills/<스킬명>.md`에 작성하고, 설치 승인이나 실행 범위 같은 규칙을 바꿀 때는 영어 지침과 함께 갱신합니다. README의 해당 분야 표에 작업·스킬·결과를 한 줄 추가하고 한국어 문서를 연결합니다. [도구 카탈로그](docs/tool-catalog.md)에는 라이선스, 의존성 및 공식 근거를 기록합니다.
