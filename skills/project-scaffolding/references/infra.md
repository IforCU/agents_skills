# 인프라와 DevOps

## Helm

조직에서 Helm으로 Kubernetes 매니페스트를 관리하고 새 차트 골격이 필요한 경우 선택한다. `helm version`과 `helm create --help`를 통해 프로젝트의 Helm 3 또는 4 환경에서 지원되는 템플릿과 검증 옵션을 확인한다.

```text
helm create demo-chart
helm lint demo-chart
helm template demo demo-chart
```

`helm create`는 동명 파일을 덮어쓸 수 있으므로 존재하지 않는 경로에 생성한다. `helm lint`와 `helm template`은 차트 생성 후 클러스터에 배포하지 않고 결과를 확인하는 예시다. 로컬 차트 의존성이 준비됐는지 확인하고 렌더 결과의 이름·리소스 종류·기본 값이 의도와 맞는지 검토한다. 배포나 원격 의존성 가져오기는 별도 작업이다.

[helm create](https://helm.sh/docs/helm/helm_create/) · [Helm 공식 명령 문서](https://helm.sh/docs/helm/)

## AWS CDK

기존 표준이 AWS CDK이면 v2 Toolkit과 프로젝트가 쓰는 `aws-cdk-lib`, Node.js, 대상 언어 조합을 확인한다. 아래 예시는 TypeScript 앱을 새 빈 폴더에서 생성할 때 사용한다. `cdk --version`과 `cdk init --help`를 먼저 확인한다.

```text
cdk init app --language typescript --generate-only
```

`--generate-only`는 템플릿 생성 후 Git 초기화, 의존성 설치, 컴파일을 생략한다. `cdk.json`, 매니페스트, 스택 진입점과 생성된 기본 의존성 범위를 확인한다. 합성은 이미 승인된 도구와 입력으로 수행하고, 컨텍스트 조회가 AWS에 접속하는지 먼저 확인한다. 템플릿 생성 승인에 AWS 부트스트랩이나 배포 승인이 포함되지는 않는다.

[AWS CDK v2 init](https://docs.aws.amazon.com/cdk/v2/guide/ref-cli-cmd-init.html) · [CDK 런타임 요건](https://docs.aws.amazon.com/cdk/v2/guide/prerequisites.html)

## Terraform

Terraform이 기존 인프라 표준이거나 HCL 모듈로 인프라 구성을 관리할 때 선택한다. `terraform version`, `required_version`, `required_providers`, `.terraform.lock.hcl`, 모듈 소스와 백엔드 설정을 확인한다. 신규 구성은 승인된 로컬 모듈 템플릿을 빈 경로에 준비하고 필요한 값만 바꾼다. `terraform init`은 기본적으로 기존 구성의 작업 디렉터리를 준비한다. `-from-module`을 사용하면 빈 디렉터리에 원본 모듈을 복사한 뒤 초기화까지 진행하므로, 원본이 원격이라면 내려받기 범위도 확인한다.

형식만 확인하려면 `terraform fmt -check`를 사용한다. 백엔드 연결이 필요 없는 로컬 구성 검증은, 사용 가능한 모듈·프로바이더와 네트워크 범위를 확인한 뒤 아래처럼 실행한다. 이미 검증용으로 초기화되어 있다면 `terraform validate`부터 실행한다.

```text
terraform init -backend=false -input=false
terraform validate
```

`-backend=false`는 백엔드 초기화만 건너뛴다. 초기화는 모듈과 프로바이더를 내려받고 잠금 파일을 갱신할 수 있다. 폐쇄망에서는 모듈의 로컬 경로와 조직이 승인한 프로바이더 미러를 확인하고, 원본 레지스트리로 직접 연결하는 설정이 적용되지 않는지 확인한다. 기존 잠금 파일을 보존해야 할 때는 `-lockfile=readonly`를 검토한다. `validate` 결과는 구성 검증으로 보고하며, 원격 상태 이전과 리소스 변경은 별도 작업이다.

사용할 Terraform 배포판의 라이선스를 확인한다. 오픈소스 도구가 필요한 신규 프로젝트라면 OpenTofu도 후보로 검토하되, 기존 Terraform 작업 공간은 호환성 확인과 사용자 요청에 따라 전환한다.

[Terraform init](https://developer.hashicorp.com/terraform/cli/commands/init) · [구성 검증](https://developer.hashicorp.com/terraform/cli/commands/validate) · [형식 검사](https://developer.hashicorp.com/terraform/cli/commands/fmt) · [프로바이더 미러](https://developer.hashicorp.com/terraform/cli/config/config-file#provider-installation) · [Terraform 라이선스](https://github.com/hashicorp/terraform/blob/main/LICENSE) · [OpenTofu](https://opentofu.org/docs/intro/)

## Docker Desktop

기존 앱을 컨테이너로 패키징할 기본 설정이 필요하면 승인된 Docker Desktop에서 `docker init --help`로 명령의 제공 여부를 확인한다. Docker Desktop은 배포판의 이용 조건을 별도로 확인하며, Docker Engine이나 CLI가 설치됐다는 사실만으로 `docker init`을 사용할 수 있다고 가정하지 않는다.

```text
docker init
```

프로젝트 디렉터리에서 앱의 기존 런타임, 빌드 경로, 포트를 기준으로 답한다. 생성 대상인 `Dockerfile`, `.dockerignore`, `compose.yaml`, `README.Docker.md`와 기존 Compose 파일이 충돌하면 덮어쓰기를 선택하지 않고 격리된 사본에서 diff를 확인한다. 기본 이미지, 런타임 사용자, 노출 포트·볼륨·비밀값을 검토한다. 이미지 pull·빌드·컨테이너 실행은 템플릿 생성과 별도 단계다.

[docker init 명령](https://docs.docker.com/reference/cli/docker/init/) · [Docker Desktop 이용 조건](https://docs.docker.com/subscription-billing/desktop-license/)
