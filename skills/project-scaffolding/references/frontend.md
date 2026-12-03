# 프론트엔드

## React와 Vite

별도 웹 프레임워크나 사내 템플릿이 정해지지 않은 신규 프론트엔드에 사용한다. 예시는 Vite 공식 가이드의 React·TypeScript 템플릿을 사용한다. 가이드는 Node.js 20 계열의 20.19 이상 또는 22 계열의 22.12 이상을 기본 요건으로 안내한다. 선택한 Node.js 릴리스와 템플릿의 추가 요구사항도 확인한다.

이미 설치되어 있는 `create-vite`의 도움말에서 `--template`과 `--no-interactive`를 확인하고 새 폴더에서 실행한다. 자동 설치나 서버 실행을 유발하는 옵션은 생략한다.

```text
create-vite demo-web --template react-ts --no-interactive
```

`npm create vite@버전`은 생성기 자체를 내려받을 수 있다. 로컬 실행 파일이 없으면 승인된 내부 배포본 또는 캐시를 확인하고, 다운로드나 의존성 설치를 별도로 승인받는다. 생성 후 `package.json`의 런타임·스크립트 및 진입점을 확인하고, 의존성이 준비되었을 때 프로젝트의 빌드와 로컬 접속을 검증한다.

[Vite 시작 가이드](https://vite.dev/guide/) · [create-vite 공식 구현](https://github.com/vitejs/vite/tree/main/packages/create-vite)

## Angular CLI

팀 표준이 Angular라면 공식 CLI와 승인된 프리셋을 사용한다. `ng version`과 Angular 버전 호환 표에서 CLI·Node.js·TypeScript 조합을 확인한다. 예를 들어 Angular 21 계열은 Node.js `^20.19.0`, `^22.12.0`, `^24.0.0` 중 하나를 요구한다.

```text
ng new demo-angular --skip-install --skip-git
```

`--skip-install`은 의존성 설치를, `--skip-git`은 Git 초기화를 건너뛴다. CLI 질문에는 사전에 확인한 라우팅과 스타일 옵션을 적용한다. 생성 후 `angular.json`, `package.json`, 앱 진입점과 빌드 대상을 확인한다. 기존 앱에 파일을 추가할 경우 [정형 코드 생성](code-generation.md)을 참고한다.

[Angular 프로젝트 생성](https://angular.dev/cli/new) · [Angular 버전 호환 표](https://angular.dev/reference/versions)

## Vue

Vue 앱에서 라우터, 상태 관리, 테스트 등을 프로젝트 시작 시 선택해야 하면 공식 `create-vue`를 사용한다. 확인한 Vue 빠른 시작 문서의 Node.js 조건은 `^22.18.0 || >=24.12.0`다. 팀이 고정한 이전 생성기를 쓰면 해당 릴리스의 요구사항을 확인한다.

```text
npm create vue@latest demo-vue
```

위 공식 진입점은 생성기를 설치해 실행한다. 이미 준비된 `create-vue`를 우선 사용하고, 다운로드가 필요한 경우 승인받은 버전으로 실행한다. TypeScript·Router·Pinia·테스트는 요청과 프로젝트 표준에 맞게 고르고, 생성 후 `package.json`과 실제로 선택한 기능이 일치하는지 확인한다. 의존성 설치는 별도 단계다.

[Vue 빠른 시작](https://vuejs.org/guide/quick-start.html) · [create-vue 공식 저장소](https://github.com/vuejs/create-vue)

## Next.js

React 기반에서 App Router와 서버 렌더링이 필요한 경우 `create-next-app`을 선택한다. 공식 설치 문서의 최소 Node.js는 20.9이며, 실제 생성기와 템플릿이 요구하는 지원 릴리스는 별도로 확인한다.

```text
npx create-next-app@latest demo-next --ts --app --skip-install --disable-git
```

`npx`는 생성기를 내려받을 수 있으므로 위 진입점에는 별도 승인이 필요하다. 로컬 `create-next-app`이 준비돼 있으면 같은 인자를 직접 전달한다. `--skip-install`은 앱 의존성만 건너뛴다. 선택한 라우터, 린터, 스타일과 생성되는 에이전트 지침 파일을 미리 확인한다. 공식 예제를 가리키는 `--example`은 추가 원격 자원을 가져올 수 있다. 생성 후 앱 경로, 설정, 빌드 스크립트를 확인한다.

[create-next-app CLI](https://nextjs.org/docs/app/api-reference/cli/create-next-app) · [Next.js 런타임 요건](https://nextjs.org/docs/app/getting-started/installation)

## Svelte와 SvelteKit

라우팅을 포함한 SvelteKit 앱은 공식 `sv create`의 최소 템플릿을 검토한다. 클라이언트 중심 Svelte만 필요하면 Vite의 `svelte` 또는 `svelte-ts` 템플릿도 비교한다. 설치된 `sv`의 버전과 생성 템플릿의 Node.js·SvelteKit 버전을 확인한다.

```text
npx sv create demo-svelte --template minimal --no-add-ons --no-install
```

로컬 `sv`가 있다면 `npx` 없이 직접 호출한다. 위 예시의 `--no-install`은 프로젝트 설치만 건너뛰며 `npx`의 CLI 다운로드까지 막지는 않는다. `--no-add-ons`로 부가 기능 선택을 생략하고, 생성 후 라우트와 어댑터 설정을 확인한다.

[Svelte CLI create](https://svelte.dev/docs/cli/sv-create) · [Vite 공식 템플릿](https://vite.dev/guide/)
