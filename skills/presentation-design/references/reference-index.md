# 발표 디자인 참조 색인

표현 방식을 정한 뒤 구현에서 막힌 부분과 직접 관련된 예시만 연다. 예시의 수치나 구성 요소는 새 장표의 근거로 사용할 수 없다.

| 확인할 문제 | 해당 예시 |
| --- | --- |
| 하나의 산출물이 두 검사로 분기하는 위치 | [데이터 파이프라인](../examples/technical-visual-storytelling/previews/data-pipeline.png) |
| 두 측정값의 차이를 실제 막대에 연결하는 방법 | [주석형 분석 차트](../examples/technical-visual-storytelling/previews/annotated-chart.png) |
| 확대 영역과 원래 화면의 위치를 함께 보여주는 방법 | [확대 주석](../examples/technical-visual-storytelling/previews/zoom-in-callout.png) |
| 담당자가 바뀌는 지점과 긴 고정 절차를 한 장에 그리는 방법 | [담당자별 업무 흐름](../examples/technical-visual-storytelling/previews/swimlane.png) |
| 단계마다 더해지는 범위를 구분하는 방법 | [누적 범위](../examples/technical-visual-storytelling/previews/cumulative-scope.png) |
| 화면의 여러 영역, 확대 상세와 설명을 같은 번호로 잇는 방법 | [화면 번호 안내](../examples/technical-visual-storytelling/previews/screen-walkthrough.png) |
| 폴더나 메뉴를 차례로 열어 마지막 대상까지 안내하는 방법 | [경로 번호 안내](../examples/technical-visual-storytelling/previews/path-walkthrough.png) |

[기술 예시의 원자료와 검증 기준](../examples/technical-visual-storytelling/source.md) · [완성 장표](../examples/technical-visual-storytelling/slides.html)

## 패턴별 미리보기

발표 원고와 도식은 이 스킬용 가상 서점 자료를 바탕으로 작성했다. Product Showcase는 실제 HTML 발표 뷰어를 캡처했고 Annotated Screenshot은 가상 발주 도구의 시안을 사용했다. [조사 기록](research.md)

[8가지 장표의 개별 미리보기와 근거 검증](../examples/pattern-gallery/preview.md)

| 장표 | 패턴 | 렌더링 예시 |
| --- | --- | --- |
| P-01–P-04 | Big Statement, Big Number, Assertion–Evidence, Editorial Layout | [장표 01–08](../examples/pattern-gallery/preview-01.jpg) |
| P-05–P-08 | Grouped List, Split Comparison, Process Flow, Architecture Diagram | [장표 01–08](../examples/pattern-gallery/preview-01.jpg) |
| P-09–P-12 | Relationship Graph, Comparison Matrix, Timeline, Roadmap | [장표 09–16](../examples/pattern-gallery/preview-02.jpg) |
| P-13–P-16 | Product Showcase, Annotated Screenshot, Data Storytelling, State Transition | [장표 09–16](../examples/pattern-gallery/preview-02.jpg) |
| P-17–P-19 | Decision Tree, Layered Model, Status Matrix | [장표 17–19](../examples/pattern-gallery/preview-03.jpg) |

[전체 HTML 예시](../examples/pattern-gallery/slides.html) · [장표 명세](../examples/pattern-gallery/presentation.json) · [패턴 사용 조건](patterns.md)

## 수정 전후 예시

왼쪽은 가상 교정 전 장표, 오른쪽은 같은 정보에서 개선한 장표다.

| 장표 | 수정 내용 |
| --- | --- |
| P-01 | 반복하는 긴 설명을 발표 결론과 한 줄의 보충 설명으로 압축했다. |
| P-02 | 큰 수치 가까이에 단위, 품목, 기간과 집계 범위를 추가했다. |
| P-05 | 판매·재고·공급 항목을 열린 행에 놓고 항목명과 설명의 시작 위치를 맞췄다. |
| P-14 | 화면을 확대하고 주석 앵커를 실제 항목에 연결했다. |

[수정 전후 렌더링 비교](../examples/pattern-gallery/before-after.jpg) · [교정 전 장표 제작 스크립트](../examples/pattern-gallery/build_comparison.py)

## 외부 참고 사례

| 적용하려는 표현 | 참고 내용과 범위 |
| --- | --- |
| 주장과 근거 | 공학 수업의 슬라이드 비교 사례. 연구 조건과 예시 범위에서 활용한다. [Assertion–Evidence 연구](https://www.writing.engr.psu.edu/ae_comprehension.pdf) |
| 편집 배치 | 그리드, 타이포그래피, 정렬과 여백 사례. 특정 완성물의 재현 권한을 뜻하지 않는다. [스위스 국제 타이포그래피](https://www.nb.admin.ch/en/the-international-style-1950-1970) |
| 제품 공개 | 실제 기능을 강조하는 장면과 큰 메시지의 구성 사례. 제품 영상·로고·브랜드 자산은 링크로만 제공한다. [Apple Events](https://www.apple.com/apple-events/) |
| 국내 기술 발표 | 혼용 언어, 스크린샷, 구현 흐름을 살펴볼 수 있는 한국어 발표 사례. 게시자가 지정한 이용 조건을 확인한다. [네이버 DEVIEW](https://deview.kr/2023) |
| 정량 차트 | 제목·주석·축·레이블과 비교 표현을 점검할 때 참고한다. [ONS 데이터 시각화 지침](https://service-manual.ons.gov.uk/data-visualisation/guidance/principles) |
