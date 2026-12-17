# stoke 사용 설명서

[← README](README_ko.md)

CMake 기반 stoke 기준입니다. 4.1.0까지의 릴리스에는 해당하지 않습니다. C/C++ 프로젝트 생성, 라이브러리 추가, 빌드 방법을 설명합니다.

- [준비](#준비)
- [빠른 시작](#빠른-시작)
- [프로젝트 만들기](#프로젝트-만들기)
- [빌드와 실행](#빌드와-실행)
- [라이브러리](#라이브러리)
- [테스트](#테스트)
- [CMakeLists.txt](#cmakeliststxt)
- [여러 프로젝트를 함께 관리하기](#여러-프로젝트를-함께-관리하기)
- [컴파일러](#컴파일러)
- [기존 프로젝트](#기존-프로젝트)
- [업데이트](#업데이트)
- [문제 해결](#문제-해결)

## 준비

1. [최신 릴리스](https://github.com/dvdsvds/stoke/releases/latest)에서 stoke를 설치합니다. 설치 방법은 [README](README_ko.md#설치)에 있습니다.
2. CMake 3.20 이상과 C/C++ 컴파일러(GCC, Clang, MSVC 중 하나)를 설치합니다.
3. 새 터미널에서 다음 명령어를 실행합니다.

```bash
stoke --version
```

## 빠른 시작

다음 명령어를 실행합니다.

```bash
stoke init hello
cd hello
stoke add fmtlib/fmt@12.2.1
```

`src/main.cpp`를 다음 내용으로 바꿉니다.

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

## 프로젝트 만들기

```bash
stoke init                    # 대화형
stoke init myapp              # myapp 폴더에 C++20 프로젝트 생성
stoke init myapp 23           # C++23
stoke init mylib c17          # C17
```

| 옵션 | 의미 |
| --- | --- |
| `-l c`, `-l cpp` | 언어 지정. 기본값은 C++이며, `c17` 형식의 표준은 C |
| `--yes` | 기존 `CMakeLists.txt`를 확인 없이 덮어쓰기 |

`CMakeLists.txt`, `cmake/stoke.cmake`, `include/`, `src/`, `tests/`, `.gitignore`를 생성합니다. `src/`에 파일이 있으면 예시 소스는 생성하지 않습니다.

## 빌드와 실행

```bash
stoke build                   # Debug 빌드
stoke build --release         # Release 빌드
stoke build --force           # 빌드 폴더를 지우고 다시 빌드
stoke build -v                # 자세한 출력
stoke run                     # 빌드 후 실행
stoke run myapp               # 실행 파일 타겟 지정
stoke clean                   # 빌드 결과 삭제
stoke clean --all             # 빌드 결과와 stoke.lock 삭제
```

빌드 결과는 `.stoke/build/`에 저장됩니다.

파일 변경 시 자동으로 실행하려면 다음 명령어를 사용합니다.

```bash
stoke watch                   # 빌드
stoke hot-reload              # 빌드 후 프로그램 재시작
```

## 라이브러리

[`packages/packages.toml`](../packages/packages.toml)에 있는 이름 또는 GitHub 저장소(`owner/repo`)를 지정합니다. git이 필요합니다.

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

`-D`는 라이브러리에 CMake 옵션을 넘깁니다. 링크할 타겟을 stoke가 고르지 못하면 `--target`으로 지정합니다.

### 의존성

라이브러리의 `CMakeLists.txt`에 `stoke_add_package()`가 있으면 함께 내려받습니다. 직접 만든 라이브러리는 이 방식을 사용합니다.

라이브러리가 `find_package()`로 다른 라이브러리를 요구하면 `stoke add`가 함께 추가합니다. 저장소는 `packages.toml`에서 찾고, 없으면 한 번 물어봅니다. 추가한 줄은 `CMakeLists.txt`에 남으므로 다음 빌드에서는 묻지 않습니다.

```
'fmt' is needed: adding fmtlib/fmt
```

CMake로 빌드하지 않는 라이브러리는 시스템에 설치해야 합니다.

두 라이브러리가 같은 저장소의 다른 태그를 요구하면 오류를 출력합니다. `stoke add owner/repo@<tag>`로 프로젝트에서 사용할 태그를 정합니다.

### 저장 위치

내려받은 소스는 `~/.stoke`(또는 `STOKE_HOME`)에 저장되며 프로젝트가 공유합니다. `stoke.lock`에는 태그와 커밋 해시가 기록됩니다.

## 테스트

`tests/`의 파일 하나가 테스트 프로그램 하나가 됩니다. 종료 코드가 0이면 통과합니다.

```cpp
#include "myapp/greet.hpp"

int main() {
    return greet("test") == "Hello from test!" ? 0 : 1;
}
```

```bash
stoke test                    # 전체 테스트
stoke test greet              # 이름이 일치하는 테스트
```

테스트는 `src/`에서 `main.cpp`를 제외한 코드와 링크됩니다.

## CMakeLists.txt

생성된 파일의 주요 부분입니다.

```cmake
include(cmake/stoke.cmake)
stoke_add_package(spdlog 1.17.0)

file(GLOB_RECURSE sources CONFIGURE_DEPENDS src/*.cpp)
list(FILTER sources EXCLUDE REGEX "/src/main\\.cpp$")
add_library(myapp_core STATIC ${sources})
target_include_directories(myapp_core PUBLIC include)

add_executable(myapp src/main.cpp)
target_link_libraries(myapp PRIVATE myapp_core)
```

`stoke_add_package()` 줄은 타겟 선언보다 앞에 있어야 합니다. 패키지 이름과 버전은 변수 없이 직접 작성합니다.

## 여러 프로젝트를 함께 관리하기

```bash
mkdir mono && cd mono
stoke init --workspace        # 루트 CMakeLists.txt 생성
stoke new server              # server 추가
stoke new tool -l c -V c17    # C 프로젝트 추가
stoke build                   # 전체 빌드
stoke test                    # 전체 테스트
stoke run server
```

라이브러리는 각 프로젝트 폴더에서 `stoke add`로 추가합니다. 프로젝트 폴더에서 `stoke build`를 실행하면 해당 프로젝트만 빌드합니다.

## 컴파일러

Windows에서는 GCC가 있으면 GCC를 선택합니다. 다른 컴파일러는 `CC`, `CXX` 또는 `CMAKE_GENERATOR` 환경 변수로 지정합니다. 지정을 바꾼 뒤에는 `stoke build --force`를 실행합니다.

```bash
stoke cpp list                # 감지된 C++ 컴파일러
stoke c list                  # 감지된 C 컴파일러
stoke doctor                  # cmake, 컴파일러, lock 파일 점검
```

프로젝트 전용 GCC를 설치할 수 있습니다. 다운로드는 Windows만 지원합니다. 프로젝트 폴더에서 다음 명령어를 실행합니다.

```bash
stoke install cpp --list
stoke install cpp --version=15.2.0
stoke uninstall cpp --version=15.2.0
```

설치한 GCC를 터미널에서 사용하려면 다음 명령어를 실행합니다.

```bash
stoke exec -- g++ --version                       # 한 번만 실행
eval "$(stoke env)"                               # bash, zsh: 현재 셸에 적용
stoke env | Out-String | Invoke-Expression        # PowerShell: 현재 셸에 적용
```

## 기존 프로젝트

`project()`가 있는 `CMakeLists.txt`가 있으면 `stoke build`, `stoke run`, `stoke test`, `stoke add`를 사용할 수 있습니다. `stoke add`는 `cmake/stoke.cmake`를 생성하고 `include()` 줄을 추가합니다.

`stoke.toml` 프로젝트는 자동으로 변환되지 않습니다. 프로젝트 폴더에서 `stoke init`을 실행한 뒤 컴파일 옵션을 `CMakeLists.txt`로 옮기고 `stoke add`로 라이브러리를 다시 추가합니다.

## 업데이트

새 버전이 있으면 명령어 실행 후 하루에 한 번 알림이 표시됩니다.

```bash
stoke self-update --check     # 확인만
stoke self-update             # 업데이트
```

알림을 끄려면 환경 변수 `STOKE_NO_UPDATE_CHECK=1`을 설정합니다.

명령어 자동완성을 사용하려면 `stoke completions bash`(또는 `zsh`, `fish`)의 출력을 셸 설정에 추가합니다.

## 문제 해결

| 증상 | 확인할 것 |
| --- | --- |
| `no CMakeLists.txt with project()` | 프로젝트 폴더에서 실행했는지 확인합니다. |
| `cmake configure failed` | 컴파일러 설치와 `PATH`를 확인합니다. |
| `Version conflict` | 해결 방법은 [의존성](#의존성)에 있습니다. |
| `can't tell which target` | `stoke add`에 `--target`을 지정합니다. |
| 빌드 결과가 올바르지 않음 | `stoke build --force` 또는 `stoke clean`을 실행합니다. |

문제가 해결되지 않으면 `stoke doctor`를 실행합니다. 출력을 첨부해 [이슈](https://github.com/dvdsvds/stoke/issues)를 등록합니다.
