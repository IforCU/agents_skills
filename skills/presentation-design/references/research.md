# 발표 설계 조사 기록

2026-12-07에 아래 공식 자료와 원문을 확인했다. 설계 사례에서 관찰한 편집 방식, 특정 조건에서 측정한 연구 결과, 이 스킬에서 선택한 기본값은 적용 범위가 다르다.

## 연구와 설계 사례

| 근거 유형 | 채택한 내용과 한계 | 원문 |
| --- | --- | --- |
| 실험 연구 | 공학 전공 학생 110명의 비교에서 주장과 시각 근거를 연결한 조건이 이해도와 지연 회상에 유리했다. 묶음으로 바뀐 설계 원칙의 효과이며 제목 형식의 독립 효과나 모든 조직의 발표 효과는 이 실험에서 알 수 없다. | [Garner·Alley 논문](https://www.writing.engr.psu.edu/ae_comprehension.pdf) |
| 학습 연구 종합 | 불필요한 요소를 줄이고 대응하는 문구와 시각 근거를 가까이 두는 판단에 활용했다. 학습 실험의 원칙을 발표의 고정 글자 수나 강제 레이아웃으로 옮기지 않는다. | [Mayer·Fiorella, Cambridge Handbook](https://doi.org/10.1017/CBO9781139547369.015) |
| 정보 디자인 지침 | 차트 제목, 주석, 공통 비교 기준, 레이블, 축과 범위를 근거 전달에 사용한다. 글과 그래프의 결론을 함께 검산한다. | [ONS 데이터 시각화](https://service-manual.ons.gov.uk/data-visualisation/guidance/principles) |
| 편집 디자인 사례 | 스위스 국제 타이포그래피 양식의 그리드와 명확한 정보 위계, 비대칭 배치를 장표의 정보 우선순위에 적용한다. | [스위스 국립도서관](https://www.nb.admin.ch/en/the-international-style-1950-1970) |
| 기관·제품·국내 기술 발표 사례 | 기관용 양식에서는 일관된 제목과 표기, 제품 공개에서는 단일 화면과 메시지 중심 구성, 국내 기술 발표에서는 한글과 기술 용어가 함께 쓰이는 장표를 관찰했다. 사례의 브랜드 자산과 완성 화면은 복제하지 않는다. | [ONS PowerPoint 가이드](https://service-manual.ons.gov.uk/brand-guidelines/application/creating-powerpoint-presentations) · [Apple Events](https://www.apple.com/apple-events/) · [네이버 DEVIEW](https://deview.kr/2023) |
| 저장소 기본값 | 패턴별 정보량, 두 차례 수정, 중립색과 단일 프로젝트 강조색, HTML 우선 출력은 작업 기본값이다. 사용자 양식, 발표 거리, 내용과 검수 결과에 맞춰 조정한다. | [디자인 토큰](../assets/design-tokens.json) · [검수 규칙](../rules/validation-rules.json) |

## 생성·출력 후보

릴리스나 활동 기록은 조사 시점의 유지보수 신호다. 기록에 있는 버전을 설치 요구사항으로 고정하지 않았다.

| 후보 | 확인한 기능·활동과 라이선스 | 채택 판단 | 원문 |
| --- | --- | --- | --- |
| PPTAgent | 참조 장표 분석과 편집 기반 2단계 생성. 해당 논문 코드는 v0.2.0, 스냅샷 MIT. 같은 저장소에서 후속 연구와 릴리스가 이어진다. | 참조 구조와 생성 단계 분리에 활용. 모델·도구 실행 스택은 의존성에 포함하지 않았다. | [논문](https://arxiv.org/abs/2501.03936) · [릴리스](https://github.com/icip-cas/PPTAgent/releases) · [라이선스](https://raw.githubusercontent.com/icip-cas/PPTAgent/v0.2.0/LICENSE) |
| DeepPresenter | 실행 환경에서 결과를 관찰하고 수정하는 연구. 논문에 연결된 저장소의 v1.1.38 릴리스와 MIT 스냅샷 확인. | 이미지·렌더 결과를 근거로 수정하는 흐름에 참고했다. 보고된 실험 결과의 재현은 이 스킬의 도입 조건에 포함하지 않았다. | [논문](https://arxiv.org/abs/2602.22839) · [릴리스](https://github.com/icip-cas/PPTAgent/releases/tag/v1.1.38) · [라이선스](https://raw.githubusercontent.com/icip-cas/PPTAgent/v1.1.38/LICENSE) |
| Slidev | 브라우저 기반 Markdown 장표와 CLI 내보내기. v53.2.1 릴리스, MIT. 내보내기 경로에 따라 Chromium 또는 Playwright가 필요하며 대화형 동작과 PPTX 편집 범위가 달라진다. | 기존 Slidev 프로젝트에서 선택 가능. 기본 경로에 포함하지 않았다. | [내보내기](https://sli.dev/guide/exporting) · [릴리스](https://github.com/slidevjs/slidev/releases/tag/v53.2.1) · [라이선스](https://github.com/slidevjs/slidev/blob/main/LICENSE) |
| Marp | Markdown에서 HTML·PDF·PPTX·이미지 출력. v4.5.1 릴리스, MIT. 기본 PPTX는 슬라이드 이미지 호환성을 우선하며 편집 출력은 환경과 버전에 따라 달라진다. | 등록된 도구를 Markdown 변환에 활용한다. | [기능](https://github.com/marp-team/marp-cli#usage) · [릴리스](https://github.com/marp-team/marp-cli/releases/tag/v4.5.1) · [라이선스](https://github.com/marp-team/marp-cli/blob/main/LICENSE) |
| Reveal.js | HTML 장표와 브라우저 PDF 내보내기. 6.0.2 릴리스, MIT. HTML 발표 UX가 주된 용도다. | 기존 프로젝트에서 선택 가능. 기본 HTML은 라이브러리 없이 실행하도록 구성했다. | [PDF 안내](https://revealjs.com/pdf-export/) · [릴리스](https://github.com/hakimel/reveal.js/releases/tag/6.0.2) · [라이선스](https://github.com/hakimel/reveal.js/blob/master/LICENSE) |
| PptxGenJS | JavaScript로 기본 도형·텍스트·차트가 있는 PPTX를 작성한다. v4.0.1 릴리스, MIT. 만든 파일의 실제 표시는 별도 렌더링으로 확인한다. | 기존 Node 프로젝트의 대안. 기본 선택 경로에는 로컬에서 확인한 python-pptx를 사용한다. | [기능·라이선스](https://github.com/gitbrent/PptxGenJS) · [릴리스](https://github.com/gitbrent/PptxGenJS/releases/tag/v4.0.1) |
| Mermaid | 텍스트 소스 기반 도식. CLI 12.2.0 릴리스와 MIT 프로젝트 확인. 브라우저와 글꼴의 영향을 받고 복잡한 도식은 자동 배치 후 검수가 필요하다. | 이미 사용할 수 있을 때 편집 가능한 도식 소스와 렌더 자산을 만든다. 필수 도구는 아니다. | [도식 유형](https://mermaid.js.org/intro/) · [CLI](https://github.com/mermaid-js/mermaid-cli/releases/tag/12.2.0) · [라이선스](https://github.com/mermaid-js/mermaid/blob/develop/LICENSE) |
| SVG | W3C 공개 규격. 2026년 Candidate Recommendation Snapshot 확인. 브라우저와 오피스 도구의 글꼴·텍스트·도형 지원이 다를 수 있다. | 원본을 남기고 HTML 차트와 도식에 활용한다. 호환성에 따라 배포 형식에서 PNG를 사용한다. 제삼자 SVG의 저작권은 해당 자산에 따른다. | [W3C SVG 2](https://www.w3.org/TR/SVG2/) |

기본 HTML과 검수 명령은 Python 표준 라이브러리와 사용자 환경에 이미 설치된 Chromium을 사용한다. 편집 가능한 PPTX는 MIT 라이선스의 python-pptx를 선택할 수 있다. Office의 PDF·PNG 출력을 사용하거나 Windows 내장 PDF 렌더러의 PNG 결과로 확인한다. 외부 도구 실행과 배포는 해당 도구와 환경의 라이선스 조건을 따른다. [Chrome Headless](https://developer.chrome.com/docs/chromium/headless) · [python-pptx](https://github.com/scanny/python-pptx) · [PowerPoint 슬라이드 내보내기](https://learn.microsoft.com/en-us/office/vba/api/powerpoint.slide.export)

## 글꼴과 접근성

Pretendard와 Noto Sans KR의 OFL 조건을 확인했다. 사용 환경에 설치된 글꼴을 참조하며 이 스킬에는 글꼴 파일을 포함하지 않았다. 대체 글꼴이나 사용자 템플릿을 사용할 때 배포 조건과 실제 줄바꿈을 확인한다. 한글 조판 검수는 W3C 한국어 조판 요구사항을 참고한다. 대비 수치는 웹 WCAG 기준을 측정 가능한 경우의 출발점으로 사용한다. PPTX는 대체 텍스트, 읽기 순서, 실제 글꼴과 개체 편집 범위를 실제 파일에서 확인한다. [Pretendard](https://github.com/orioncactus/pretendard) · [Noto Sans KR OFL](https://github.com/google/fonts/blob/main/ofl/notosanskr/OFL.txt) · [W3C 한글 조판](https://www.w3.org/TR/klreq/) · [WCAG 대비](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html) · [PowerPoint 접근성](https://support.microsoft.com/en-us/accessibility/powerpoint/make-your-powerpoint-presentations-accessible-to-people-with-disabilities)
