# 데스크톱

## .NET WPF

Windows 전용 데스크톱 앱이 목적이고 기존 표준이 C#·.NET인 경우 SDK의 WPF 템플릿을 사용한다. 예시는 Windows의 .NET 8 이상 SDK 기준이다. 실제 SDK, 대상 프레임워크 및 Windows Desktop 지원은 `dotnet --info`, `dotnet new wpf --help`, Microsoft 지원 문서에서 확인한다.

```text
dotnet new wpf -o DemoDesktop --no-restore
```

`App.xaml`, 기본 창, 프로젝트 파일의 Windows 대상 설정을 확인한다. 필요한 로컬 아티팩트가 있을 때만 `dotnet build --no-restore`로 빌드하고 Windows에서 창이 실제로 열리는지 확인한다. 다중 OS 지원이 요구되면 기존 팀의 크로스 플랫폼 템플릿을 먼저 검토한다. Flutter가 표준이면 [모바일 참조](mobile.md)의 사전 점검과 [Flutter 데스크톱 플랫폼 문서](https://docs.flutter.dev/platform-integration/desktop)를 함께 확인한다.

[WPF 개요](https://learn.microsoft.com/en-us/dotnet/desktop/wpf/overview/) · [WPF SDK 템플릿](https://learn.microsoft.com/en-us/dotnet/core/tools/dotnet-new-sdk-templates)

## Tauri

웹 UI와 Rust 백엔드를 결합한 데스크톱 앱이 필요하면 Tauri v2 템플릿을 검토한다. Rust·Cargo와 선택한 프런트엔드의 Node.js 요구사항을 확인한다. Windows는 C++ Build Tools와 WebView2, macOS·Linux는 공식 문서의 플랫폼별 빌드 요건을 확인한다.

```text
npm create tauri-app@latest
```

준비된 `create-tauri-app` 실행 파일이 있으면 먼저 사용한다. 명령형 패키지 실행기로 생성기를 내려받을 때는 버전과 설치 범위를 승인받고, 생성기가 표시하는 누락 도구 설치 안내는 별도로 검토한다. 기존 웹 프로젝트에는 Tauri 추가 방식도 비교한다. 생성 후 `src-tauri/Cargo.toml`, 앱 설정, 권한과 웹 진입점을 확인한다.

[Tauri 프로젝트 생성](https://v2.tauri.app/start/create-project/) · [Tauri 플랫폼별 요건](https://v2.tauri.app/start/prerequisites/)

## Electron Forge

Electron의 공식 패키징 흐름과 팀 표준에 맞는 데스크톱 앱을 만들 때 사용한다. Forge·Electron·번들러 버전, Node.js 지원 범위와 Git·패키지 관리자를 확인한다. 아래 예시는 공식 Vite·TypeScript 템플릿이다.

```text
npx create-electron-app@latest demo-electron --template=vite-typescript
```

생성기는 패키지 실행기 설치 외에도 프로젝트 의존성을 설치할 수 있으며, Electron 바이너리와 패키지가 필요할 수 있다. 로컬에 준비된 도구와 캐시가 있으면 활용하고, 최초 초기화의 다운로드·설치·Git 변경 범위를 먼저 확인한다. 생성 후 메인·프리로드·렌더러 진입점과 권한 설정을 확인한다. 기존 앱에 Forge를 추가하는 `import`는 설정과 의존성을 변경하므로 diff를 먼저 검토한다.

[Electron Forge 시작 가이드](https://www.electronforge.io/) · [Vite TypeScript 템플릿](https://www.electronforge.io/templates/vite-%2B-typescript) · [Forge CLI](https://www.electronforge.io/cli)
