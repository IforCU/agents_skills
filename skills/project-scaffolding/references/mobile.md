# 모바일

## Flutter

Android 또는 iOS 앱이 필요하고 조직 표준이 Flutter라면 승인된 SDK 버전을 재사용한다. `flutter --version`, `flutter create --help`, SDK 채널과 프로젝트의 Dart 범위를 확인한다. Android 빌드에는 대상 버전의 Android SDK와 JDK·Gradle 환경, iOS 빌드에는 macOS와 호환되는 Xcode가 필요하다. 플랫폼별 실제 지원 버전은 설치된 Flutter 릴리스 문서와 일치시킨다.

```text
flutter create --no-pub --platforms=android,ios demo_app
```

`--no-pub`은 프로젝트의 Pub 의존성 가져오기를 건너뛴다. SDK 첫 실행이나 플랫폼 빌드는 별도로 캐시·아티팩트를 가져올 수 있으므로 이전에 준비된 SDK인지 확인한다. 사용자 요청에 맞는 플랫폼만 지정하고 기존 앱 디렉터리에서 `flutter create .`를 실행하기 전에는 덮어쓸 플랫폼 파일을 검토한다.

`pubspec.yaml`, `lib/main.dart`와 실제로 생성된 플랫폼 폴더를 확인한다. 기기나 에뮬레이터 및 의존성이 준비된 플랫폼별로 빌드·실행을 검증하고, iOS처럼 현재 호스트에서 검증할 수 없는 항목은 구분한다.

[Flutter CLI](https://docs.flutter.dev/reference/flutter-cli) · [플랫폼 지원표](https://docs.flutter.dev/reference/supported-platforms) · [공식 create 구현](https://github.com/flutter/flutter/blob/master/packages/flutter_tools/lib/src/commands/create.dart)

## React Native와 Expo

신규 React Native 앱에서 Expo가 사용자 요구와 팀 표준에 맞으면 공식 `create-expo-app`을 선택한다. 기존 React Native 프로젝트는 Expo 전환을 임의로 수행하지 않는다. Expo SDK 버전별 React Native·React·Node.js 호환성과 Android SDK 또는 iOS의 Xcode 요건을 확인한다.

```text
npx create-expo-app@latest demo-mobile --no-install --no-agents-md
```

현재 CLI 도움말에서 두 옵션을 지원하는지 확인한다. `--no-install`은 앱의 npm 의존성과 CocoaPods 설치를 생략하고, `--no-agents-md`는 기본 에이전트 안내 파일과 설정을 생략한다. `npx`와 템플릿 선택은 원격 패키지를 가져올 수 있으므로 이미 준비된 생성기와 템플릿을 우선 확인하고, 필요하면 정확한 버전과 함께 승인받는다. 생성 후 `package.json`, Expo 설정과 라우팅 또는 진입점을 확인한다.

[React Native 공식 시작 안내](https://reactnative.dev/docs/environment-setup) · [create-expo-app 옵션](https://docs.expo.dev/more/create-expo/) · [Expo SDK 호환 표](https://docs.expo.dev/versions/latest/)
