# 데이터 분석과 엔지니어링

로컬 Python 분석이나 재사용 가능한 파이프라인은 [AI와 머신러닝 참조](ai-ml.md)의 uv·Kedro를 검토한다. 웨어하우스에서 SQL 모델의 구조와 빌드 규칙을 관리하려면 기존 dbt 표준을 확인한다.

## Cookiecutter Data Science

데이터, 노트북, 모델, 보고서를 구분하는 분석 프로젝트 구조가 필요할 때 사용한다. v2의 `ccds`는 Python 3.10 이상이 필요하다. 프로젝트가 고정한 템플릿 버전을 확인하고, 이미 설치된 도구를 부모 디렉터리에서 실행한다.

```text
ccds
```

질문에 프로젝트 이름, Python·의존성 관리 도구, 라이선스 등 필요한 값만 지정한다. 예상 출력 경로와 기존 폴더 충돌을 먼저 확인한다. 생성 후 데이터 폴더와 패키지, 환경 설정, Makefile이 의도와 맞는지 확인한다. 환경 동기화, 데이터·모델 내려받기와 Makefile 대상 실행은 별도 검토한다.

[공식 CCDS 시작 가이드](https://cookiecutter-data-science.drivendata.org/) · [생성 결과와 작업 흐름](https://cookiecutter-data-science.drivendata.org/using-the-template/)

## dbt Core

예시는 Python 기반 dbt Core 1.x의 프로젝트 생성 흐름이다. `dbt --version`으로 Core와 어댑터를 구분하고, 해당 릴리스의 지원 Python·어댑터 조합을 공식 표에서 확인한다. 팀에 이미 dbt가 있으면 같은 배포판과 프로젝트 구조를 사용한다.

```text
dbt init analytics_demo --skip-profile-setup
```

새 디렉터리에서 실행하고 `dbt_project.yml`과 모델 폴더가 만들어졌는지 확인한다. 위 옵션은 초기 프로필 설정을 건너뛴다. 승인된 로컬 프로필, 어댑터 및 패키지가 준비됐을 때 대상 환경을 확인해 파싱이나 테스트를 수행한다. 외부 웨어하우스 연결, 패키지 다운로드, 시드나 모델 실행은 각각 요청 범위와 승인 여부를 확인한다. 연결이나 SQL 실행을 하지 않았다면 생성 여부와 구분해 보고한다.

[dbt init](https://docs.getdbt.com/reference/commands/init) · [dbt 릴리스·배포판](https://docs.getdbt.com/docs/dbt-versions) · [Python 호환 표](https://docs.getdbt.com/faqs/Core/install-python-compatibility)
