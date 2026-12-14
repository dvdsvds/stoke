# stoke 사용 설명서

[← README](README_ko.md)

stoke 4.1.0 기준입니다. C/C++ 프로젝트 생성, 라이브러리 추가, 빌드 방법을 설명합니다.

- [준비](#준비)
- [빠른 시작](#빠른-시작)
- [프로젝트 만들기](#프로젝트-만들기)
- [빌드와 실행](#빌드와-실행)
- [라이브러리](#라이브러리)
- [테스트](#테스트)
- [stoke.toml](#stoketoml)
- [여러 프로젝트를 함께 관리하기](#여러-프로젝트를-함께-관리하기)
- [컴파일러](#컴파일러)
- [CMake, Meson 프로젝트](#cmake-meson-프로젝트)
- [빌드 캐시 공유](#빌드-캐시-공유)
- [업데이트](#업데이트)
- [문제 해결](#문제-해결)

## 준비

1. [최신 릴리스](https://github.com/dvdsvds/stoke/releases/latest)에서 stoke를 설치합니다. 설치 방법은 [README](README_ko.md#설치)에 있습니다.
2. C/C++ 컴파일러(GCC, Clang, MSVC 중 하나)를 설치합니다.
3. 새 터미널에서 다음 명령어를 실행합니다.

```bash
stoke --version
```

## 빠른 시작

다음 명령어를 실행합니다.

```bash
stoke init hello
cd hello
stoke add fmt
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
| `--lock-mode commit` | 프로젝트 루트의 `stoke.lock` 사용 (기본값) |
| `--lock-mode local` | `.stoke/` 안의 lock 파일 사용 |
| `--yes` | 기존 `stoke.toml`을 확인 없이 덮어쓰기 |

## 빌드와 실행

```bash
stoke build                   # debug 빌드 (-O0 -g)
stoke build --release         # release 빌드 (-O2)
stoke build --force           # 캐시를 무시하고 전부 다시 컴파일
stoke build -v                # 자세한 출력
stoke run                     # 실행 (빌드 후)
stoke run --release           # release 빌드 실행
stoke clean                   # 빌드 결과 삭제
stoke clean --all             # 빌드 결과와 lock 파일 삭제
```

변경된 파일과 변경된 헤더를 include하는 파일만 다시 컴파일합니다.

파일 변경 시 자동으로 실행하려면 다음 명령어를 사용합니다.

```bash
stoke watch                   # 빌드
stoke hot-reload              # 빌드 후 프로그램 재시작
```

## 라이브러리

```bash
stoke add spdlog              # 최신 버전
stoke add spdlog@1.15.3       # 특정 버전
stoke add fmt@^11             # 11.x 버전
stoke remove spdlog
```

지원하는 라이브러리는 `fmt`와 `spdlog`입니다. 레시피는 [`packages/`](../packages/) 폴더에 있습니다.

### 버전 조건

`stoke.toml`의 `[dependencies]`를 직접 수정할 수 있습니다.

| 표기 | 의미 |
| --- | --- |
| `"12.2.1"` | 해당 버전 |
| `"^11.0"` | 11.0 이상 12 미만 |
| `">=11, <13"` | 범위 |
| `"*"` | 모든 버전 |

`stoke add`에 버전을 생략하면 선택한 정확한 버전을 기록합니다. 버전 조건을 지정하면 조건을 그대로 기록합니다.

### 의존성과 충돌

라이브러리의 의존성은 자동으로 추가됩니다. `spdlog`를 추가하면 호환되는 `fmt`도 내려받습니다.

모든 조건을 만족하는 버전이 없으면 오류를 출력합니다.

```
Error: Version conflict: spdlog 1.15.3 needs fmt ^11.0.0, but fmt 12.2.1 is selected
```

충돌을 해결하려면 상대 라이브러리의 버전 조건을 넓힙니다. 위 예시에서는 `stoke add spdlog@^1`을 실행한 뒤 `fmt` 버전을 올립니다.

### 저장 위치

내려받은 소스와 컴파일 결과는 `~/.stoke`에 저장되며 모든 프로젝트가 공유합니다. 저장 위치를 바꾸려면 환경 변수 `STOKE_HOME`을 설정합니다.

`stoke.lock`에는 버전과 SHA-256이 기록됩니다. 내려받은 파일의 해시가 다르면 빌드가 중단됩니다.

## 테스트

C++ 프로젝트는 stoke에 포함된 [doctest](https://github.com/doctest/doctest)를 사용합니다.

`stoke.toml`의 타겟에 테스트 파일을 지정합니다.

```toml
test_sources = ["tests/*.cpp"]
```

`tests/math_test.cpp`:

```cpp
#include <doctest.h>

TEST_CASE("더하기") {
    CHECK(1 + 1 == 2);
}
```

```bash
stoke test
```

`main()`이 있는 파일은 테스트 프로그램에서 제외됩니다. 테스트 대상 코드는 `main()`이 없는 파일에 작성합니다.

C 프로젝트에는 내장 테스트 도구가 없습니다.

## stoke.toml

```toml
[project]
name = "myapp"
version = "0.1.0"
lock_mode = "commit"          # "commit" 또는 "local"
jobs = 8                      # 동시에 컴파일할 개수 (생략하면 CPU 코어 수)
ide = "vscode"                # "vscode" 또는 "none"

[targets.myapp]
language = "cpp"              # "c" 또는 "cpp"
cpp_standard = "c++20"        # C는 c_standard = "c17"
sources = ["src/**/*.cpp", "!src/experimental/*.cpp"]
include_dirs = ["include"]
test_sources = ["tests/*.cpp"]
pre_build = ["echo 빌드 시작"]
post_build = ["echo 빌드 끝"]

[dependencies]
spdlog = "1.17.0"

[profiles.asan]
compile_flags = ["-O1", "-g", "-fsanitize=address"]
defines = ["USE_ASAN"]
compiler = "clang"
```

- `sources`에서 `!`로 시작하는 패턴은 제외됩니다.
- `test_sources`의 파일은 프로그램 빌드에서 제외됩니다.
- 사용자 정의 프로파일은 `stoke build --profile asan` 형식으로 지정합니다.
- `compile_flags`는 컴파일 단계에만 적용됩니다. `-fsanitize`처럼 링크에도 필요한 옵션을 지정하면 링크에 실패할 수 있습니다.
- **`pre_build`, `post_build`는 작성한 그대로 셸에서 실행됩니다.** 신뢰할 수 없는 프로젝트는 빌드 전에 확인합니다.

## 여러 프로젝트를 함께 관리하기

```bash
mkdir mono && cd mono
stoke init --workspace        # 워크스페이스 루트 생성
stoke new server              # server 프로젝트 추가
stoke new tool -l c -V c17    # C 프로젝트 추가
stoke build --all
stoke test --all              # 모든 프로젝트에 test_sources 필요
```

라이브러리는 각 프로젝트 폴더에서 `stoke add`로 추가합니다.

## 컴파일러

기본 컴파일러는 GCC입니다. Clang 또는 MSVC는 프로파일의 `compiler`로 지정합니다.

```bash
stoke cpp list                # 감지된 C++ 컴파일러
stoke c list                  # 감지된 C 컴파일러
stoke doctor                  # 컴파일러와 프로젝트 설정 점검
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

## CMake, Meson 프로젝트

`CMakeLists.txt` 또는 `meson.build`가 있는 프로젝트를 stoke 명령어로 빌드합니다.

```toml
[targets.myapp]
language = "cpp"
build_system = "cmake"        # 또는 "meson"
source_dir = "."
```

`stoke build`, `stoke run`, `stoke test`를 사용합니다. `stoke test`는 `ctest` 또는 `meson test`를 실행합니다.

`stoke run`을 사용하려면 타겟과 같은 이름의 실행 파일이 생성되어야 합니다. `[dependencies]`는 지원하지 않습니다.

## 빌드 캐시 공유

컴파일 결과를 여러 PC와 CI에서 공유합니다.

```bash
# 공유 폴더
export STOKE_REMOTE_CACHE_DIR=/mnt/share/stoke-cache

# 또는 HTTP 서버
stoke cache-server --host 0.0.0.0 --user ci --password <비밀번호>
export STOKE_REMOTE_CACHE_URL=http://<서버주소>:8080
export STOKE_REMOTE_CACHE_USER=ci
export STOKE_REMOTE_CACHE_PASSWORD=<비밀번호>
```

외부에 공개할 때는 `--user`와 `--password`를 지정합니다. 신뢰할 수 없는 네트워크에서는 `--cert`와 `--key`로 HTTPS를 사용합니다.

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
| `'add' isn't a valid <command>` | 이전 버전이 실행된 것입니다. `add`는 4.1.0 이상에서 지원합니다. Windows에서는 `where.exe stoke`로 실행 파일 위치를 확인합니다. |
| `No cpp compiler (gcc) detected` | GCC를 설치하고 `PATH`에 추가합니다. |
| `Version conflict` | 해결 방법은 [의존성과 충돌](#의존성과-충돌)에 있습니다. |
| `Checksum ... differs from stoke.lock` | 레시피의 파일이 변경된 것입니다. 의도한 변경이면 lock 파일을 삭제하고 다시 빌드합니다. |
| 빌드 결과가 올바르지 않음 | `stoke build --force` 또는 `stoke clean`을 실행합니다. |

문제가 해결되지 않으면 `stoke doctor`를 실행합니다. 출력을 첨부해 [이슈](https://github.com/dvdsvds/stoke/issues)를 등록합니다.
