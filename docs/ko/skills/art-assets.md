# 2D 아트 에셋

게임 캐릭터와 동작, 아이콘, 일러스트, 타일과 맵 배경을 그려 투명 배경과 규격을 맞춘 에셋으로 만들 때 사용한다.

[에이전트용 지침](../../../skills/art-assets/SKILL.md) · [그림 요청문 작성](../../../skills/art-assets/references/prompting.md) · [캐릭터와 동작](../../../skills/art-assets/references/sprites.md) · [타일과 맵](../../../skills/art-assets/references/maps.md)

## 원리

그림은 구독 중인 이미지 AI가 그린다. 이미지 AI가 지키지 못하는 것은 스크립트가 재서 고치고, 잴 수 없는 것은 에이전트와 사용자가 눈으로 확인한다.

| 이미지 AI가 못 지키는 것 | 스킬이 하는 일 |
| --- | --- |
| 진짜 투명 배경 | 단색 배경으로 그리게 한 뒤, 가장자리의 섞인 색까지 계산해 배경을 뺀다 |
| 컷마다 같은 크기와 위치 | 모든 컷에 배율 하나와 기준점 하나를 쓰고, 정수 픽셀로만 옮긴다 |
| 고른 픽셀 격자 | 그려진 격자를 재서 칸마다 한 픽셀로 읽는다. 격자가 없으면 거부한다 |
| 이어지는 타일 | 재질만 그리게 하고, 경계 16가지는 스크립트가 만든 뒤 이웃하는 조합을 모두 비교한다 |
| 그림과 맞는 충돌 | 충돌, 출구, 시작점을 데이터로 따로 쓰고, 걸어서 닿는지 계산한다 |

검사를 통과했다고 그림이 좋은 것은 아니다. 결과 보고서의 `not_proven`에 눈으로 봐야 할 항목이 적혀 있다.

## 선택 기준

2D 캐릭터, 동작 컷, 아이콘, 소품, 이펙트, 일러스트, 바닥 타일, 맵, 스크롤 배경을 만들거나, 이미지 AI가 그린 그림을 에셋으로 다듬을 때 사용한다. 단순한 크기 조절과 형식 변환은 ImageMagick, 사진 측정은 OpenCV, 도식은 Mermaid나 Graphviz를 쓴다. 영상, 3D, 소리, 유료 이미지 API, Tiled가 아닌 엔진 전용 형식은 다루지 않는다.

## 환경과 승인

Python 3.11 이상과 numpy, Pillow, scipy가 필요하다. 그림을 다듬는 작업은 모두 오프라인이다.

그림을 새로 그릴 때는 요청문과 참조 그림이 이미지 AI 회사로 전송되고 구독 한도를 쓴다. 에이전트는 보내기 전에 받는 곳, 장수, 함께 보낼 파일을 알리고 승인을 받는다. 로그인되어 있다는 것은 승인이 아니다.

| 순서 | 그림을 얻는 방법 | 설명 |
| --- | --- | --- |
| 1 | 에이전트에 들어 있는 그림 도구 | Codex, Grok, Antigravity 등에서 실행할 때 |
| 2 | Codex CLI | ChatGPT로 로그인된 Codex를 스크립트가 호출한다. Claude Code에서 쓸 수 있다 |
| 3 | 그 밖의 구독 AI | 스크립트가 요청문과 참조 그림을 폴더로 준비한다. 사용자가 ChatGPT, Gemini, Grok 등에 넣고 받은 그림을 돌려준다 |

Codex CLI를 호출할 때는 셸, 웹, 플러그인을 끄고 빈 임시 폴더에서 실행하며, API 키를 넘기지 않는다. 참조 그림은 위치 정보 같은 메타데이터를 뺀 사본으로 보낸다. 다만 Codex CLI는 모든 세션에 사용자의 전역 지침 파일(`~/.codex/AGENTS.md`)을 함께 보내며, 이를 끄는 설정이 없다. 이 파일이 있으면 실행 전 계획의 `also_sent`에 표시된다. 저장 경로에 들어 있는 운영체제 사용자 이름도 Codex를 통해 전달될 수 있다.

## 실행과 검증

```text
python scripts/art_assets.py key-plan --colors "#1f7a7a,#e07a2c"
python scripts/art_assets.py generate --route codex --prompt-file walk.txt --reference master.png
python scripts/art_assets.py cut --input walk.png --layout frames --rows 2 --cols 4 --height 160 --out art/walk
python scripts/art_assets.py pixelize --input robot.png --colors 16 --out art/robot
python scripts/art_assets.py tiles --material grass=grass.png --material water=water.png --tile 64 --out art/tiles
python scripts/art_assets.py map check --map map/map.json --out art/map-check
```

- **그림 생성:** `generate`는 계획만 출력하고 아무것도 보내지 않는다. 승인받은 뒤 계획에 적힌 `approval_id`와 `--execute`를 붙여야 실행된다. 요청문, 참조 그림, 장수, 실행할 프로그램이 달라지면 실행을 거부한다. 한 장에 보통 30초, 길면 5분이 걸린다.
- **결과:** 명령마다 새 폴더에 결과, `report.json`, 밝은 배경과 어두운 배경에 올린 `review.png`를 만든다. 검사에 실패하면 결과를 남기지 않는다. 기존 폴더는 덮어쓰지 않는다.
- **순서:** 기준 그림 한 장을 먼저 승인받고, 나머지는 그 그림을 첨부해서 만든다. 잘못된 부분은 새로 그리지 않고 "이것만 바꿔라"로 고친다.
- **게임에서 쓰기:** 동작은 Aseprite 형식 JSON 시트로, 맵은 Tiled `.tmj`로 내보낸다. 픽셀 그림은 엔진에서 정수배 확대와 최근접 필터를 쓴다.

## 알려진 한계

2026-12-31에 Windows 11, Python 3.11, numpy 2.4.6, Pillow 13.0.0, scipy 1.17.1, Codex CLI 0.178.0에서 확인했다.

- 걷기 시트는 두 다리가 번갈아 나오지 않는 경우가 흔하다. 수치로 찾을 수 없어 비교 그림을 보고 판단한다.
- 원본의 외곽선이 1픽셀이면 가장자리 투명도에 약 0.2의 오차가 남는다.
- 픽셀 그림에서 부위끼리 칸의 40% 이상 어긋나 있으면 한 열이 빠지거나 겹칠 수 있고, 이때 경고가 나오지 않는다. 한 장에 여러 컷을 그리면 눈이나 작은 무늬가 컷마다 조금씩 달라진다.
- 맵 검사는 데이터만 본다. 그림에는 벽이 있는데 충돌 데이터가 없으면 알아채지 못하므로 `debug.png`와 비교한다.
- Tiled와 게임 엔진에서 파일을 여는 것, Grok·Antigravity에서의 생성, macOS와 Linux는 확인하지 않았다.

## 오류와 대안

`BACKGROUND_NOT_FLAT`은 배경이 단색이 아니라는 뜻이므로 배경색을 `--key`로 지정하거나 다시 그린다. `background_kept`는 이미 투명한 부분이 있는 그림이라 배경을 지우지 않았다는 경고다. 배경이 남아 있으면 그 색을 `--key`로 지정한다. `NO_GRID`는 픽셀 격자가 없다는 뜻이므로 `--height`로 줄이거나 다시 그린다. 이음새가 보이면 `--even-light`를 더하고, 그래도 보이면 빛이 고른 재질로 다시 그린다. 로그인, 한도, 지원하지 않는 Codex 버전 때문에 생성에 실패하면 `handoff`로 바꾼다. 같은 그림이 두 번 같은 이유로 잘못되면 멈추고 사용자와 방법을 정한다.

## 출처

배경 제거, 격자 측정, 기준 그림에서 파생하는 방식은 [agent-sprite-forge](https://github.com/0x0funky/agent-sprite-forge)(MIT, 커밋 `b04eff2`)를 분석해 참고했다. 코드는 새로 작성했고, 기준값은 직접 만든 시험 그림과 실제로 생성한 그림으로 정했다.
