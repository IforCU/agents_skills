# 발표자료 설계와 실제 화면 검수

보고서, 기술 문서, 사업 자료, 표를 읽어 청중에게 전달할 결론과 근거를 정리하고 발표 장표를 만듭니다. 기존 발표 파일의 디자인과 가독성도 검수할 수 있습니다. 기본 발표 언어는 한국어이며 형식 미지정 시 HTML을 제공합니다. [스킬 지침](../../../skills/presentation-design/SKILL.md)

## 요청 예시

- “이 기술 검토를 경영진용 6장 발표로 만들고, 결정 사항과 검증 한계를 넣어 PDF로 내보내줘.”
- “판매 표로 발표를 만들어줘. 합계와 분모를 유지하고, 우리 프로젝트의 포인트색을 사용해줘.”
- “이 PPTX를 실제로 열어 한글 줄바꿈, 차트 수치와 도식의 흐름을 검수해줘.”
- “이 사업 제안을 편집 가능한 PPTX로 만들어줘. 화면 시안에는 시안 표시를 남겨줘.”

기술 보고서나 장표 원고를 먼저 작성할 때는 [korean-report-writing](../../../skills/korean-report-writing/SKILL.md)을 사용합니다. 이미 작성한 Marp 원고를 변환할 때는 [Marp 사용 안내](marp.md)를 참고하세요.

## 설계와 검수 흐름

설계, 구현, 검수는 한 에이전트가 순서대로 수행할 수 있습니다. 설계안만 요청하면 원자료와 대조한 단계에서 마칩니다. 기존 발표를 검수할 때는 원본 파일을 직접 확인합니다.

| 단계 | 적용 시점 | 확인할 내용 |
| --- | --- | --- |
| 공통 원칙 | 항상 | 장표 하나에 메시지 하나를 두고 근거와 한계를 함께 표시합니다. |
| 설계 판단 | 장표를 구성하기 전 | 청중의 질문, 답과 출처, 정보 관계, 표현 방식과 검수 기준을 연결합니다. |
| 표현 패턴 | 정보 관계를 파악한 뒤 | 후보의 사용 조건과 피해야 할 경우를 대조합니다. |
| 사례 | 구체적인 배치 문제가 남거나 사용자가 요청할 때 | 해당 문제와 관련된 예시만 엽니다. |
| 평가 | 제작 후 또는 기존 발표 검수 시 | 전달력, 구도 반복, 일관성, 완성도를 실제 화면과 원자료에서 확인합니다. |

예를 들어 권한과 문서 후보가 필터에 각각 들어가면 두 입력이 합쳐지는 도식을 그립니다. 필터 담당 조직은 별도 근거가 필요합니다. 담당자가 바뀌는 절차는 담당자별 줄로 나누고, 단계마다 더해지는 범위는 계단처럼 쌓고, 화면이나 폴더 안내는 그림과 설명에 같은 번호를 붙입니다. [기술 설명을 위한 시각화 12가지](../../../skills/presentation-design/references/technical-editorial.md)

스킬 폴더에서 첫 명령으로 목적별 후보를 찾고, 두 번째 명령으로 선택한 패턴의 조건과 지원 필드만 확인할 수 있습니다.

```text
python -B scripts/patterns.py
python -B scripts/patterns.py process_flow architecture_diagram
```

같은 섹션에서 레이아웃과 시각 요소 유형이 같은 장표가 3장 이상 이어지면 명세 검사와 HTML·PPTX 빌드에서 `repeated_composition` 경고를 냅니다. 표지는 제외합니다. [기준값](../../../skills/presentation-design/rules/validation-rules.json)은 2 이상의 정수로 조정할 수 있습니다.

동일 조건의 비교나 단계별 설명에는 같은 구도를 유지할 수 있습니다. 축소판에서는 경고가 없는 장표도 함께 보고, 서로 다른 질문에 같은 구도를 써서 관계가 가려진 곳을 고칩니다.

## 등록과 실행

대상 프로젝트에서 저장소의 설치 스크립트를 실행합니다. 선택 등록은 발표 설계 스킬 폴더와 참조·예시·스크립트를 함께 복사합니다. PDF·PPTX 산출물과 평가 자료는 설치 대상이 아니라 저장소의 `docs/examples/presentation-design`에 있습니다.

```powershell
& 'C:\path\to\agent-skills\install-skills.ps1' -Skill presentation-design
```

```bash
bash /path/to/agent-skills/install-skills.sh --skill presentation-design
```

에이전트에 원자료, 청중, 발표 목적과 형식을 전달하세요. 지정할 브랜드 팔레트나 글꼴, 실제 화면 증적이 있으면 함께 제공할 수 있습니다. 장표마다 결론 하나를 중심으로 자료를 구성합니다. 조건과 예외는 의사결정 흐름도, 시간별 측정 결과는 시계열 차트, 제품 기능은 실제 화면과 필요한 부분의 확대 주석으로 표현합니다. 데이터나 동작이 확인된 범위에서 차트와 도식을 구성합니다. [정보 유형별 시각화 선택 규칙](../../../skills/presentation-design/rules/visual-selection-rules.json)

표지는 제목과 필요한 부제·식별 정보로 구성합니다. 본문은 중립 배경에 한 가지 강조색을 정하고, 글자 크기와 정렬, 여백으로 텍스트와 근거를 직접 배치합니다. 상태는 말로 표기하고 차트의 추가 색상은 계열을 구분해야 할 때 사용합니다. 결과를 보여 주는 차트는 긍정 녹색, 부정 빨간색, 미완 연한 호박색, 결과 없음 회색, 판정 불가 청회색을 기본으로 씁니다. 값의 크기를 견주는 차트는 회색으로 두고 제목이 말하는 값 하나만 빨간색으로 강조하며, 그 값이 두드러지는 이유를 제목에 적습니다. 나란한 차트에서 같은 항목은 같은 색을 씁니다. 녹색과 빨간색을 구분하기 어려운 독자를 위해 막대마다 이름과 값을 적습니다. 사용자, 브랜드, 프로젝트에서 정한 색이 있으면 묻지 않고 그 색을 쓰고, 없으면 전체를 만들기 전에 차트 한 장으로 색을 보여 주고 확인받습니다. 실제 출력에서 결론과 근거가 분명한지, 차트와 도식이 원자료와 일치하는지, 한글 줄바꿈이 자연스러운지 확인합니다. [디자인과 타이포그래피](../../../skills/presentation-design/references/design-and-typography.md) · [화면 검수 기준](../../../skills/presentation-design/references/visual-qa.md)

Big Number에서 `110명`이나 `24권`은 숫자만 크게 강조해도 한 줄에 이어서 표시합니다. `한 명`과 `260 ms`는 띄어쓰기를 유지하면서 같은 줄에 둡니다. [국립국어원 한글 맞춤법 제43항](https://www.korean.go.kr/kornorms/m/m_regltn.do)

HTML 제작에는 Python 3.10 이상, 실제 렌더링에는 설치된 Chromium이 필요합니다. PDF 렌더 검수는 Windows 내장 PDF 기능 또는 사용 가능한 Poppler를 활용합니다. 편집 가능한 PPTX는 python-pptx로 생성하고 실제 파일은 PowerPoint나 LibreOffice에서 검수합니다. 형식별 검사 상태는 결과에서 확인할 수 있습니다. [실행 명령과 형식별 조건](../../../skills/presentation-design/references/rendering.md)

## 예시와 근거

- [8가지 장표 패턴 미리보기와 근거 검증](../../../skills/presentation-design/examples/pattern-gallery/preview.md)
- [기술 브리핑 예시](../../../skills/presentation-design/examples/technical-briefing/slides.html) · [PDF](../../examples/presentation-design/technical-briefing/slides.pdf) · [편집 가능한 PPTX](../../examples/presentation-design/technical-briefing/slides.pptx)
- [연구 발표 예시](../../../skills/presentation-design/examples/research-presentation/slides.html) · [PDF](../../examples/presentation-design/research-presentation/slides.pdf) · [편집 가능한 PPTX](../../examples/presentation-design/research-presentation/slides.pptx)
- [지역 서점 사업 제안](../../../skills/presentation-design/examples/business-presentation/slides.html) · [PDF](../../examples/presentation-design/business-presentation/slides.pdf)
- [패턴별 실제 장표와 수정 사례](../../../skills/presentation-design/references/reference-index.md)
- [설계 원칙과 도구 조사](../../../skills/presentation-design/references/research.md) · [검증 결과](../../examples/presentation-design/evaluation/validation.md)
