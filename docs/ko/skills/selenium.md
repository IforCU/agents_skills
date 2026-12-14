# Selenium

기존 Selenium·WebDriver 테스트를 사용하거나 명시된 여러 브라우저에서 같은 UI 동작을 검증할 때 사용한다.

[에이전트용 지침](../../../skills/selenium/SKILL.md)

## 선택 기준

기존 WebDriver 테스트, 명시된 브라우저 매트릭스, 프로젝트가 쓰는 언어에서 UI를 검증할 때 사용한다. HTML 추출이나 API 응답 확인만 필요한 작업에는 적합하지 않다.
 WebDriver 테스트 묶음이 없는 새 브라우저 테스트에는 playwright를 사용한다.
## 환경과 설치 승인

호환되는 프로젝트 로컬·가상환경·전역 설치를 재사용하고 무관한 버전과 설정은 바꾸지 않는다. 빠진 것이 있으면 필요한 대상과 이유, 버전, 공식 배포처, 설치 범위와 관리자 권한 필요 여부를 보고하고 명시적 승인을 기다린다. 작업이나 스킬 요청은 승인이 아니다. 승인 전에는 설치·다운로드·업데이트·제거, 권한 상승, 시스템·전역 설정 변경을 하지 않는다. 통신 실패만으로 폐쇄망을 단정하지 않는다. 프록시·방화벽·인증서 검증을 우회하지 않고, 승인된 대안이 없으면 실행 불가 사유를 보고한다.

런타임의 바인딩 버전과 프로젝트의 driver 설정을 확인한다. Selenium Manager의 자동 다운로드를 피하려면 승인된 로컬 driver를 명시하고 브라우저도 로컬에서 찾는지 확인한다.

## 실행과 검증

설치된 버전과 도움말을 먼저 확인하고 예시를 맞춘다. 실제 입력, 사용하지 않는 출력 경로, 최소 범위로 실행하고 내부 데이터를 외부로 보내지 않는다.

```python
from selenium.webdriver import Chrome
from selenium.webdriver.chrome.service import Service

with Chrome(service=Service(executable_path=driver_path)) as browser:
    browser.get(local_fixture_url)
    assert browser.title == expected_title
```

종료 코드, 표준 오류, 산출물을 확인한다. 설치된 driver의 경로와 로컬 테스트 페이지 주소를 넘긴다. 실제 사용자 동작마다 표시 상태를 검증하고, 대상 브라우저별 결과와 종료 여부를 확인한다.

## 오류와 대안

세션 생성 실패는 driver와 브라우저 호환성을 확인한다. 타이밍 문제는 테스트가 기다려야 할 상태를 명시한다. 새 브라우저 UI 회귀에서 trace가 필요하면 Playwright, DOM 렌더링이 불필요하면 Scrapy를 검토한다.

## 결과 보고

결과를 성공, 부분 성공, 실패, 실행 불가, 승인 대기 중 하나로 분류하고 도구 버전, 설치·환경 변경, 산출물, 검증 근거, 한계를 보고한다. 실행하지 않은 작업은 미검증으로 표시한다.

사용법과 설치 배포처는 [공식 문서](https://www.selenium.dev/documentation/webdriver/getting_started/first_script/)와 [공식 저장소](https://github.com/SeleniumHQ/selenium)를 확인한다.
