# 게임

## Godot

Godot 4 계열의 로컬 설치본을 기반으로 신규 게임의 프로젝트 파일을 만들 때 공식 Project Manager를 사용한다. 엔진 버전과 프로젝트의 렌더러·그래픽 환경이 호환되는지 확인한다. C# 프로젝트라면 .NET을 지원하는 Godot 에디터와 해당 엔진 버전이 요구하는 .NET SDK를 추가 확인한다.

1. Project Manager에서 **New**를 선택하고 새 프로젝트 이름과 비어 있는 디렉터리를 지정한다.
2. 배포 대상과 그래픽 환경에 맞는 렌더러를 선택한다. 새 버전 관리 설정이나 Asset Library 리소스는 승인된 경우에만 추가한다.
3. 생성된 `project.godot`과 렌더러 설정을 확인한다. 기존 에디터 설치본이 제공하는 CLI에서 아래 명령을 쓰면 로컬 리소스 임포트 단계와 로그를 점검할 수 있다.

```text
godot --headless --path demo-game --import
```

입력 경로와 실제 실행 파일명은 OS와 설치본에 맞춘다. `--import`는 프로젝트 메타데이터와 캐시를 쓸 수 있으므로 생성 또는 검증이 허용된 경로에서만 사용한다. 기존 프로젝트는 `project.godot`과 엔진 버전에 맞춰 열고, 기본 장면이 필요하면 기존 프로젝트 구조에 맞춰 추가한다. 파일 임포트와 장면 실행의 성공은 따로 확인한다.

[Godot Project Manager](https://docs.godotengine.org/en/stable/tutorials/editor/project_manager.html) · [명령줄 옵션](https://docs.godotengine.org/en/stable/tutorials/editor/command_line_tutorial.html) · [시스템 요구사항](https://docs.godotengine.org/en/stable/about/system_requirements.html)

## Phaser

브라우저 게임은 Phaser의 공식 프로젝트 생성기로 시작할 수 있다. 사용 중인 생성기와 선택한 템플릿의 Phaser·Node.js·번들러 버전을 확인한다. 웹 번들러와 Vite를 쓰는 기본 게임 설정은 공식 생성기에서 선택할 수 있다.

```text
npm create @phaserjs/game@latest demo-phaser
```

CLI가 템플릿을 내려받아 구성할 수 있고 패키지 실행기도 생성기를 설치할 수 있다. 먼저 로컬에 준비된 템플릿과 설치본을 찾고, 필요한 다운로드 항목과 버전을 승인받는다. 데모 게임과 빈 프로젝트 템플릿을 구분한다. 생성 후 진입 장면, 자산 경로와 실행 스크립트를 확인하고 브라우저에서 첫 장면을 검증한다.

[Phaser 설치와 공식 생성기](https://docs.phaser.io/phaser/getting-started/installation) · [Phaser 프로젝트 생성 CLI](https://github.com/phaserjs/create-game)

## Unity

팀 표준이 Unity일 때는 조직이 승인한 Unity Hub·Editor와 템플릿을 사용한다. Unity Editor의 이용 약관과 라이선스 상태, `ProjectSettings/ProjectVersion.txt`의 에디터 버전, 대상 플랫폼 모듈, 로컬 패키지 캐시를 확인한다.

Hub에서 **New project**와 템플릿을 선택하거나, 이미 설치된 Editor의 공식 인자를 사용한다. 예시는 Unity 6.0 문서 기준이며 경로는 실제 새 프로젝트와 로컬 템플릿으로 바꾼다.

```text
Unity -createProject "/path/to/DemoGame" -cloneFromTemplate "/path/to/template.tgz"
```

에디터 실행 파일과 템플릿 경로의 표기는 OS별로 확인한다. 패키지·플랫폼 모듈 다운로드, 라이선스 활성화나 외부 접속은 별도 승인 대상으로 본다. 생성 후 `ProjectVersion.txt`, `Packages/manifest.json`, 첫 씬과 Editor 로그를 점검한다.

[Unity Editor 명령줄 인자](https://docs.unity.com/en-us/engine/6000.0/manual/unity-editor/command-line-arguments/editor) · [Unity Editor 이용 약관](https://unity.com/legal/editor-terms-of-service/software)

## Bevy

Rust 기반 게임은 공식 Bevy 시작 가이드에 따라 Cargo 바이너리 프로젝트를 만들고 Bevy를 의존성으로 추가한다. 이미 설치된 Rust·Cargo와 선택한 Bevy 릴리스의 최소 Rust 버전, OS별 그래픽·링커 요구사항을 확인한다. 팀에 고정된 Bevy 템플릿이 있다면 먼저 사용한다.

```text
cargo new demo_bevy --vcs none
```

생성 후 대상 폴더에서 승인된 Bevy 버전을 매니페스트에 추가한다. `cargo add bevy`는 레지스트리를 조회할 수 있다. 오프라인에서는 승인된 버전과 의존성 메타데이터가 캐시에 있는 경우에만 `cargo add bevy --offline`을 검토하고, 실제 해석 버전을 확인한다. Cargo가 만든 기본 코드는 Bevy 앱 구동과 별개다. 공식 최소 예제 수준의 Bevy 앱이 컴파일되고 첫 창이 열리는지 확인한다.

[Bevy 공식 시작 가이드](https://bevy.org/learn/quick-start/getting-started/setup/) · [Cargo add와 오프라인 옵션](https://doc.rust-lang.org/cargo/commands/cargo-add.html)
