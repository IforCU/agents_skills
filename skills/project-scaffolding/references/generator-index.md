# 프로젝트 생성기 찾아보기

확인일은 2026-12-03입니다. 기술 스택이 정해졌거나 여러 후보를 비교할 때 이 표에서 필요한 분야의 참조 문서로 이동합니다. 표에는 공식 문서에서 확인한 진입점을 적었습니다. 실제 실행에서는 대상 프로젝트의 기존 도구와 호환 버전을 먼저 확인하고, 다운로드나 설치가 필요한 경우 [공통 승인 절차](../SKILL.md#2-도구-선택과-승인)를 따릅니다.

| 분야 | 프레임워크·기술 | 생성 도구 | 선택 및 실행 조건 |
| --- | --- | --- | --- |
| 프론트엔드 | [React](frontend.md#react와-vite) | `npm create vite` | 클라이언트 중심 React 앱에 Vite 템플릿 사용 |
| 프론트엔드 | [Vue](frontend.md#vue) | `npm create vue` | Vue 공식 생성기의 라우터·상태 관리·테스트 선택 |
| 프론트엔드 | [Next.js](frontend.md#nextjs) | `npx create-next-app` | App Router 등 서버를 포함한 React 구조 |
| 프론트엔드 | [Angular](frontend.md#angular-cli) | `ng new` | 프레임워크 CLI에서 프로젝트 표준 선택 |
| 프론트엔드 | [Svelte](frontend.md#svelte와-sveltekit) | `npx sv create` | SvelteKit 프로젝트. 클라이언트 전용 앱은 Vite와 비교 |
| 백엔드 | [Spring Boot](backend.md#spring-boot) | `Spring Initializr` | 사내 또는 승인된 Initializr에서 메타데이터를 정해 ZIP 생성 |
| 백엔드 | [FastAPI](backend.md#fastapi) | `uvx fastapi-new app` | FastAPI 공식 생성기. 기존 실행 파일 우선 |
| 백엔드 | [Django](backend.md#django) | `django-admin startproject` | 기존 가상환경에서 프로젝트 생성 |
| 백엔드 | [NestJS](backend.md#nestjs) | `nest new` | 의존성·Git·Observe·스킬 부가 설정 확인 |
| 백엔드 | [.NET](backend.md#aspnet-core) | `dotnet new webapi` | SDK 템플릿을 쓰고 복원과 생성 분리 |
| AI·ML | [Python](ai-ml.md#uv로-python-실험-프로젝트-구성) | `uv init` | Python 실험 프로젝트의 매니페스트 |
| AI·ML | [Kedro](ai-ml.md#kedro로-재현-가능한-파이프라인-구성) | `kedro new` | 학습·평가를 재현할 파이프라인 |
| 데이터 분석 | [Cookiecutter Data Science](data.md#cookiecutter-data-science) | `ccds` | v2의 분석·노트북·보고서 폴더 구조 |
| 데이터 엔지니어링 | [dbt](data.md#dbt-core) | `dbt init` | SQL 모델 구조와 대상 데이터 환경 분리 |
| 게임 | [Phaser](game.md#phaser) | `npm create @phaserjs/game` | 브라우저 게임의 공식 템플릿 선택. 템플릿 다운로드 확인 |
| 게임 | [Godot](game.md#godot) | `Project Manager` | 로컬 에디터에서 엔진 버전·렌더러 선택 |
| 게임 | [Unity](game.md#unity) | `Unity Hub 또는 Editor -createProject` | 승인된 에디터·라이선스·로컬 템플릿 확인 |
| 게임 | [Bevy](game.md#bevy) | `cargo new` | Rust 패키지를 만들고 승인된 Bevy 의존성 추가 |
| 모바일 | [Flutter](mobile.md#flutter) | `flutter create` | 대상 플랫폼과 기기 빌드 환경 확인 |
| 모바일 | [React Native와 Expo](mobile.md#react-native와-expo) | `npx create-expo-app` | Expo를 선택한 신규 React Native 앱 |
| 데스크톱 | [Tauri](desktop.md#tauri) | `npm create tauri-app` | 웹 UI와 Rust. OS별 WebView·빌드 환경 확인 |
| 데스크톱 | [Electron](desktop.md#electron-forge) | `npx create-electron-app` | Electron Forge. 의존성 및 바이너리 설치 확인 |
| 인프라 | [AWS CDK](infra.md#aws-cdk) | `cdk init` | 인프라 코드 생성과 클라우드 배포 분리 |
| 인프라 | [Terraform](infra.md#terraform) | 모듈 템플릿 준비 후 `terraform init` | 작업 디렉터리 초기화. 모듈·프로바이더 다운로드와 백엔드 연결 확인 |
| 인프라 | [Helm](infra.md#helm) | `helm create` | Kubernetes 차트 생성과 로컬 렌더링 |
| 인프라 | [Docker](infra.md#docker-desktop) | `docker init` | Docker Desktop 제공. 기존 컨테이너 설정과 이용 조건 확인 |
| 라이브러리 | [Rust](libraries.md#cargo) | `cargo new --lib` | 기존 워크스페이스, edition, MSRV 확인 |
| 라이브러리 | [Python](libraries.md#python-라이브러리와-uv) | `uv init --lib` | 패키징용 소스 구조와 빌드 백엔드 확인 |

.NET WPF는 [데스크톱 참조](desktop.md#net-wpf), 컴포넌트·OpenAPI·ORM·테스트 출력은 [정형 코드 생성 참조](code-generation.md)에서 확인합니다.
