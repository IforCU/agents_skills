# HTML 발표 검수 예시

대상 독자는 HTML 장표를 만들거나 검수하는 팀원이다. 세 장표는 저장소의 제작 절차, 기존 비교 실험의 측정값, 실제 뷰어에서 확인한 동작을 설명한다. [완성 장표](slides.html) · [장표 명세](presentation.json)

| 장표 | 원자료에서 설명할 내용 | 선택할 표현과 확인할 결과 |
| --- | --- | --- |
| S-01 | 장표 명세의 내용 검사를 마친 뒤 HTML을 만들고, 같은 HTML의 DOM과 화면을 각각 확인한다. | **Data Pipeline Diagram**. 장표 명세와 HTML은 데이터 객체로, 검사와 변환은 처리 단계로 읽혀야 한다. DOM 검사와 화면 검수의 분기를 화살표로 따라갈 수 있어야 한다. |
| S-02 | 비교 실험의 E 조건에서 화면 검수 전후에 공백을 뺀 화면 문자 수가 795자에서 740자로 바뀌었다. | **Annotated Analytical Chart**. 0에서 시작하는 공통 척도에 두 값을 그리고, 55자 감소를 수정 후 막대에 연결한다. 측정 범위를 장표에 표시한다. |
| S-03 | 서점 예시의 HTML 뷰어에서 오른쪽 위 버튼과 오른쪽 방향키로 다음 장표를 열 수 있다. | **Zoom-in Callout**. 원본 화면에 위치를 표시하고 같은 영역의 픽셀을 확대한다. 연결선은 원본 위치에서 확대 영역으로 이어지고 버튼을 가리지 않아야 한다. |

[S-01 데이터 파이프라인](previews/data-pipeline.png) · [S-02 주석형 분석 차트](previews/annotated-chart.png) · [S-03 확대 콜아웃](previews/zoom-in-callout.png)

## 근거

- **S-01**의 단계는 명세 검사, HTML 생성, DOM 배치 검사, 실제 이미지 검수 순서를 따른다. [제작 및 렌더링](../../references/rendering.md) · [검수 단계](../../references/visual-qa.md)
- **S-02**는 조건당 한 번 실행한 비교 실험에서 기술·사업 예시 각 4장, 총 8장의 본문과 출처 표기를 합산한다. 초기 측정값은 334자와 461자이며 수정 후 측정값은 308자와 432자다. [비교 실험 기록](../../../../docs/examples/presentation-design/evaluation/validation.md#다섯-가지-생성-방식-비교) · [측정 원본의 `E-initial`과 `E`](../../../../docs/examples/presentation-design/evaluation/pilot-results.json)
- **S-03**은 작동이 확인된 실제 HTML 뷰어의 캡처를 사용한다. 화면에 열린 서점 발표의 내용은 가상 사례다. [실행 가능한 발표](../business-presentation/slides.html) · [브라우저 캡처](../pattern-gallery/html-viewer-capture.png)

## 검증 결과

세 장 모두 명세 검사와 Chrome DOM 배치 검사를 통과했다. 1280×720 렌더링을 열어 처리 단계와 분기 방향, 막대 값과 0 기준선, 원본 버튼과 확대 위치를 대조했다. 한글과 라벨에 잘림이나 겹침이 없었다.

흐름도는 글자 굵기와 화살표로 데이터 객체, 처리 단계와 예외를 구분한다. 흐름도와 직접 주석을 붙인 차트는 `assertion_evidence`에 SVG로 넣고, 실제 화면 확대는 `annotated_screenshot`에 넣었다.

## 재현

스킬 디렉터리에서 실행한다. `build_example.py`는 저장소의 실험 기록과 화면 캡처에서 차트와 확대 도식을 생성하고, 기본 HTML 렌더러로 장표를 구성한다. 장표에 출처가 표시된 흐름도와 차트에서 공통 이미지 캡션을 생략한다. HTML 출력과 검수 디렉터리는 새 경로를 지정한다.

```text
python -B examples/technical-visual-storytelling/build_example.py --out out/technical-visual-storytelling.html
python -B scripts/validate_presentation.py content examples/technical-visual-storytelling/presentation.json
python -B scripts/render_presentation.py out/technical-visual-storytelling.html --out-dir out/technical-visual-storytelling-review
python -B scripts/validate_presentation.py layout out/technical-visual-storytelling-review/geometry.json --manifest examples/technical-visual-storytelling/presentation.json
```
