# 라이브러리와 SDK

## Cargo

Rust 라이브러리 크레이트를 생성할 때 저장소의 Cargo 워크스페이스, MSRV(최소 지원 Rust 버전), edition, 기존 이름 규칙을 확인한다. 아래 예시의 Rust 2024 edition은 Rust 1.85 이상을 요구한다. 기존 프로젝트가 이전 edition을 고정하고 있으면 그 설정을 사용한다.

```text
cargo new --lib --vcs none --edition 2024 report_core
```

Rustup 프록시를 통해 호출하는 경우 디렉터리의 `rust-toolchain.toml`이 기존에 설치된 툴체인을 지정하는지 확인한다. `--vcs none`은 새 Git 저장소를 만들지 않도록 한다. 생성 범위에 상위 워크스페이스의 `Cargo.toml`이 포함될 수 있으므로, 변경하지 말아야 하는 워크스페이스에서는 그 밖의 격리된 경로에 먼저 생성한다. 결과의 `[package]`, edition, `src/lib.rs`를 확인하고 의존성이 준비된 상태에서 `cargo test --offline`으로 검증한다.

[Cargo new](https://doc.rust-lang.org/cargo/commands/cargo-new.html) · [Rust 1.85와 2024 edition](https://blog.rust-lang.org/2025/02/20/Rust-1.85.0.html)

API 계약으로 SDK를 만들 때는 명세를 원본으로 두고 [OpenAPI Generator](code-generation.md#openapi-generator)의 검증·클라이언트 생성을 사용한다. 직접 작성하는 공개 API는 생성된 SDK와 별도 모듈로 유지하고 배포·게시 동작은 요청된 경우에만 수행한다.

## Python 라이브러리와 uv

다른 Python 프로젝트에서도 import할 패키지를 구성할 때 사용한다. 팀의 Python 버전, 빌드 백엔드와 패키지 레이아웃을 먼저 확인한다. `uv init --help`에서 설치된 버전이 아래 옵션을 지원하는지 확인한다.

```text
uv init --lib --vcs none --no-pin-python --no-workspace --offline report-utils
```

라이브러리 템플릿은 앱 초기화와 달리 패키징을 위한 소스 구조와 빌드 설정을 만든다. 생성 후 `requires-python`, `[build-system]`, 패키지·import 이름을 확인한다. 지원 Python 버전과 빌드 백엔드 버전은 실제 코드를 작성할 환경에 맞추고, 로컬 의존성이 준비된 환경에서 패키지 빌드와 import를 검증한다. 패키지 저장소 게시와 원격 빌드 자원 확보는 별도 범위다.

[uv 라이브러리 템플릿](https://docs.astral.sh/uv/concepts/projects/init/#libraries) · [uv init 옵션](https://docs.astral.sh/uv/reference/cli/#uv-init)
