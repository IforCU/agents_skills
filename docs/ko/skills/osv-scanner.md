# OSV-Scanner

자체 프로젝트의 잠금 파일, SBOM, 디렉터리에서 알려진 의존성 취약점 후보를 OSV 데이터와 대조해 찾고 설치 버전과 수정 버전을 확인할 때 사용한다.

[에이전트용 지침](../../../skills/osv-scanner/SKILL.md)

## 선택 기준

로컬 프로젝트의 의존성에서 알려진 취약점 후보를 OSV-Scanner로 찾을 때 사용한다. 외부 대상 탐색, 공격 재현, DB 근거 없는 무결함 보장에는 사용하지 않는다. 종료 코드 0만으로 문제 없음을 판단하지 않는다.

[Trivy](trivy.md)와 같은 의존성 점검이므로 상황으로 고른다.

- OSV-Scanner: 사용자가 OSV나 OSV-Scanner를 지정했거나, 잠금 파일 또는 SBOM(SPDX, CycloneDX)을 OSV 데이터와 대조하고 OSV 권고 ID로 보고받으려는 경우.
- Trivy: 사용자가 Trivy를 지정했거나 승인된 Trivy DB 캐시가 이미 준비된 경우. 선호가 없으면 이미 설치돼 있고 승인된 DB가 준비된 도구를 쓴다. 교차 확인을 요청받았을 때만 둘 다 실행한다.
- 소스 코드 패턴은 [Semgrep](semgrep.md), 저장소 내 비밀 노출은 [Gitleaks](gitleaks.md)를 사용한다.

사용자가 요청하고 승인하지 않으면 컨테이너 이미지 검사(`scan image`), 안내형 수정(`fix`, 실험 기능이며 패키지 관리자 스크립트를 실행하고 매니페스트를 바꿀 수 있음), 호출 분석(Go는 Go 도구 체인 필요, Rust는 실험 기능이며 빌드 스크립트를 실행), 라이선스 검사(`--licenses`는 deps.dev를 쓰며 `--offline`과 함께 쓸 수 없음), 그 밖의 하위 명령은 사용하지 않는다.

## 환경과 설치 승인

호환되는 프로젝트 로컬·가상환경·전역 설치를 재사용하고 무관한 버전과 설정은 바꾸지 않는다. 빠진 것이 있으면 필요한 대상과 이유, 버전, 공식 배포처, 설치 범위와 관리자 권한 필요 여부를 보고하고 명시적 승인을 기다린다. 작업이나 스킬 요청은 승인이 아니다. 승인 전에는 설치·다운로드·업데이트·제거, 권한 상승, 시스템·전역 설정 변경을 하지 않는다. 통신 실패만으로 폐쇄망을 단정하지 않는다. 프록시·방화벽·인증서 검증을 우회하지 않고, 승인된 대안이 없으면 실행 불가 사유를 보고한다.

`osv-scanner --version`과 `osv-scanner scan source --help`를 확인한다.

버전을 고정한다. 사용자나 프로젝트가 버전을 정하지 않았으면 이 스킬을 작성할 때 최신 안정 릴리스였던 v2.7.1(2026-11-09 게시)을 제안하되, 더 새 버전을 제안하기 전에 릴리스 페이지에서 확인한다. 버전을 고정할 수 없는 패키지 관리자보다 공식 릴리스 바이너리(플랫폼별 약 55~60 MB)를 우선하고, `go install ...@latest`나 `latest` 컨테이너 태그는 쓰지 않는다. 승인 후 같은 릴리스 페이지의 `osv-scanner_SHA256SUMS`와 바이너리의 SHA-256을 대조하고, 다르면 중단한다. 릴리스에는 `slsa-verifier`로 확인할 수 있는 SLSA 출처 증명(`multiple.intoto.jsonl`)도 있다.

취약점 DB는 별도 다운로드다. 오프라인 모드는 패키지 생태계별 `all.zip`(예: `npm`, `PyPI`)이 필요하고 DB 크기는 공식 문서에 없으므로 승인 요청 시 그 사실을 알린다. 다운로드는 승인 후에만 하며, `https://osv-vulnerabilities.storage.googleapis.com/<ECOSYSTEM>/all.zip`을 받거나 `--offline --download-offline-databases`를 쓴다. 문서에 있는 배치는 `<캐시>/osv-scalibr/<ECOSYSTEM>/all.zip`이고 `<캐시>`는 환경 변수 `OSV_SCANNER_LOCAL_DB_CACHE_DIRECTORY`로 정한다(없으면 사용자 캐시, 임시 폴더 순). 우연한 캐시에 결과가 좌우되지 않도록 프로젝트나 승인된 폴더로 지정한다.

## 개인정보: 오프라인 기본

기본은 `--offline` 오프라인 모드다. 로컬 DB만 쓰고, 아무것도 내려받지 않으며, 프로젝트나 의존성 정보를 보내지 않는다. 로컬 DB가 없으면 오류로 멈춘다. 전이 의존성 해석(`--no-resolve`)도 꺼진다.

`--offline` 없이 실행하는 온라인 모드는 사용자에게 의존성 목록이 외부로 전송된다고 알리고 승인받은 뒤에만 쓴다. OSV-Scalibr 소스(`enricher/vulnmatch/osvdev`)상 패키지마다 이름, 생태계, 버전(Git·C/C++ 소스는 커밋 해시)이 OSV.dev API로 조회되므로 내부 패키지 이름과 버전이 노출된다. Maven `pom.xml` 전이 의존성 해석은 deps.dev(또는 Maven Central, 지정한 저장소)를, 포함된 C/C++ 코드의 버전 추정은 OSV determineversion API를 조회한다. 문서와 소스를 읽은 근거이며 실제 네트워크 캡처로 확인한 것은 아니다. `--offline-vulnerabilities`만 쓰면 취약점 조회만 로컬이고 그 밖의 요청은 허용되므로 개인정보 보호 수단으로 쓰지 않는다.

## 실행과 검증

설치된 버전과 도움말을 먼저 확인하고 예시를 맞춘다. 실제 입력, 이미 있는 폴더의 사용하지 않는 출력 경로(상위 폴더가 없으면 만들지 않고 종료 코드 127로 실패한다), 최소 범위로 실행하고 내부 데이터를 외부로 보내지 않는다. 해석된 잠금 파일을 우선한다. `requirements.txt`, `pom.xml` 같은 매니페스트에서 읽은 버전은 최선 추정이라 실제 설치 버전과 다를 수 있다.

```text
osv-scanner scan source --offline --no-call-analysis=go --all-packages --format json --output-file out/osv.json -r project
osv-scanner scan source --offline --no-call-analysis=go --all-packages --format json --output-file out/osv-lock.json -L project/package-lock.json
osv-scanner scan source --offline --no-call-analysis=go --all-packages --format json --output-file out/osv-sbom.json -L project/bom.cdx.json
osv-scanner scan source --offline --no-call-analysis=go --format sarif --output-file out/osv.sarif -L project/package-lock.json
```

- 디렉터리 검사: `-r`은 하위 디렉터리도 찾는다. 잠금 파일, SBOM, Git 디렉터리를 찾고 `.gitignore`로 제외된 파일은 `--no-ignore` 없이는 건너뛰므로 빠진 잠금 파일이 없는지 확인한다.
- 잠금 파일·SBOM 검사: `-L <경로>`(긴 형식 `--lockfile`)는 여러 번 쓸 수 있다. SBOM은 파일 이름(`*.cdx.json`, `bom.json`, `*.spdx.json` 등)으로 인식하며 `--sbom`은 폐기 예정이다.
- `--no-call-analysis=go`는 기본으로 켜진 Go 호출 분석(Go 도구 체인 필요, 네트워크 요청 가능)을 끈다.
- `--all-packages`는 JSON, SPDX, CycloneDX 출력에 검사한 모든 패키지를 넣어 검사 범위의 근거가 된다. `--format`은 `table`(기본), `markdown`, `vertical`, `html`, `spdx-2-3`, `cyclonedx-1-5`도 받는다.
- 온라인 모드는 승인과 위 안내 후에만, `--offline` 없이 같은 명령을 쓴다.
- DB 다운로드는 승인 후에만 `osv-scanner scan source --offline --download-offline-databases -L project/package-lock.json`을 쓴다. 공식 예시는 다운로드 옵션을 `--offline-vulnerabilities`와 함께 쓰는데 그러면 다른 네트워크 요청이 허용되므로, 개인정보가 중요하면 `--offline`을 쓴다.

종료 코드(문서의 반환 코드): 0은 패키지를 찾았고 일치하는 취약점이 없음, 1은 패키지를 찾았고 취약점 등 검출이 있음(도구 실패로 보지 않는다), 127은 일반 오류, 128은 패키지를 찾지 못한 것이므로 대상을 검사하지 못했고 문제 없음이 아니다(`--allow-no-lockfiles`로 숨기지 않는다). SPDX·CycloneDX는 패키지 목록만 담지만 취약점이 있으면 종료 코드 1이다.

파일을 열어 `--all-packages` 출력의 패키지 수와 이름을 잠금 파일과 비교한다. DB 기준일은 v2.7.1이 불러온 `all.zip`의 경로만 출력하고 DB 날짜는 출력하지 않으며(오프라인 실행으로 확인), 내려받은 파일 자체의 시각은 데이터 게시 시점을 나타내지 않을 수 있으므로 버킷 객체의 `Last-Modified` 헤더(예: HEAD 요청, 네트워크 접근이므로 승인 필요)와 내려받은 날짜로 보고한다. 결과는 검토할 후보로 다룬다. 수정 버전은 OSV 데이터에서 오며 `--`는 수정 버전이 없다는 뜻이다.

## 오탐 처리

각 검출을 실제 패키지 버전과 프로젝트의 사용 방식에 비추어 검토한다. 확인된 오탐만 검사한 잠금 파일과 같은 폴더의 `osv-scanner.toml`로 제외한다(하위 폴더에는 적용되지 않으며 `--config`를 쓰면 모든 해당 파일을 대체한다). `[[IgnoredVulns]]`에 구체적인 `id`, 근거를 적은 `reason`, `effectiveUntil` 만료일을 넣고 추가한 규칙을 모두 보고한다. ID를 제외하면 그 별칭도 제외된다. 필드 없는 `[[PackageOverrides]]`의 `ignore = true`, 생태계·그룹 전체 제외, 검출을 숨기는 `--x-exclude`·`--all-vulns` 변경 같은 넓은 규칙은 쓰지 않고, 종료 코드 0을 얻으려고 검사 범위를 줄이거나 약한 출력으로 바꾸지 않는다.

## 오류와 대안

- 로컬 DB 없음: 오프라인 검사가 오류를 보고하고 종료 코드 127로 끝나지만 `Total 0 packages affected by 0 known vulnerabilities` 같은 요약도 함께 출력하므로 이를 문제 없음으로 읽지 않는다. 승인된 DB를 요청하고 그 전에는 미검증으로 보고한다.
- 종료 코드 128: 지원하는 잠금 파일이나 SBOM을 찾지 못했다. 경로, `.gitignore` 영향, 파일 이름을 지원 목록과 비교한다.
- `--licenses`와 `--offline`은 함께 쓸 수 없다. 라이선스 검사는 deps.dev 온라인 접근과 승인이 필요하다.
- 오류를 넘기려고 온라인 모드로 돌리지 않는다. 막힌 사유를 보고한다.
- DB가 준비돼 있으면 Trivy, 소스 패턴은 Semgrep, 저장소 내 비밀 노출은 Gitleaks를 사용한다.

## 결과 보고

결과를 성공, 부분 성공, 실패, 실행 불가, 승인 대기 중 하나로 분류하고 도구 버전과 체크섬 대조 결과, 오프라인·온라인 모드, DB 파일과 기준일, 설치·환경 변경, 산출물, 검증 근거(종료 코드, 패키지 검사 범위), 추가한 제외 규칙, 한계를 보고한다. 실행하지 않은 작업은 미검증으로 표시한다.

사용법과 설치 배포처는 [공식 문서](https://google.github.io/osv-scanner/)와 [공식 저장소](https://github.com/google/osv-scanner)를 확인한다.
