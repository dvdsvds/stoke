# stoke 사용 설명서

[← README](README_ko.md)

C/C++ 프로젝트 생성, 라이브러리 추가, 빌드 방법을 설명합니다.

- [준비](#준비)
- [빠른 시작](#빠른-시작)
- [프로젝트 생성](#프로젝트-생성)
- [빌드와 실행](#빌드와-실행)
- [라이브러리](#라이브러리)
- [테스트](#테스트)
- [CMakeLists.txt](#cmakeliststxt)
- [컴파일러](#컴파일러)
- [문제 해결](#문제-해결)

## 준비

1. [최신 릴리스](https://github.com/dvdsvds/stoke/releases/latest)에서 stoke를 설치합니다. 설치 방법은 [README](README_ko.md#설치)에 있습니다.
2. CMake 3.20 이상과 C/C++ 컴파일러(GCC, Clang, MSVC 중 하나)를 설치합니다.
3. 새 터미널에서 다음 명령어를 실행합니다.

```bash
stoke --version
```

새 버전이 있으면 명령어 실행 후 알림을 표시합니다. 환경 변수 `STOKE_NO_UPDATE_CHECK=1`을 설정하면 표시하지 않습니다.

## 빠른 시작

다음 명령어를 실행합니다.

```bash
stoke init hello
cd hello
stoke add fmtlib/fmt@12.2.1
```

`src/main.cpp`를 다음 내용으로 변경합니다.

```cpp
#include <fmt/core.h>

int main() {
    fmt::print("안녕하세요 {}\n", 42);
}
```

다음 명령어를 실행합니다.

```bash
stoke build
stoke run
```

## 프로젝트 생성

```bash
stoke init                    # 대화형
stoke init myapp              # myapp 폴더에 C++20 프로젝트 생성
stoke init myapp 23           # C++23
stoke init mylib c17          # C17
```

대화형에서는 위치와 프로젝트 이름을 입력받아 `<위치>/<프로젝트 이름>/` 폴더를 생성합니다. 위치의 기본값은 현재 폴더입니다. 이름 없이 옵션만 지정하면(`stoke init --yes`) 현재 폴더를 초기화합니다.

| 옵션 | 의미 |
| --- | --- |
| `-l c`, `-l cpp` | 언어 지정. 기본값은 C++이며, `c17` 형식의 표준은 C |
| `--yes` | 기존 `CMakeLists.txt`를 확인 없이 덮어쓰기 |
| `--editor vscode`, `vim` | 에디터 설정 생성. `.vscode/` 또는 `.clangd`. 대화형에서는 선택 |

`CMakeLists.txt`, `include/`, `src/`, `tests/`, `.gitignore`, `stoke.lock`을 생성합니다. `src/`에 파일이 있으면 예시 소스는 생성하지 않습니다.

## 빌드와 실행

```bash
stoke build                   # Debug 빌드
stoke build --release         # Release 빌드
stoke build --force           # 빌드 폴더를 삭제하고 빌드
stoke build -v                # 자세한 출력
stoke run                     # 빌드 후 실행
stoke run myapp               # 실행 파일 타겟 지정
stoke run -- font.ttf         # -- 뒤의 인자를 프로그램에 전달
stoke clean                   # 빌드 결과 삭제
stoke clean --all             # 빌드 결과와 stoke.lock의 라이브러리 목록 삭제
```

빌드 중에는 진행 막대(`[=====>    ] [50%]`)를 표시합니다. 빌드가 실패하면 실패한 단계와 컴파일러 오류를 표시하고 중단합니다. 전체 출력은 `-v`로 확인합니다. 빌드 결과는 `.stoke/build/`에 저장됩니다. Windows에서는 실행 파일이 사용하는 라이브러리 DLL(`SDL3.dll` 등)을 실행 파일 옆에 복사합니다.

`stoke watch`는 소스 파일이 저장될 때마다 다시 빌드하고 실행합니다. `assets/`의 파일만 변경되면 프로그램을 다시 시작하지 않고 파일만 복사합니다.

```bash
stoke watch                   # 빌드 후 실행, 소스 파일이 저장되면 반복
```

실행 중인 프로그램은 종료한 뒤 다시 시작합니다.

### 실행 중에 사용하는 파일

설정, 이미지, 폰트처럼 프로그램이 실행 중에 읽는 파일은 프로젝트 폴더의 `assets/`에 저장합니다. 빌드할 때마다 이 폴더를 실행 파일 옆에 복사합니다. 예를 들어 `.stoke/build/debug/assets/style.css`에 복사합니다.

- 실행 파일을 다른 폴더로 옮길 때는 `assets/`도 함께 옮겨야 합니다.
- Debug와 Release 빌드에 각각 복사되므로 디스크 공간을 추가로 사용합니다.
- 복사된 파일을 직접 수정하면 다음 빌드에서 덮어씁니다.
- `assets/`에서 삭제한 파일은 실행 파일 옆에서도 삭제합니다. 프로그램이 생성한 파일은 유지합니다.

`assets/style.css` 같은 상대 경로는 실행 파일의 폴더가 아니라 프로그램을 실행한 폴더를 기준으로 합니다.

직접 작성한 타겟에는 타겟 선언 뒤에 `stoke_copy_assets(<target>)`를 작성합니다.

코드 분석과 자동완성은 clangd가 맡습니다. `stoke build`·`add`·`remove`로 CMake 구성이 실행되면 `compile_commands.json`을 갱신하고, `.clangd`가 없으면 생성합니다. Visual Studio generator는 `compile_commands.json`을 만들지 않습니다.

`stoke init`에서 VS Code를 선택하면 clangd 확장이 필요합니다. `.vscode/settings.json`에서 C/C++ 확장의 IntelliSense를 끄며, C/C++ 확장은 디버깅에만 사용합니다. 프로젝트를 처음 열 때 VS Code가 두 확장을 권장합니다.

stoke를 업데이트한 뒤에는 프로젝트 폴더에서 `stoke reload`를 실행합니다. 이전 버전이 만든 `CMakeLists.txt`의 빌드 규칙, `.stoke/stoke.cmake`, `.gitignore`, 에디터 설정을 현재 버전에 맞춥니다. `.vscode/` 폴더가 있으면 `settings.json`에 빠진 항목을 추가하며, 이미 있는 값은 바꾸지 않습니다. 직접 수정한 빌드 규칙은 바꾸지 않습니다. 빌드는 하지 않습니다.

## 라이브러리

[`packages/packages.toml`](../packages/packages.toml)에 있는 이름 또는 GitHub 저장소(`owner/repo`)를 지정합니다. Git이 필요합니다.

```bash
stoke add spdlog                         # 태그 목록에서 선택
stoke add spdlog@v1.17.0                 # 태그, 브랜치, 커밋 지정
stoke add owner/repo                     # GitHub 저장소 직접 지정
stoke remove spdlog
```

`CMakeLists.txt`에 다음 줄이 추가됩니다.

```cmake
stoke_add_package(gabime/spdlog v1.17.0)
```

### 옵션과 타겟

```bash
stoke add gabime/spdlog@v1.17.0 -D SPDLOG_FMT_EXTERNAL=ON
stoke add owner/repo@v1.0.0 --target mylib
```

`-D`는 라이브러리에 CMake 옵션을 전달합니다. stoke가 링크할 타겟을 결정하지 못하면 `--target`으로 지정합니다.

### 의존성

라이브러리의 `CMakeLists.txt`에 `stoke_add_package()`가 있으면 지정된 라이브러리를 함께 다운로드합니다. 직접 만든 라이브러리는 이 방식을 사용합니다.

라이브러리가 `find_package()`로 다른 라이브러리를 요구하면 `stoke add`가 함께 추가합니다. 저장소는 `packages.toml`에서 찾습니다. 목록에 없으면 저장소를 입력받습니다. 추가한 줄은 `CMakeLists.txt`에 남으므로 다음 빌드에서는 다시 입력하지 않습니다.

```
'fmt' is needed: adding fmtlib/fmt
```

CMake로 빌드하지 않는 라이브러리는 시스템에 설치해야 합니다.

두 라이브러리가 같은 저장소의 다른 태그를 요구하면 오류를 표시하고 중단합니다. `stoke add owner/repo@<tag>`로 프로젝트에서 사용할 태그를 지정합니다.

### 업데이트

`stoke.lock`에 기록된 커밋은 저장소가 변경되어도 그대로 사용합니다. 새 버전은 `stoke check`로 확인하고 `stoke update`로 적용합니다.

```bash
stoke check                   # 새 버전이 있는 라이브러리 목록
stoke update                  # 목록의 버전으로 모두 업데이트
stoke update fmt              # 하나만 업데이트
```

```
Updates available:
  fmtlib/fmt     12.0.0 -> 12.2.1
  cx-cpp/gui     main (54a857b) -> main (9c1e2f0)
```

태그로 지정한 라이브러리는 같은 형식의 더 높은 태그로 변경됩니다. `release-3.4.22`라면 `release-`로 시작하는 태그만 확인하고, `-rc` 같은 사전 릴리스는 제외합니다. 브랜치로 지정한 라이브러리는 그 브랜치의 최신 커밋으로 변경됩니다. 커밋 해시로 지정한 라이브러리는 변경되지 않습니다.

### 저장 위치

다운로드한 소스의 위치는 `stoke.lock`의 `packages` 설정을 따릅니다. `stoke.lock`에는 태그와 커밋 해시도 기록됩니다.

| `packages` | 위치 | 특징 |
| --- | --- | --- |
| `project` | `.stoke/packages/` | 이 프로젝트만 사용합니다. `stoke init`의 기본값입니다. |
| `global` | `~/.stoke/src/`(또는 `STOKE_HOME`) | 모든 프로젝트가 공유하며, 같은 커밋은 한 번만 다운로드합니다. |

```bash
stoke change                  # 현재 설정 확인
stoke change packages global  # 전역으로 변경
stoke init myapp --packages global
```

`project`일 때는 `stoke add`·`update`·`remove` 뒤에 `stoke.lock`에 없는 이전 소스를 삭제합니다. `global`의 소스는 다른 프로젝트가 사용할 수 있으므로 삭제하지 않습니다.

설정을 변경하면 다음 빌드부터 새 위치를 사용합니다. `project`일 때 전역에 같은 커밋이 있으면 다운로드하지 않고 복사합니다. `packages` 설정이 없는 프로젝트는 `global`로 동작합니다.

## 테스트

`tests/`의 파일 하나가 테스트 프로그램 하나가 됩니다. 종료 코드가 0이면 통과합니다.

```cpp
int main() {
    return 1 + 1 == 2 ? 0 : 1;
}
```

```bash
stoke test                    # 전체 테스트
stoke test math               # 이름이 일치하는 테스트
```

테스트는 `src/`에서 `main.cpp`를 제외한 코드와 링크됩니다.

## CMakeLists.txt

생성된 파일의 주요 부분입니다.

```cmake
include(.stoke/stoke.cmake)
stoke_add_package(gabime/spdlog v1.17.0)

stoke_project()
```

`stoke_project()`는 `src/main.*`을 프로그램으로, 나머지 `src/` 파일을 `myapp_core` 라이브러리로, `tests/`의 파일을 각각 테스트로 빌드합니다. 파일을 추가하거나 삭제해도 `CMakeLists.txt`는 변경되지 않습니다. 이전 버전 `stoke init`이 생성한 빌드 규칙은 `stoke build`가 이 한 줄로 변경합니다. 직접 수정한 규칙은 변경하지 않습니다.

`stoke_add_package()` 줄은 타겟 선언보다 앞에 있어야 합니다. 저장소와 태그는 변수 없이 직접 작성합니다. `.stoke/stoke.cmake`는 stoke가 빌드할 때 생성하며 Git 저장소에 커밋하지 않습니다. 새로 복제(clone)한 프로젝트에서는 `stoke build`를 한 번 실행해야 `cmake` 명령과 IDE에서 프로젝트를 구성(configure)할 수 있습니다.

## 컴파일러

Windows에서는 GCC가 있으면 GCC를 선택합니다. 다른 컴파일러는 `CC`, `CXX` 또는 `CMAKE_GENERATOR` 환경 변수로 지정합니다. 지정을 변경한 뒤에는 `stoke build --force`를 실행합니다.

프로젝트 전용 GCC를 설치할 수 있습니다. 현재 Windows만 지원합니다. 프로젝트 폴더에서 다음 명령어를 실행합니다.

```bash
stoke install cpp --list
stoke install cpp --version=15.2.0
stoke uninstall cpp --version=15.2.0
```

## 문제 해결

| 증상 | 확인할 것 |
| --- | --- |
| `no CMakeLists.txt with project()` | 프로젝트 폴더에서 실행했는지 확인합니다. |
| `cmake configure failed` | 컴파일러 설치와 `PATH`를 확인합니다. |
| `Version conflict` | 해결 방법은 [의존성](#의존성)에 있습니다. |
| `can't tell which target` | `stoke add`에 `--target`을 지정합니다. |
| 빌드 결과가 올바르지 않음 | `stoke build --force` 또는 `stoke clean`을 실행합니다. |

버그는 `stoke build -v`의 출력을 첨부해 [GitHub Issues](https://github.com/dvdsvds/stoke/issues)에 등록합니다.
