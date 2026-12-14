# 발표 장표 패턴 미리보기

각 이미지는 Chromium에서 렌더링한 실제 장표입니다. 이미지를 선택하면 원본 크기로 볼 수 있습니다. 서점 운영과 판매 수치는 가상 예시이며, Product Showcase에는 실제로 작동하는 HTML 뷰어를 담았습니다. [전체 19장 HTML](slides.html) · [장표 명세](presentation.json) · [가상 서점 원자료](../business-presentation/source.md)

## Big Statement

판매 기록에 따라 발주량을 정한다는 메시지를 큰 제목으로 제시합니다. 작은 보조 문장은 시범 제안임을 명시합니다.

[![판매 기록을 보고 발주량을 정한다는 결론을 큰 글자로 보여 주는 장표](previews/big-statement.png)](previews/big-statement.png)

## Big Number

`24권`을 장표의 가장 큰 요소로 두고, 품목과 집계 기간, 점포 범위, 판매 완료 기준을 함께 표시합니다.

[![가상 점포의 에세이 A 2주 판매량 24권을 강조한 장표](previews/big-number.png)](previews/big-number.png)

## Grouped List

최근 2주 판매, 남은 재고, 공급 가능 수량을 세 행에 놓고 항목명과 설명을 각각 맞춰 정렬합니다.

[![판매·재고·공급의 세 항목과 설명을 두 열에 맞춰 정렬한 장표](previews/grouped-list.png)](previews/grouped-list.png)

## Split Comparison

기존 방식과 시범 제안을 같은 크기의 두 영역에 놓습니다. 양쪽에서 발주량을 정하는 기준을 비교할 수 있습니다.

[![고정 수량과 최근 2주 판매를 같은 수량 기준으로 좌우 비교한 장표](previews/split-comparison.png)](previews/split-comparison.png)

## Process Flow

기록 확인, 발주량 제안, 공급 확인 후 주문을 왼쪽에서 오른쪽으로 화살표로 연결합니다.

[![기록 확인에서 발주량 제안을 거쳐 공급 확인 후 주문으로 이어지는 장표](previews/process-flow.png)](previews/process-flow.png)

## Editorial Layout

왼쪽의 좁은 열에서 월요일 발주 계획을 읽고, 오른쪽의 넓은 열에서 확인할 기록과 주문 조건을 살펴봅니다.

[![왼쪽에 월요일 발주 계획, 오른쪽에 확인할 기록과 조건을 비대칭으로 배치한 장표](previews/editorial-layout.png)](previews/editorial-layout.png)

## Product Showcase

실제 HTML 발표 화면을 크게 배치하고, 다음 장표 버튼과 키보드 조작을 짧은 주석으로 짚습니다. [실행 가능한 예시 HTML](../business-presentation/slides.html) · [브라우저 원본 캡처](html-viewer-capture.png)

[![실제 서점 발표 HTML 뷰어의 다음 장표 버튼을 짚는 장표](previews/product-showcase.png)](previews/product-showcase.png)

## Data Storytelling

요일별 막대를 0에서 시작해 시간순으로 배열했습니다. 수·목·금의 2~3권과 토·일의 7권·9권 차이를 막대 길이와 값으로 확인할 수 있습니다.

[![가상 판매의 수·목·금 2·3·3권과 토·일 7·9권을 보여 주는 막대그래프 장표](previews/data-storytelling.png)](previews/data-storytelling.png)

## 패턴별 근거 대조

2026-12-07에 설계 지침과 공개 사례를 확인하고, 각 장표의 문구·수치·단계를 해당 원자료와 대조했습니다. 외부 출처는 표에 적은 시각 원칙과 사례를 뒷받침합니다. 여덟 패턴의 이름과 세부 배치는 스킬에서 채택한 구성입니다. [발표 설계 조사 기록](../../references/research.md)

| 패턴 | 장표를 원자료와 대조한 결과 | 적용한 설계 근거 |
| --- | --- | --- |
| Big Statement | P-01의 판매 기록 활용과 세 품목 시범 제안이 원문에 있습니다. [발주 시범 제안](../business-presentation/source.md#발주-시범-제안) | 크기 차이로 핵심 문장에 우선순위를 주었습니다. [NN/g 시각적 위계](https://www.nngroup.com/articles/visual-hierarchy-ux-definition/) |
| Big Number | P-02의 `24권`은 가상 점포 한 곳에서 2주간 판매가 완료된 에세이 A 수량입니다. [2주 판매 기록](../business-presentation/source.md#재고-기록) | 수치에 가장 큰 크기를 부여하고 한국어 숫자와 단위 명사를 한 줄에 붙였습니다. [NN/g 시각적 위계](https://www.nngroup.com/articles/visual-hierarchy-ux-definition/) · [국립국어원 한글 맞춤법 제43항](https://www.korean.go.kr/kornorms/m/m_regltn.do) |
| Grouped List | P-05의 판매·재고·공급 수량은 모두 시범안의 검토 항목입니다. [발주 시범 제안](../business-presentation/source.md#발주-시범-제안) | 항목명은 굵게, 설명은 낮은 대비로 표시하고 같은 열에 맞춰 읽는 순서를 정했습니다. [NN/g 시각적 위계](https://www.nngroup.com/articles/visual-hierarchy-ux-definition/) |
| Split Comparison | P-06은 기존 방식과 시범안에서 수량을 정하는 기준을 비교합니다. [발주 시범 제안](../business-presentation/source.md#발주-시범-제안) | 비교 가능한 표현의 척도를 맞춘다는 지침을 좌우 영역과 항목 정렬에 적용했습니다. [ONS 공통 축 척도](https://service-manual.ons.gov.uk/data-visualisation/guidance/axes-and-gridlines#consistent-axis-scales) |
| Process Flow | P-07은 기록 확인, 발주량 제안, 공급 확인 및 주문 순서를 보존합니다. [발주 시범 제안](../business-presentation/source.md#발주-시범-제안) | 순서가 확인된 활동을 노드로 두고 화살표로 연결했습니다. [ASQ 순서도 작성 절차](https://asq.org/quality-resources/flowchart) |
| Editorial Layout | P-04의 월요일, 최근 2주 판매와 남은 재고, 주문 전 공급 수량 확인이 모두 시범안에 있습니다. [발주 시범 제안](../business-presentation/source.md#발주-시범-제안) | 타이포그래피 그리드와 정렬에 관한 전시 자료를 비대칭 열과 여백에 적용했습니다. [스위스 국립도서관 국제 타이포그래피 양식](https://www.nb.admin.ch/en/the-international-style-1950-1970) |
| Product Showcase | P-13은 저장소의 실제 HTML 뷰어를 캡처했습니다. 상단 버튼과 방향키가 장표를 이동시키는지 확인했습니다. [실행 파일](../business-presentation/slides.html) · [원본 캡처](html-viewer-capture.png) | 기능을 인터페이스 안에서 보여 주고 짧은 설명을 붙인 공개 사례를 참고했습니다. [Apple Newsroom 기능 화면 사례](https://www.apple.com/newsroom/2024/06/introducing-apple-intelligence-for-iphone-ipad-and-mac/) |
| Data Storytelling | P-15의 2·3·3·7·9권과 요일이 원자료와 일치합니다. 이 5일 예시와 P-02의 2주 집계는 별개의 자료입니다. [요일별 판매](../business-presentation/source.md#패턴-예시용-요일별-판매) | 결론을 담은 제목, 0에서 시작하는 막대, 단위와 값 표기를 적용했습니다. [ONS 차트 문구](https://service-manual.ons.gov.uk/data-visualisation/guidance/chart-text) · [ONS 축 안내](https://service-manual.ons.gov.uk/data-visualisation/guidance/axes-and-gridlines) |

전체 검사 결과와 재현 방법은 [실행 검증 기록](../../../../docs/examples/presentation-design/evaluation/validation.md)에서 확인할 수 있습니다.
