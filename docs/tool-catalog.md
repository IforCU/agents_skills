# 오픈소스 도구 스킬 카탈로그

확인일은 2026-12-03입니다. 도구의 공식 소스와 릴리스 이력, 문서, 라이선스, 자동화 인터페이스, 로컬 실행 조건과 검증 가능성을 기준으로 선정했습니다. 도구별 명령은 공식 문서를 기준으로 작성했으며, 실제 실행과 운영체제·버전별 호환성은 확인이 필요합니다.

표의 라이선스는 **도구 배포판**에 적용됩니다. 조직 내부 사용, 재배포, 서비스 제공, 모델·규칙·글꼴 이용 조건은 사용할 판본과 조직 정책을 기준으로 확인합니다. 공식 자료 열의 버전은 조사 시점에 확인한 릴리스입니다. 설치 대상 버전은 각 프로젝트의 환경과 배포 정책을 확인해 따로 결정합니다.

## 프로젝트 관리 스킬

| 스킬 | 역할 | 활용 조건 |
| --- | --- | --- |
| [project-scaffolding](../skills/project-scaffolding/SKILL.md) | 공식 도구를 활용한 프로젝트 뼈대 및 정형 코드 생성 | 앱·개발 환경을 시작하거나 기존 프로젝트의 코드를 생성할 때 |
| [context-init](../skills/context-init/SKILL.md) | 프로젝트 관리 환경과 지식 색인 초기화 | 관리 문서를 만들거나 기존 기록을 재사용할 때 |
| [index](../skills/index/SKILL.md) | 공통 기술과 기능별 지식 색인 | 관련 문서와 코드 위치를 정리하거나 갱신할 때 |
| [sync](../skills/sync/SKILL.md) | 작업 맥락 복구 및 상태 저장 | 진행 상태를 확인하거나 작업을 재개할 때 |

각 스킬 문서에서 사용 환경과 추가 조건을 확인할 수 있습니다. 프로젝트 생성기의 버전·의존성·공식 자료는 `project-scaffolding`의 분야별 참조에 있습니다.

## 보고서 작성 스킬

| 스킬 | 역할 | 활용 조건 |
| --- | --- | --- |
| [korean-report-writing](../skills/korean-report-writing/SKILL.md) | 기술 조사·개발·검증 결과의 한국어 보고와 발표 구성 | 원자료를 근거로 한국어 보고서나 장표 초안을 작성·교정할 때. [작성 기준의 근거](../skills/korean-report-writing/references/sources.md) |

## 성능 최적화 판단 스킬

| 스킬 | 역할 | 활용 조건 |
| --- | --- | --- |
| [application-optimization](../skills/application-optimization/SKILL.md) | 확인된 비효율·성능 문제의 최적화 적용 여부 판단과 검증 | 대량 데이터·외부 I/O·동시성 작업에서 비효율 신호나 성능 문제가 확인됐을 때. 외부 도구 의존성은 없고, 판단 근거 링크는 각 영역 참조 파일에 있다(2026-12-17 확인). [평가 사례](../skills/application-optimization/references/evaluation.md) |

## 보안 감사 스킬

| 스킬 | 역할 | 활용 조건 |
| --- | --- | --- |
| [security-audit](../skills/security-audit/SKILL.md) | 기능 구현을 마친 프로젝트 전체의 배포 전 보안 감사: 공격 표면 분석, 도구 선택·실행 기록, 탐지 결과 검증, 위험도 보고 | 사용자가 `/security-audit`(Claude Code) 또는 `$security-audit`(Codex)로 직접 호출할 때만. 필수 외부 도구는 없고 Python 3.11 이상 표준 라이브러리 스크립트를 쓴다. 감사 도구는 [도구 카탈로그](../skills/security-audit/references/tool-catalog.md)에서 고르며 설치·DB 다운로드·외부 송신은 감사 계획 승인 후에만(2026-12-17 확인). [평가 사례](../skills/security-audit/references/evaluation.md) |

## 웹 검색 스킬

| 스킬 | 역할 | 활용 조건 |
| --- | --- | --- |
| [web-search](ko/skills/web-search.md) | 공개 웹과 커뮤니티 검색, 페이지 읽기, 출처와 날짜 확인 | 최신 정보나 출처가 필요할 때. Python 3.11 이상 표준 라이브러리만 쓴다. Exa·You.com·Jina·grep.app·Context7에는 승인 후에만 검색어나 주소를 보낸다. 자바스크립트가 필요한 페이지는 설치된 Chrome·Edge로 읽는다(2026-12-30 확인). [정보원 목록](../skills/web-search/references/sources.md) |

## 2D 아트 에셋 스킬

| 스킬 | 역할 | 활용 조건 |
| --- | --- | --- |
| [art-assets](ko/skills/art-assets.md) | 이미지 AI가 그린 그림을 투명 배경, 동작 시트, 픽셀 그림, 타일셋, 맵 데이터로 가공하고 검사 | 2D 게임이나 앱에 쓸 그림을 만들 때. Python 3.11 이상과 [numpy](https://github.com/numpy/numpy)(BSD-3-Clause), [Pillow](https://github.com/python-pillow/Pillow)(MIT-CMU), [scipy](https://github.com/scipy/scipy)(BSD-3-Clause)를 쓴다. 그림 생성은 ChatGPT로 로그인된 Codex CLI나 사용자의 구독 AI로 하며 승인 후에만 요청문과 참조 그림을 보낸다. 생성한 그림의 이용 조건은 해당 서비스의 약관을 확인한다. 원리는 [agent-sprite-forge](https://github.com/0x0funky/agent-sprite-forge)(MIT)를 참고했고 코드는 새로 작성했다(2026-12-31 확인) |

## 웹 탐색 및 브라우저

| 스킬 | 활용 조건 | 인터페이스 | 로컬 실행에 필요한 항목 | 도구 라이선스 | 공식 자료 |
| --- | --- | --- | --- | --- | --- |
| [Playwright](ko/skills/playwright.md) | 로컬 웹 UI에서 클릭, 입력, 탐색을 검증하거나 테스트 실패의 trace가 필요할 때 | CLI · Node.js SDK | 프로젝트 런타임, 버전에 맞는 브라우저 바이너리와 OS 라이브러리 | [Apache-2.0](https://github.com/microsoft/playwright) | [문서](https://playwright.dev/docs/test-cli) · [v1.65.2](https://github.com/microsoft/playwright/releases/tag/v1.65.2) |
| [Selenium](ko/skills/selenium.md) | 기존 WebDriver 테스트, 명시된 브라우저 매트릭스, 프로젝트가 쓰는 언어에서 UI를 검증할 때 | WebDriver SDK | 프로젝트 바인딩, 호환 브라우저 및 WebDriver | [Apache-2.0](https://github.com/SeleniumHQ/selenium) | [문서](https://www.selenium.dev/documentation/webdriver/getting_started/first_script/) · [4.54.0](https://www.selenium.dev/downloads/) |
| [Scrapy](ko/skills/scrapy.md) | 정적 HTML에서 반복적으로 항목을 추출하고 구조화된 파일을 생성할 때 | CLI · Python SDK | 프로젝트 가상환경, spider, 테스트용 HTML 또는 허용된 URL | [BSD-3-Clause](https://github.com/scrapy/scrapy) | [문서](https://docs.scrapy.org/en/latest/topics/commands.html) · [2.20.0](https://github.com/scrapy/scrapy/releases/tag/2.20.0) |

## 이미지·영상·음성

| 스킬 | 활용 조건 | 인터페이스 | 로컬 실행에 필요한 항목 | 도구 라이선스 | 공식 자료 |
| --- | --- | --- | --- | --- | --- |
| [FFmpeg](ko/skills/ffmpeg.md) | 동영상 변환·자르기, 오디오 추출, 스트림 검사와 최종 영상 납품을 자동화할 때 | CLI · 라이브러리 | ffmpeg, ffprobe, 필요한 코덱·필터 | [LGPL-2.1-or-later 기본. 빌드에 따라 GPL 또는 재배포 제한](https://ffmpeg.org/legal.html) | [문서](https://ffmpeg.org/ffmpeg.html) · [9.1](https://ffmpeg.org/download.html) |
| [ImageMagick](ko/skills/imagemagick.md) | 정지 이미지의 크기, 포맷, 배경, 썸네일을 일괄 정리할 때 | CLI · SDK | ImageMagick 7, 입력 형식 지원, 필요한 경우 위임 도구와 글꼴 | [ImageMagick License](https://imagemagick.org/script/license.php) | [문서](https://imagemagick.org/script/command-line-processing.php) · [7.1.2-36](https://github.com/ImageMagick/ImageMagick/releases/tag/7.1.2-36) |
| [OpenCV](ko/skills/opencv.md) | 이미지 전처리, 색 공간 변환, 특징량·기하 측정이나 프레임 단위 알고리즘이 필요할 때 | Python · C++ SDK | 프로젝트의 cv2 또는 C++ 빌드, 코덱·모델은 작업별 확인 | [Apache-2.0 (4.5.0 이상. 구배포판은 별도 확인)](https://github.com/opencv/opencv) | [문서](https://docs.opencv.org/4.x/db/deb/tutorial_display_image.html) · [5.1.0](https://github.com/opencv/opencv/releases/tag/5.1.0) |
| [Whisper](ko/skills/whisper.md) | 로컬 음성에서 자막이나 초벌 전사본을 만들 때 | CLI · Python SDK | Python, PyTorch, FFmpeg, 승인된 로컬 체크포인트 | [MIT (OpenAI 코드·공개 모델 가중치)](https://github.com/openai/whisper) | [문서](https://github.com/openai/whisper#command-line-usage) · [v20250625](https://github.com/openai/whisper/releases/tag/v20250625) |

## 문서 및 OCR

| 스킬 | 활용 조건 | 인터페이스 | 로컬 실행에 필요한 항목 | 도구 라이선스 | 공식 자료 |
| --- | --- | --- | --- | --- | --- |
| [Docling](ko/skills/docling.md) | PDF에서 페이지 레이아웃·표·읽기 순서를 살려 Markdown 또는 구조 데이터를 추출할 때 | CLI · Python SDK | Python, 파이프라인 모델, OCR 엔진·언어 데이터 | [MIT. 선택한 모델과 OCR 엔진은 별도 확인](https://github.com/docling-project/docling) | [문서](https://docling-project.github.io/docling/reference/cli/) · [v2.156.0](https://github.com/docling-project/docling/releases/tag/v2.156.0) |
| [Pandoc](ko/skills/pandoc.md) | Markdown, HTML, DOCX 등 작성 문서의 구조를 다른 포맷으로 옮길 때 | CLI · Haskell 라이브러리 | pandoc, 필요 시 reference DOCX나 PDF 엔진 | [GPL-2.0-or-later](https://github.com/jgm/pandoc) | [문서](https://pandoc.org/MANUAL.html) · [3.14](https://github.com/jgm/pandoc/releases/tag/3.14) |
| [LibreOffice](ko/skills/libreoffice.md) | Office 문서를 PDF로 렌더링하고 오피스 파일 간 변환을 수행할 때 | CLI · UNO | soffice, 변환 필터, 원본 글꼴, 쓰기 가능한 프로필 | [MPL-2.0 중심. 구성 요소는 배포판별 확인](https://www.libreoffice.org/about-us/licenses/) | [문서](https://help.libreoffice.org/latest/en-US/text/shared/guide/start_parameters.html) · [26.8.3](https://www.libreoffice.org/release-notes/) |
| [Tesseract](ko/skills/tesseract.md) | 스캔 이미지에서 확인 가능한 텍스트·TSV OCR 결과를 얻을 때 | CLI · C++ API | tesseract, 입력 이미지, 언어별 traineddata | [Apache-2.0. 언어 데이터 출처도 확인](https://github.com/tesseract-ocr/tesseract) | [문서](https://tesseract-ocr.github.io/tessdoc/Command-Line-Usage.html) · [5.5.5](https://github.com/tesseract-ocr/tesseract/releases/tag/5.5.5) |

## 코드 탐색 및 분석

| 스킬 | 활용 조건 | 인터페이스 | 로컬 실행에 필요한 항목 | 도구 라이선스 | 공식 자료 |
| --- | --- | --- | --- | --- | --- |
| [ripgrep](ko/skills/ripgrep.md) | 함수 이름이나 문자열의 위치, 참조, 파일 경로를 빠르게 찾을 때 | CLI | rg, 대상 디렉터리와 파일 형식 | [MIT OR Unlicense](https://github.com/BurntSushi/ripgrep) | [문서](https://github.com/BurntSushi/ripgrep/blob/master/GUIDE.md) · [16.0.0](https://github.com/BurntSushi/ripgrep/releases/tag/16.0.0) |
| [Tree-sitter](ko/skills/tree-sitter.md) | 부분적으로 잘못된 소스도 구문 트리로 확인하거나 언어 문법 노드에 쿼리를 적용할 때 | CLI · 파서 라이브러리 | tree-sitter CLI, 해당 언어 문법과 로컬 파서 빌드 또는 기존 아티팩트 | [MIT](https://github.com/tree-sitter/tree-sitter) | [문서](https://tree-sitter.github.io/tree-sitter/cli/parse.html) · [v0.27.2](https://github.com/tree-sitter/tree-sitter/releases/tag/v0.27.2) |
| [ast-grep](ko/skills/ast-grep.md) | 서로 다른 공백·이름을 가진 동일한 코드 구문을 찾아 검토하거나 리팩터링 후보를 고를 때 | CLI | ast-grep 또는 설치된 sg, 입력 언어 파서 | [MIT](https://github.com/ast-grep/ast-grep) | [문서](https://ast-grep.github.io/reference/cli/run.html) · [0.51.3](https://github.com/ast-grep/ast-grep/releases/tag/0.51.3) |

## 데이터 처리

| 스킬 | 활용 조건 | 인터페이스 | 로컬 실행에 필요한 항목 | 도구 라이선스 | 공식 자료 |
| --- | --- | --- | --- | --- | --- |
| [jq](ko/skills/jq.md) | JSON을 필터링, 재구조화하고 기계가 읽을 수 있는 조건을 검증할 때 | CLI | jq, 올바른 JSON 입력과 예상 스키마 | [MIT](https://github.com/jqlang/jq) | [문서](https://jqlang.org/manual/) · [jq-1.8.2](https://github.com/jqlang/jq/releases/tag/jq-1.8.2) |
| [yq (Mike Farah)](ko/skills/yq.md) | YAML 키를 조회하거나 매니페스트·설정을 구조적으로 바꿀 때 | CLI | Mike Farah의 Go 구현, 작업에 맞는 yq 버전 | [MIT](https://github.com/mikefarah/yq) | [문서](https://mikefarah.gitbook.io/yq/commands/evaluate) · [v4.54.3](https://github.com/mikefarah/yq/releases/tag/v4.54.3) |
| [DuckDB](ko/skills/duckdb.md) | CSV·Parquet 등의 로컬 파일에서 스키마, 조인, 집계와 데이터 품질을 SQL로 확인할 때 | CLI · Python SDK | duckdb CLI 또는 패키지, 스캔 대상 로컬 파일, 필요한 확장 | [MIT](https://github.com/duckdb/duckdb) | [문서](https://duckdb.org/docs/stable/clients/cli/overview) · [v2.0.1](https://github.com/duckdb/duckdb/releases/tag/v2.0.1) |
| [Pandas](ko/skills/pandas.md) | 이미 Python으로 처리하는 표의 정리, 결측치 처리, 집계, 변환을 재현 가능하게 작성할 때 | Python SDK | 프로젝트 Python, pandas, 파일 형식별 선택 엔진 | [BSD-3-Clause](https://github.com/pandas-dev/pandas) | [문서](https://pandas.pydata.org/docs/reference/api/pandas.read_csv.html) · [v3.1.2](https://github.com/pandas-dev/pandas/releases/tag/v3.1.2) |

## QA 및 테스트

| 스킬 | 활용 조건 | 인터페이스 | 로컬 실행에 필요한 항목 | 도구 라이선스 | 공식 자료 |
| --- | --- | --- | --- | --- | --- |
| [k6](ko/skills/k6.md) | 승인된 테스트 환경에서 고정 시나리오의 응답 시간과 오류율 기준을 검증할 때 | CLI · JavaScript 테스트 | k6, 대상과 부하 한도가 정의된 프로젝트 테스트 스크립트 | [AGPL-3.0](https://github.com/grafana/k6) | [문서](https://grafana.com/docs/k6/latest/using-k6/thresholds/) · [v2.4.0](https://github.com/grafana/k6/releases/tag/v2.4.0) |
| [JMeter](ko/skills/jmeter.md) | 기존 JMX 시나리오의 로컬 스모크 테스트와 성능 기준을 검증할 때 | CLI · JMX | 지원 Java, JMeter, JMX 파일과 필요한 플러그인 | [Apache-2.0](https://github.com/apache/jmeter) | [문서](https://jmeter.apache.org/usermanual/get-started.html) · [5.6.3](https://jmeter.apache.org/changes.html) |
| [Schemathesis](ko/skills/schemathesis.md) | 개발 중인 읽기 전용 로컬 API의 고정 예제 응답이 OpenAPI 계약과 맞는지 확인할 때 | CLI · Python SDK | Python 또는 설치된 CLI, 로컬 API, 테스트 예제가 포함된 계약 | [MIT](https://github.com/schemathesis/schemathesis) | [문서](https://schemathesis.readthedocs.io/en/stable/reference/cli/) · [v4.34.4](https://github.com/schemathesis/schemathesis/releases/tag/v4.34.4) |

## 보안 및 코드 품질

| 스킬 | 활용 조건 | 인터페이스 | 로컬 실행에 필요한 항목 | 도구 라이선스 | 공식 자료 |
| --- | --- | --- | --- | --- | --- |
| [Semgrep Community Edition](ko/skills/semgrep.md) | 개발 중인 소스에서 승인된 규칙으로 결함 후보를 찾아 리뷰하고 수정 우선순위를 정할 때 | CLI | Semgrep CE, 로컬 규칙, 필요한 언어 지원 | [LGPL-2.1 (CE 엔진). 규칙별 별도 확인](https://semgrep.dev/products/community-edition) | [문서](https://semgrep.dev/docs/cli-reference) · [v1.187.0](https://github.com/semgrep/semgrep/releases/tag/v1.187.0) |
| [Trivy](ko/skills/trivy.md) | 로컬 프로젝트의 의존성 목록에서 알려진 취약점 후보를 찾고 설치 버전과 수정 여부를 확인할 때 | CLI | trivy, 신선도가 확인된 로컬 DB, 대상 파일 또는 기존 이미지 | [Apache-2.0. DB와 스캔 대상은 별도](https://github.com/aquasecurity/trivy) | [문서](https://trivy.dev/docs/latest/guide/advanced/air-gap/) · [v0.77.0](https://github.com/aquasecurity/trivy/releases/tag/v0.77.0) |
| [OSV-Scanner](ko/skills/osv-scanner.md) | 사용자가 OSV나 OSV-Scanner를 지정했거나 잠금 파일·SBOM의 의존성을 OSV 데이터와 대조해 취약점 후보와 수정 버전을 확인할 때 | CLI | osv-scanner(버전 고정, 체크섬 대조), 오프라인 모드용 로컬 OSV DB(생태계별 all.zip), 대상 잠금 파일 또는 SBOM. 온라인 모드는 의존성 목록이 외부로 전송되므로 승인 후에만 사용 | [Apache-2.0. DB와 스캔 대상은 별도](https://github.com/google/osv-scanner) | [문서](https://google.github.io/osv-scanner/) · [v2.7.1](https://github.com/google/osv-scanner/releases/tag/v2.7.1) |
| [Gitleaks](ko/skills/gitleaks.md) | 사용자가 관리하는 작업 트리에서 실수로 포함된 자격 증명 후보를 찾을 때 | CLI | gitleaks, 허용된 로컬 파일 또는 Git 이력, 로컬 규칙 | [MIT (CLI). 별도 GitHub Action 조건 확인](https://github.com/gitleaks/gitleaks) | [문서](https://github.com/gitleaks/gitleaks#commands) · [v8.30.1](https://github.com/gitleaks/gitleaks/releases/tag/v8.30.1) |

## 네트워크 및 시스템

| 스킬 | 활용 조건 | 인터페이스 | 로컬 실행에 필요한 항목 | 도구 라이선스 | 공식 자료 |
| --- | --- | --- | --- | --- | --- |
| [cURL](ko/skills/curl.md) | 로컬 HTTP 응답의 헤더·본문·상태를 분리해 확인하거나 명시적으로 허용된 파일 전송을 재현할 때 | CLI · libcurl API | curl, 허용된 로컬 테스트 엔드포인트, TLS가 필요하면 신뢰된 CA | [curl license (SPDX curl)](https://curl.se/docs/copyright.html) | [문서](https://curl.se/docs/manpage.html) · [8.23.0](https://curl.se/changes.html) |
| [TShark](ko/skills/tshark.md) | 이미 확보한 패킷 파일에서 프로토콜, 시간, 필드를 추출해 네트워크 문제를 진단할 때 | CLI | tshark, 분석 허가가 있는 로컬 PCAP 또는 PCAPNG | [GPL-2.0-or-later (Wireshark 배포판 확인)](https://gitlab.com/wireshark/wireshark) | [문서](https://www.wireshark.org/docs/man-pages/tshark.html) · [Wireshark 5.0.0](https://www.wireshark.org/docs/relnotes/) |
| [Hyperfine](ko/skills/hyperfine.md) | 두 로컬 명령을 같은 데이터와 환경으로 반복 벤치마크할 때 | CLI | hyperfine, 실행 가능한 로컬 비교 명령과 동일한 입력 | [MIT OR Apache-2.0](https://github.com/sharkdp/hyperfine) | [문서](https://github.com/sharkdp/hyperfine#usage) · [v2.0.0](https://github.com/sharkdp/hyperfine/releases/tag/v2.0.0) |

## 시각화 및 콘텐츠

`presentation-design`은 발표 설계와 실제 파일 검수를 다루는 저장소 스킬입니다. Python 표준 라이브러리와 설치된 Chromium을 기본 경로로 사용합니다. PDF 이미지화와 편집 가능한 PPTX에는 실행 환경에 맞는 도구를 선택합니다. 서드파티 도구와 글꼴의 라이선스 및 적용 범위는 [발표 설계 조사 기록](../skills/presentation-design/references/research.md)에서 확인할 수 있습니다.

| 스킬 | 활용 조건 | 인터페이스 | 로컬 실행에 필요한 항목 | 도구 라이선스 | 공식 자료 |
| --- | --- | --- | --- | --- | --- |
| [Mermaid CLI](ko/skills/mermaid.md) | Markdown과 함께 버전 관리하는 흐름도·시퀀스를 SVG 등으로 만들 때 | CLI | mmdc, 호환 Node.js와 Puppeteer 브라우저, 글꼴 | [MIT](https://github.com/mermaid-js/mermaid-cli) | [문서](https://github.com/mermaid-js/mermaid-cli#usage) · [12.2.0](https://github.com/mermaid-js/mermaid-cli/releases/tag/12.2.0) |
| [Graphviz](ko/skills/graphviz.md) | 방향 그래프와 의존성처럼 DOT에서 그래프 레이아웃을 정밀하게 지정할 때 | CLI · 라이브러리 | dot, 필요한 레이아웃 엔진·출력 플러그인·글꼴 | [EPL-2.0. 이전 배포판은 별도 확인](https://graphviz.org/license/) | [문서](https://graphviz.org/doc/info/command.html) · [16.1.2](https://graphviz.org/download/) |
| [PlantUML](ko/skills/plantuml.md) | 텍스트로 버전 관리되는 UML 클래스·시퀀스·컴포넌트 도식을 렌더할 때 | CLI · Java JAR | 로컬 Java 및 PlantUML JAR, 다이어그램별 Graphviz·글꼴 | [GPL-3.0-or-later 배포판 기준. 판본별 별도 라이선스](https://plantuml.com/license) | [문서](https://plantuml.com/command-line) · [v1.2026.10](https://plantuml.com/download) |
| [Manim Community Edition](ko/skills/manim.md) | 캐시 흐름, 알고리즘 상태, 수식 유도처럼 시간에 따라 변하는 기술 개념을 장면으로 설명할 때 | CLI · Python SDK | 프로젝트 Python, Manim CE, Cairo 렌더러, Pango·글꼴, 수식 사용 시 로컬 LaTeX | [MIT](https://github.com/ManimCommunity/manim) | [문서](https://docs.manim.community/en/stable/tutorials/quickstart.html) · [v0.22.1](https://github.com/ManimCommunity/manim/releases/tag/v0.22.1) |
| [HyperFrames CLI](ko/skills/hyperframes.md) | HTML·CSS·GSAP 컴포지션으로 모션 그래픽, 타이틀 카드, 자막·오버레이 영상을 만들어 MP4 등으로 렌더링할 때 | CLI | Node.js 22.19 이상, FFmpeg, 헤드리스 Chrome(첫 실행 시 다운로드 가능), 버전 고정한 `hyperframes` npm 패키지, 익명 사용 통계는 환경 변수로 끔 | [Apache-2.0](https://github.com/heygen-com/hyperframes) | [문서](https://hyperframes.heygen.com) · [v0.10.43](https://github.com/heygen-com/hyperframes/releases/tag/v0.10.43) |
| [Marp CLI](ko/skills/marp.md) | 기술 발표 내용을 Markdown으로 버전 관리하고 HTML·PDF·PPTX로 내보낼 때 | CLI | Marp CLI, 설치 방식에 따라 Node.js, PDF·PPTX용 지원 브라우저, 로컬 글꼴 | [MIT](https://github.com/marp-team/marp-cli) | [문서](https://github.com/marp-team/marp-cli#usage) · [v4.5.1](https://github.com/marp-team/marp-cli/releases/tag/v4.5.1) |

## 선택 예시

- 최신 정보와 출처 확인은 web-search, 정해진 페이지에서 항목을 대량으로 모으는 작업은 Scrapy를 선택합니다.
- 게임과 앱에 쓸 그림을 새로 그리거나 배경을 빼는 작업은 art-assets, 단순한 크기·형식 변환은 ImageMagick, 이미지 측정은 OpenCV를 선택합니다.
- 웹 화면 동작은 Playwright, 기존 WebDriver 프로젝트는 Selenium, 정적 HTML 반복 수집은 Scrapy를 선택합니다.
- 텍스트 위치는 ripgrep, 원시 구문 트리는 Tree-sitter, 구조 기반 검색과 변경 미리보기는 ast-grep을 선택합니다.
- PDF 구조 추출은 Docling, 포맷 변환은 Pandoc, Office 서식 렌더링은 LibreOffice, 이미지 OCR은 Tesseract를 선택합니다.
- JSON·YAML 구조 변환은 jq·yq, 로컬 SQL 집계는 DuckDB, 프로젝트 Python 데이터 처리는 Pandas를 선택합니다.
- 기술 설명 영상의 장면은 Manim, 인코딩·내레이션 합성은 FFmpeg, 음성 자막 초안은 Whisper로 처리합니다. Markdown 발표자료는 Marp로 만들고 정적 도식이 필요하면 Mermaid·Graphviz·PlantUML을 함께 사용합니다.
