# 발표자료 설계와 실제 화면 검수

보고서, 기술 문서, 사업 자료, 표를 읽어 청중에게 전달할 결론과 근거를 정리하고 발표 장표를 만듭니다. 기존 발표 파일의 디자인과 가독성도 검수할 수 있습니다. 기본 발표 언어는 한국어이며 형식 미지정 시 HTML을 제공합니다. [스킬 지침](../../../skills/presentation-design/SKILL.md)

## 요청 예시

- “이 기술 검토를 경영진용 6장 발표로 만들고, 결정 사항과 검증 한계를 넣어 PDF로 내보내줘.”
- “판매 표로 발표를 만들어줘. 합계와 분모를 유지하고, 우리 프로젝트의 포인트색을 사용해줘.”
- “이 PPTX를 실제로 열어 한글 줄바꿈, 차트 수치와 도식의 흐름을 검수해줘.”
- “이 사업 제안을 편집 가능한 PPTX로 만들어줘. 화면 시안에는 시안 표시를 남겨줘.”

기술 보고서나 장표 원고를 먼저 작성할 때는 [korean-report-writing](../../../skills/korean-report-writing/SKILL.md)을 사용합니다. 이미 작성한 Marp 원고를 변환할 때는 [Marp 사용 안내](marp.md)를 참고하세요.

## 등록과 실행

대상 프로젝트에서 저장소의 설치 스크립트를 실행합니다. 선택 등록은 발표 설계 스킬 폴더와 참조·예시·스크립트를 함께 복사합니다.

```powershell
& 'C:\path\to\agent-skills\install-skills.ps1' -Skill presentation-design
```

```bash
bash /path/to/agent-skills/install-skills.sh --skill presentation-design
```

에이전트에 원자료, 청중, 발표 목적과 형식을 전달하세요. 지정할 브랜드 팔레트나 글꼴, 실제 화면 증적이 있으면 함께 제공할 수 있습니다. 장표마다 결론 하나를 중심으로 자료를 구성합니다. 조건과 예외는 의사결정 흐름도, 시간별 측정 결과는 시계열 차트, 제품 기능은 실제 화면과 필요한 부분의 확대 주석으로 표현합니다. 데이터나 동작이 확인된 범위에서 차트와 도식을 구성합니다. [정보 유형별 시각화 선택 규칙](../../../skills/presentation-design/rules/visual-selection-rules.json)

표지는 제목과 필요한 부제·식별 정보로 구성합니다. 본문은 중립 배경에 한 가지 강조색을 정하고, 글자 크기와 정렬, 여백으로 텍스트와 근거를 직접 배치합니다. 상태는 말로 표기하고 차트의 추가 색상은 계열을 구분해야 할 때 사용합니다. 실제 출력에서 결론과 근거가 분명한지, 차트와 도식이 원자료와 일치하는지, 한글 줄바꿈이 자연스러운지 확인합니다. [디자인과 타이포그래피](../../../skills/presentation-design/references/design-and-typography.md) · [화면 검수 기준](../../../skills/presentation-design/references/visual-qa.md)

Big Number에서 `110명`이나 `24권`은 숫자만 크게 강조해도 한 줄에 이어서 표시합니다. `한 명`과 `260 ms`는 띄어쓰기를 유지하면서 같은 줄에 둡니다. [국립국어원 한글 맞춤법 제43항](https://www.korean.go.kr/kornorms/m/m_regltn.do)

HTML 제작에는 Python 3.10 이상, 실제 렌더링에는 설치된 Chromium이 필요합니다. PDF 렌더 검수는 Windows 내장 PDF 기능 또는 사용 가능한 Poppler를 활용합니다. 편집 가능한 PPTX는 python-pptx로 생성하고 실제 파일은 PowerPoint나 LibreOffice에서 검수합니다. 형식별 검사 상태는 결과에서 확인할 수 있습니다. [실행 명령과 형식별 조건](../../../skills/presentation-design/references/rendering.md)

## 예시와 근거

- [8가지 장표 패턴 미리보기와 근거 검증](../../../skills/presentation-design/examples/pattern-gallery/preview.md)
- [기술 브리핑 예시](../../../skills/presentation-design/examples/technical-briefing/slides.html) · [PDF](../../../skills/presentation-design/examples/technical-briefing/slides.pdf) · [편집 가능한 PPTX](../../../skills/presentation-design/examples/technical-briefing/slides.pptx)
- [연구 발표 예시](../../../skills/presentation-design/examples/research-presentation/slides.html) · [PDF](../../../skills/presentation-design/examples/research-presentation/slides.pdf) · [편집 가능한 PPTX](../../../skills/presentation-design/examples/research-presentation/slides.pptx)
- [지역 서점 사업 제안](../../../skills/presentation-design/examples/business-presentation/slides.html) · [PDF](../../../skills/presentation-design/examples/business-presentation/slides.pdf)
- [패턴별 실제 장표와 수정 사례](../../../skills/presentation-design/references/reference-index.md)
- [설계 원칙과 도구 조사](../../../skills/presentation-design/references/research.md) · [검증 결과](../../../skills/presentation-design/examples/evaluation/validation.md)
