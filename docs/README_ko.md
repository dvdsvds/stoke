<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="images/logo-dark.png">
    <img src="images/logo.png" alt="stoke" width="400">
  </picture>
</p>

<h2 align="center">C/C++ 패키지 매니저 겸 빌드 도구</h2>

<p align="center">
  <a href="https://github.com/dvdsvds/stoke/releases/latest"><img src="https://img.shields.io/github/v/release/dvdsvds/stoke" alt="최신 릴리스"></a>
  <a href="https://github.com/dvdsvds/stoke/blob/main/LICENSE"><img src="https://img.shields.io/github/license/dvdsvds/stoke" alt="라이선스"></a>
</p>

<p align="center"><a href="../README.md">English</a> · <b>한국어</b></p>

stoke는 CMake 프로젝트를 생성하고, GitHub 저장소의 라이브러리를 추가하고, 빌드·실행·테스트하는 C/C++ 패키지 매니저 겸 빌드 도구입니다. 라이브러리 소스 다운로드와 include 경로, 링크 설정을 자동으로 처리합니다.

현재 초기 단계(알파)입니다.

## 주요 기능

- **프로젝트 생성:** `stoke init`은 C 또는 C++ CMake 프로젝트를 생성합니다. 기본 표준은 C++20입니다.
- **라이브러리:** `stoke add`는 GitHub에서 라이브러리를 다운로드하고 프로젝트와 함께 빌드하고 링크합니다. 저장소에 `CMakeLists.txt`가 있어야 합니다.
- **의존성:** 라이브러리가 `stoke_add_package()`나 `find_package()`로 요구하는 다른 라이브러리를 함께 추가합니다. [패키지 목록](../packages/packages.toml)에 없는 저장소는 입력받습니다.
- **버전 고정:** `stoke.lock`에 라이브러리의 태그와 커밋을 기록합니다.
- **빌드, 실행, 테스트:** `stoke build`, `stoke run`, `stoke test`는 CMake와 CTest를 호출합니다. `stoke watch`는 소스 파일이 저장되면 다시 빌드하고 실행합니다.
- **실행 중에 사용하는 파일:** 빌드할 때마다 `assets/`의 파일을 실행 파일 옆에 복사합니다.
- **프로젝트 전용 GCC (Windows만 지원):** `stoke install cpp`는 프로젝트 안에 GCC를 다운로드합니다.

미리 빌드된 라이브러리 바이너리는 제공하지 않습니다.

## 요구 사항

| 항목 | 조건 |
| --- | --- |
| 운영체제 | 배포 파일 기준 Windows x64, macOS arm64, Linux x86_64(glibc 2.35 이상) |
| CMake | 3.20 이상 |
| 컴파일러 | 프로젝트의 언어 표준을 지원하는 GCC, Clang 또는 MSVC |
| Git | 라이브러리를 추가할 때 필요 |
| Python | 배포 파일은 필요 없음. 소스에서 설치하면 3.11 이상 |

stoke는 컴파일러의 최소 버전을 검사하지 않습니다.

## 설치

### Windows

[최신 릴리스](https://github.com/dvdsvds/stoke/releases/latest)의 `stoke-setup-X.Y.Z.exe`를 실행하고 **stoke를 PATH 환경 변수에 추가**를 선택합니다. 기본 설치 경로는 `%LOCALAPPDATA%\Programs\stoke`입니다.

### macOS와 Linux

[최신 릴리스](https://github.com/dvdsvds/stoke/releases/latest)에서 시스템에 맞는 `.tar.gz` 파일을 다운로드하고, 다운로드한 폴더에서 다음 명령어를 실행합니다. stoke는 `~/.local/share/stoke`에 설치됩니다.

```bash
mkdir -p ~/.local/share
tar xzf stoke-*.tar.gz -C ~/.local/share
echo 'export PATH="$HOME/.local/share/stoke:$PATH"' >> ~/.bashrc   # zsh는 ~/.zshrc
```

배포 파일에는 코드 서명이 없습니다. macOS가 첫 실행을 차단하면 `stoke` 파일을 Control-클릭하고 **열기**를 선택합니다.

### 소스에서 설치

```bash
git clone https://github.com/dvdsvds/stoke.git
cd stoke
pip install -e .
```

### 설치 확인

새 터미널에서 다음 명령어를 실행합니다.

```bash
stoke --version
```

## 사용 방법

프로젝트를 생성하고 라이브러리를 추가합니다.

```bash
stoke init myapp
cd myapp
stoke add fmtlib/fmt@12.2.1
```

`src/main.cpp`를 다음 코드로 변경합니다.

```cpp
#include <fmt/core.h>

int main() {
    fmt::print("Hello {}\n", 42);
}
```

빌드하고 실행합니다.

```bash
stoke build
stoke run
```

프로그램은 `Hello 42`를 출력합니다. 빌드 결과는 `.stoke/build/`에 저장됩니다.

| 명령어 | 동작 |
| --- | --- |
| `stoke init [name] [standard]` | 프로젝트 생성 |
| `stoke add <name>[@tag]`, `stoke remove <name>` | 라이브러리 추가, 제거 |
| `stoke check`, `stoke update` | 라이브러리의 새 버전 확인, 적용 |
| `stoke build`, `stoke run`, `stoke test` | 빌드, 실행, 테스트 |
| `stoke watch` | 소스 파일이 저장될 때마다 다시 빌드하고 실행. `assets/`의 변경은 복사만 실행 |
| `stoke reload` | stoke 업데이트 후 프로젝트의 stoke 관련 파일 갱신 |
| `stoke clean` | 빌드 결과 삭제 |
| `stoke change packages project\|global` | 라이브러리 소스의 저장 위치 선택 |
| `stoke install cpp`, `stoke uninstall cpp` | 프로젝트 전용 GCC 관리 |
| `stoke self-update` | stoke 업데이트 |

`stoke build --release`는 Release 빌드를 생성합니다. 컴파일 옵션과 타겟은 `CMakeLists.txt`에서 설정합니다. 명령어별 옵션은 `stoke <명령어> --help`로 확인합니다.

### 실행 중에 사용하는 파일

설정, 이미지, 폰트처럼 프로그램이 실행 중에 읽는 파일은 프로젝트 폴더의 `assets/`에 저장합니다. 빌드할 때마다 이 폴더를 실행 파일 옆에 복사합니다. 예를 들어 `.stoke/build/debug/assets/style.css`에 복사합니다.

- 실행 파일을 다른 폴더로 옮길 때는 `assets/`도 함께 옮겨야 합니다.
- Debug와 Release 빌드에 각각 복사되므로 디스크 공간을 추가로 사용합니다.
- 복사된 파일을 직접 수정하면 다음 빌드에서 덮어씁니다.

`stoke_project()`로 빌드하지 않는 타겟에는 [`stoke_copy_assets(<target>)`](https://dvdsvds.github.io/stoke/ko/configuration/cmakelists/#assets)를 사용합니다.

### 라이브러리 코드

라이브러리의 코드는 빌드 과정에서 실행됩니다. 신뢰할 수 있는 저장소만 추가합니다.

## 문서

- [문서 사이트](https://dvdsvds.github.io/stoke/ko/): 명령어, `CMakeLists.txt` 함수, `stoke.lock`, 컴파일러
- [사용 설명서](HOW_TO_USE_KO.md)

## 프로젝트 구조

| 경로 | 내용 |
| --- | --- |
| `src/stoke/cli/` | 명령어 정의 |
| `src/stoke/` | 프로젝트 파일, 패키지 다운로드, CMake 호출 |
| `packages/packages.toml` | 라이브러리의 짧은 이름과 저장소 |
| `docs/` | 한국어 README와 사용 설명서 |
| `website/docs/` | 문서 사이트 |
| `scripts/`, `.github/workflows/` | 릴리스와 배포 |

공개 인터페이스는 `stoke` 명령어와 CMake 함수 `stoke_add_package()`, `stoke_project()`, `stoke_copy_assets()`입니다. Python 모듈은 내부 구현입니다.

## 테스트

`stoke test`는 stoke로 만든 프로젝트의 테스트를 실행합니다. `tests/`의 파일 하나가 테스트 프로그램 하나이며, 종료 코드가 0이면 통과입니다.

stoke 자체의 자동화된 테스트는 없습니다. 버전을 올리는 릴리스 워크플로는 먼저 Ubuntu에서 `init`, `add`, `build`, `run`을 실행합니다.

## 문제 해결

| 증상 | 해결 방법 |
| --- | --- |
| `cmake not found in PATH` | CMake를 설치하고 새 터미널을 엽니다. |
| `no CMakeLists.txt with project()` | 프로젝트 폴더에서 명령어를 실행합니다. |
| `cmake configure failed` | 컴파일러 설치 여부와 `PATH`를 확인합니다. |
| `Version conflict` | `stoke add owner/repo@<tag>`로 사용할 태그를 지정합니다. |
| 변경한 컴파일러가 적용되지 않음 | `stoke build --force`를 실행합니다. |

알려진 제한 사항은 다음과 같습니다.

- Windows의 MinGW 환경에서 stoke 1.2.3 이하는 경로에 한글 등 ASCII가 아닌 문자가 있는 프로젝트를 빌드하지 못합니다.
- Windows의 MinGW 환경에서 `src/`의 소스 파일 이름은 ASCII 문자여야 합니다.
- `tests/`의 파일 이름은 CMake 타겟 이름이 되므로 모든 운영체제에서 ASCII 문자여야 합니다.
- `assets/`의 파일 이름에는 세미콜론(`;`), 백슬래시, 줄바꿈을 사용할 수 없습니다.

버그는 운영체제, `stoke --version`의 출력, 실행한 명령어와 전체 출력, `CMakeLists.txt`를 첨부해 [GitHub Issues](https://github.com/dvdsvds/stoke/issues)에 등록합니다.

## 기여

개발 환경 구성, 버그 제보, 기능 제안, Pull Request 절차는 [CONTRIBUTING.md](../CONTRIBUTING.md)에 있습니다.

## 버전 및 호환성

버전별 변경 사항은 [Releases](https://github.com/dvdsvds/stoke/releases)에 있습니다. 공식 호환성 정책은 아직 없습니다.

`stoke build`는 이전 버전의 `stoke init`이 생성한 빌드 규칙을 수정하지 않은 경우에만 갱신합니다. 이전 버전의 `stoke.toml`은 읽지 않습니다. 프로젝트 폴더에서 `stoke init`을 실행해 `CMakeLists.txt`를 생성합니다.

## 라이선스

stoke는 [MIT 라이선스](../LICENSE)로 배포합니다. `stoke add`로 추가한 라이브러리에는 각 라이브러리의 라이선스가 적용됩니다.

stoke는 [watchdog](https://pypi.org/project/watchdog/)(Apache-2.0), [py7zr](https://pypi.org/project/py7zr/)(LGPL-2.1-or-later), [questionary](https://pypi.org/project/questionary/)(MIT)를 사용합니다.
