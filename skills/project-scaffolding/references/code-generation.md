# 정형 코드 생성

이미 쓰는 언어·프레임워크와 생성 스크립트를 유지하고, 생성 입력을 버전 관리한다. 아래 예시는 현재 프로젝트와 호환되는 설치본에 한해 사용한다.

## Angular 컴포넌트

기존 Angular 워크스페이스의 프로젝트 로컬 CLI를 사용한다. `angular.json`의 프로젝트·schematics 기본값과 [런타임 호환 표](https://angular.dev/reference/versions)를 비교한다. 여러 앱이 있으면 실제 프로젝트를 `--project`로 지정한다.

```text
ng generate component widgets/status-badge --project dashboard --dry-run
```

대상과 미리보기에서 기존 파일 충돌을 확인한 뒤 생성 요청 범위 안에서 `--dry-run`을 제거한다. 확인된 컴포넌트 파일과 필요한 테스트만 검토하고 프로젝트의 기존 검증 명령을 사용한다.

[Angular generate와 dry-run](https://angular.dev/cli/generate) · [컴포넌트 옵션](https://angular.dev/cli/generate/component)

## OpenAPI Generator

OpenAPI 명세에서 TypeScript SDK를 만들거나 Spring 서버의 인터페이스를 만들 때 사용한다. 아래 예시는 공식 7.x CLI를 기준으로 한다. JAR 방식은 설치 문서 기준 Java 11 이상이 필요하며, 산출물을 빌드하는 Node.js·JDK 요구사항은 생성 타깃에 맞춰 별도로 확인한다. 설치된 CLI 버전과 `config-help -g`로 생성기 옵션을 확인한다. 패키지 래퍼가 JAR를 내려받는다면 로컬에 준비된 JAR 또는 승인된 배포본을 재사용한다.

```text
openapi-generator-cli validate -i api/openapi.yaml
openapi-generator-cli generate -i api/openapi.yaml -g typescript-fetch -o out/client
openapi-generator-cli generate -i api/openapi.yaml -g spring --additional-properties=interfaceOnly=true -o out/server-interfaces
```

입력에 원격 `$ref`나 외부 템플릿이 없는지 먼저 확인한다. 필요한 출력 형식 하나를 고르고 비어 있는 경로에 생성한다. 선언만 필요하면 해당 생성기가 쓰는 지원 파일과 매니페스트도 diff에서 확인한다. 요청·응답 타입, 대표 API의 서명, 생성 파일의 라이선스 및 컴파일 결과를 검증한다.

[CLI 사용법](https://openapi-generator.tech/docs/usage/) · [CLI 런타임](https://openapi-generator.tech/docs/installation/) · [TypeScript Fetch](https://openapi-generator.tech/docs/generators/typescript-fetch/) · [Spring 생성기](https://openapi-generator.tech/docs/generators/spring/)

## Prisma ORM

이미 Prisma를 쓰는 프로젝트에서 승인된 `schema.prisma`의 모델을 코드에서 사용할 클라이언트로 생성한다. v7의 Node.js 요구사항은 `^20.19.0`, `^22.12.0`, `^24.0.0` 중 하나이고, TypeScript를 사용하면 5.4 이상이다. 설치된 Prisma의 메이저 버전과 호환 표를 확인한다. 스키마 변경이 필요한 경우 모델 정의부터 검토한 뒤 클라이언트를 다시 생성한다.

```text
prisma generate --schema=prisma/schema.prisma
```

프로젝트 로컬 실행 파일을 사용한다. 스키마의 generator/provider, 설정 파일, 클라이언트 출력 경로와 필요한 로컬 엔진·어댑터를 먼저 확인한다. 외부 생성기나 바이너리를 내려받는 경우 승인을 받는다. 생성된 모델 타입과 import, 타입 검사 결과를 확인한다. 클라이언트 생성과 DB 마이그레이션·스키마 적용은 별도 작업이다.

[Prisma CLI](https://www.prisma.io/docs/orm/v7/reference/prisma-cli-reference) · [시스템 요구사항](https://www.prisma.io/docs/orm/v7/reference/system-requirements)

## .NET 테스트 프로젝트

기존 .NET 프로젝트가 xUnit을 쓰는 경우 `global.json`의 SDK와 SDK의 `xunit` 템플릿을 확인한다. 예시는 .NET 8 이상 SDK의 `dotnet new xunit --help`에서 `--no-restore`를 지원하는 경우에 적용한다.

```text
dotnet new xunit -o tests/Demo.Tests --no-restore
```

생성 전 실제 테스트 폴더와 솔루션을 확인한다. 필요한 프로젝트 참조와 사용자 요구에 맞는 테스트만 추가하고, 기존에 복원된 의존성으로 `dotnet test --no-restore`를 실행할 수 있는지 확인한다. 템플릿의 샘플 테스트 통과와 사용자 요구의 검증은 구분한다.

[.NET 기본 테스트 템플릿](https://learn.microsoft.com/en-us/dotnet/core/tools/dotnet-new-sdk-templates) · [dotnet new와 복원](https://learn.microsoft.com/en-us/dotnet/core/tools/dotnet-new)
