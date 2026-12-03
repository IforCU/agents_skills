# AI와 머신러닝

## uv로 Python 실험 프로젝트 구성

일회성 실험이나 자체 라이브러리를 탐색할 때는 머신러닝 프레임워크부터 확정하기보다 승인된 로컬 Python과 환경 관리 기준을 확인한다. 이미 사용 중인 uv가 있고 최소 매니페스트만 필요하면, `uv --version`과 `uv init --help`에서 아래 옵션을 확인한다.

```text
uv init --bare --no-workspace --offline ml-experiment
```

`--bare`는 기본 `pyproject.toml`을 만들고 샘플 코드, Git 초기화와 Python 버전 고정을 기본으로 추가하지 않는다. `--no-workspace`는 상위 uv 워크스페이스에 새 프로젝트를 등록하지 않게 한다. `requires-python`이 조직이 쓰는 Python과 맞는지 확인한다. 이후 환경 동기화, 패키지·모델·데이터 다운로드는 준비된 아티팩트와 승인 범위를 다시 확인한다.

[uv 프로젝트 생성](https://docs.astral.sh/uv/concepts/projects/init/) · [uv CLI와 옵션](https://docs.astral.sh/uv/reference/cli/#uv-init)

## Kedro로 재현 가능한 파이프라인 구성

데이터 준비·학습·평가를 재사용할 파이프라인으로 조직할 때 사용한다. 기존 가상환경의 Kedro와 Git을 확인하고, 설치된 Kedro 릴리스에 맞는 Python 지원 범위 및 `kedro new --help`를 확인한다. 원격 스타터 대신 배포본의 기본 템플릿을 선택한다.

```text
kedro new --name=TrainingPipeline --tools=test --example=n --telemetry=no
```

공식 예제의 `uvx kedro`는 Kedro를 내려받을 수 있으므로 설치된 `kedro`를 직접 사용한다. 생성 결과의 매니페스트와 데이터 카탈로그·파이프라인 위치를 확인한다. 테스트 의존성이 준비되면 작은 로컬 입력으로 파이프라인을 검증한다. 학습 실행과 GPU·모델·데이터 확보는 별도 단계로 기록한다.

[Kedro 프로젝트 생성](https://docs.kedro.org/en/latest/create/new_project/) · [Kedro CLI](https://docs.kedro.org/en/stable/getting-started/commands_reference/) · [Kedro와 Python 호환](https://docs.kedro.org/en/stable/getting-started/install/)
