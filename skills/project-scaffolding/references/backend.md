# 백엔드

## ASP.NET Core

기존 .NET 조직 표준이나 API 프로젝트에는 SDK의 기본 `webapi` 템플릿을 우선 확인한다. 예시는 .NET 8 이상 SDK의 템플릿과 옵션을 기준으로 한다. `global.json`이 지정한 SDK와 목표 프레임워크, `dotnet new webapi --help`를 확인한다. SDK와 런타임을 구분한다.

```text
dotnet new webapi -o DemoApi --no-restore
```

템플릿 생성과 NuGet 복원을 분리한다. 출력의 프로젝트 파일과 API 진입점, 목표 프레임워크를 확인한다. 로컬에 복원이 완료된 아티팩트가 있을 때는 출력 디렉터리에서 `dotnet build --no-restore`로 빌드를 검증할 수 있다. 최초 복원은 승인된 소스와 권한을 별도로 확인하고, 통과 후 로컬 엔드포인트를 테스트한다.

[dotnet new](https://learn.microsoft.com/en-us/dotnet/core/tools/dotnet-new) · [.NET SDK 기본 템플릿](https://learn.microsoft.com/en-us/dotnet/core/tools/dotnet-new-sdk-templates)

## Django

기존 Python 백엔드 표준이 Django라면 프로젝트 가상환경의 설치본을 사용한다. 예시의 명령은 Django 5.2 문서 기준이며 Python 3.10 이상이 필요하다. `python -m django --version`과 지정한 Python 마이너 버전의 지원 여부를 확인한다.

```text
django-admin startproject demo_api
```

기존 Django 저장소에 앱만 추가하는 경우 해당 환경의 `manage.py startapp`을 검토한다. 생성한 프로젝트의 `manage.py`, 설정, URL 구성만 우선 확인한다. 기존 가상환경에서 `python manage.py check`를 실행해 설정과 등록한 앱을 검증한다. 마이그레이션과 데이터베이스 변경은 해당 작업 범위를 별도로 확인한다.

[Django 프로젝트 생성](https://docs.djangoproject.com/en/5.2/intro/tutorial01/)

## Spring Boot

신규 JVM 웹 서비스의 프로젝트 메타데이터와 Maven·Gradle 구조를 만들 때 Spring Initializr를 검토한다. 승인된 사내 Initializr가 있으면 먼저 사용한다. Initializr UI나 서비스 메타데이터에서 Spring Boot 버전, Java, 빌드 도구, 의존성 식별자를 확인한다. 예를 들어 Spring Boot 4.0 계열은 Java 17 이상을 요구한다.

```text
curl -G http://localhost:8080/starter.zip -d type=maven-project -d dependencies=web -d baseDir=demo-api -o demo-api.zip
```

위 예시는 승인된 로컬 Initializr가 해당 주소에서 실행되고 서비스를 통해 기본 버전과 옵션을 확인한 경우다. 실제 팀 고정 버전이 있으면 요청 인자에 명시한다. Windows PowerShell에서 별칭이 있으면 `curl.exe`를 사용한다. 공개 Initializr를 쓰려면 프로젝트 메타데이터의 외부 전송과 ZIP 다운로드를 먼저 승인받는다. ZIP의 경로와 구성을 확인한 뒤 비어 있는 경로에 푼다. Maven·Gradle 래퍼가 배포본이나 의존성을 내려받을 수 있으므로 빌드 전 캐시·저장소를 확인한다.

[Spring Initializr HTTP API](https://docs.spring.io/initializr/docs/current/reference/html/) · [Spring Boot 4.0 시스템 요구사항](https://docs.spring.io/spring-boot/4.0/system-requirements.html)

## FastAPI

새 Python API 프로젝트의 기본 앱과 uv 설정이 필요하면 FastAPI 프로젝트에서 제공하는 `fastapi-new`를 선택한다. 확인한 생성기 매니페스트는 Python 3.10 이상을 요구한다. 생성기와 생성 결과에 적용되는 Python 제약은 각각 확인한다.

```text
uvx fastapi-new demo-api
```

`uvx`는 생성기와 그 의존성을 내려받을 수 있다. 준비된 `fastapi-new` 실행 파일이 있으면 `fastapi-new demo-api`를 사용한다. 이름을 생략하면 현재 폴더를 대상으로 하므로 새 폴더를 명시한다. 생성한 `pyproject.toml`과 앱 진입점을 확인하고, 공식 후속 명령인 `uv run fastapi dev`는 환경을 동기화할 수 있다는 점을 고려해 의존성이 준비된 환경에서만 실행한다.

[fastapi-new 공식 저장소](https://github.com/fastapi/fastapi-new) · [생성기 Python 조건과 진입점](https://github.com/fastapi/fastapi-new/blob/main/pyproject.toml) · [FastAPI CLI](https://fastapi.tiangolo.com/fastapi-cli/)

## NestJS

모듈·컨트롤러·서비스 구조가 필요한 새 TypeScript 백엔드에 프로젝트 표준이 정한 Nest CLI를 사용한다. 공식 문서의 최근 버전은 앱 런타임과 생성기 실행의 Node.js 요구사항이 다르므로 `nest --version`과 프로젝트 호환 버전을 함께 확인한다.

```text
nest new demo-nest --skip-install --skip-git --no-observe --skills none
```

위 예시는 설치된 CLI의 도움말이 모든 옵션을 지원하는 경우다. 앱 의존성 및 Git 초기화를 분리하고, 요청하지 않은 Observe 연동 및 에이전트 스킬 추가를 제외한다. 기존 버전에서는 지원 옵션과 기본 동작을 확인한 뒤 필요한 것만 사용한다. 생성 후 모듈·컨트롤러·서비스와 패키지 목록을 검토한다.

[Nest CLI 옵션](https://docs.nestjs.com/cli/usages) · [NestJS와 Node.js 지원 조건](https://docs.nestjs.com/first-steps)
