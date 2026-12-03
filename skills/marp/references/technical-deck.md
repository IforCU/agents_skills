# Marp로 기술 발표자료 작성하기

발표 대상과 전달할 핵심 결론을 정하고, 슬라이드마다 설명할 개념을 하나씩 배치합니다. 긴 코드는 발췌하고, 자세한 내용은 별도 문서로 연결합니다.

## 슬라이드 예시

다음 내용을 작업 폴더의 `slides.md`에 저장합니다.

```markdown
---
marp: true
theme: default
paginate: true
---

# 캐시와 응답 시간

같은 데이터를 반복해서 읽는 요청을 캐시로 처리합니다.

---

## 요청 처리 순서

1. 캐시에서 키를 조회합니다.
2. 값이 없으면 원본에서 조회합니다.
3. 결과를 캐시에 저장하고 응답합니다.

---

## 검증 지표

- 캐시 적중률
- 응답 시간 p95
- 원본 조회 건수
```

HTML로 먼저 확인하고, 준비된 출력 폴더에 필요한 공유 형식만 생성합니다. 로컬 파일을 읽는 옵션이 필요한 경우에는 신뢰한 입력과 해당 파일로 범위를 제한합니다.

```text
marp slides.md -o out/slides.html
marp slides.md --pdf -o out/slides.pdf
marp slides.md --pptx -o out/slides.pptx
```

내보낸 파일에서 페이지가 3장인지, 슬라이드 차례와 한글, 목록, 가장자리 여백이 맞는지 확인합니다. 기본 PPTX는 미리 렌더한 이미지를 담습니다. 편집이 필수이고 설치된 버전이 지원하면 `--pptx --pptx-editable`을 검토합니다. 브라우저와 LibreOffice Impress가 필요하며, 실험 기능이므로 편집 가능 요소와 레이아웃을 실제 파일에서 확인합니다.

[Marp CLI 내보내기](https://github.com/marp-team/marp-cli#basic-usage) · [Marpit 지시문](https://marpit.marp.app/directives)
