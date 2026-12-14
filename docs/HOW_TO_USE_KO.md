# stoke 사용 설명서

[← README](README_ko.md)

stoke 4.1.0 기준입니다. C/C++ 프로젝트를 만들고, 라이브러리를 추가하고, 빌드하는 방법을 설명합니다.

- [준비](#준비)
- [처음부터 따라 하기](#처음부터-따라-하기)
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

1. [Releases](https://github.com/dvdsvds/stoke/releases/latest)에서 stoke를 설치합니다. 설치 방법은 [README](README_ko.md#설치)를 참고하세요.
2. C/C++ 컴파일러(gcc, clang, MSVC 중 하나)를 설치합니다.
3. 새 터미널에서 확인합니다.

```bash
stoke --version
```

## 처음부터 따라 하기

```bash
stoke init hello
cd hello
stoke add fmt
```

`src/main.cpp`를 다음과 같이 고칩니다.

```cpp
#include <fmt/core.h>

int main() {
    fmt::print("안녕하세요 {}\n", 42);
}
```

```bash
stoke build
stoke run
```

## 프로젝트 만들기

```bash
stoke init                    # 대화형. 언어, 표준, lock, IDE를 물어봄
stoke init myapp              # myapp 폴더를 만들고 C++20 프로젝트 생성
stoke init myapp 23           # C++23
stoke init mylib c17          # C17
```

| 옵션 | 설명 |
| --- | --- |
| `-l c`, `-l cpp` | 언어 지정 (기본 cpp, 표준이 `c17`처럼 시작하면 c) |
| `--lock-mode commit` | `stoke.lock`을 프로젝트에 두고 git에 커밋 (기본) |
| `--lock-mode local` | `.stoke/` 안에 두고 각자 관리 |
| `--yes` | 이미 있는 `stoke.toml`을 묻지 않고 덮어씀 |

## 빌드와 실행

```bash
stoke build                   # debug 빌드 (-O0 -g)
stoke build --release         # release 빌드 (-O2)
stoke build --force           # 캐시를 무시하고 전부 다시 컴파일
stoke build -v                # 자세한 출력
stoke run                     # 실행
stoke run --release           # release 빌드 실행
stoke clean                   # 빌드 결과 삭제
stoke clean --all             # 빌드 결과와 lock 파일 삭제
```

바뀐 파일과, 바뀐 헤더를 쓰는 파일만 다시 컴파일합니다.

파일이 바뀔 때마다 자동으로 하려면:

```bash
stoke watch                   # 다시 빌드
stoke hot-reload              # 다시 빌드하고 프로그램 재시작
```

## 라이브러리

```bash
stoke add spdlog              # 가장 새 버전
stoke add spdlog@1.15.3       # 특정 버전
stoke add fmt@^11             # 11.x 중 호환되는 버전
stoke remove spdlog
```

지금 사용할 수 있는 라이브러리는 [`packages/`](../packages/) 폴더에 있는 `fmt`, `spdlog`입니다.

### 버전 조건

`stoke.toml`의 `[dependencies]`에 직접 적을 수도 있습니다.

| 표기 | 뜻 |
| --- | --- |
| `"12.2.1"` | 정확히 그 버전 |
| `"^11.0"` | 11.0 이상이면서 11.x |
| `">=11, <13"` | 범위 |
| `"*"` | 아무 버전 |

### 의존성과 충돌

라이브러리가 필요로 하는 다른 라이브러리는 자동으로 추가됩니다. 예를 들어 `spdlog`를 추가하면 맞는 버전의 `fmt`도 함께 받습니다.

조건을 모두 만족하는 버전이 없으면 멈추고 이유를 알려줍니다.

```
Error: Version conflict: spdlog 1.15.3 needs fmt ^11.0.0, but fmt 12.2.1 is selected
```

`stoke add`는 버전을 정확하게 적어 두므로, 이럴 때는 상대 라이브러리의 조건도 함께 풀어야 합니다. 위의 경우 `stoke add spdlog@^1`로 spdlog 조건을 넓힌 뒤 `fmt`를 올립니다.

### 저장 위치

받은 소스와 컴파일 결과는 `~/.stoke`에 저장되고 모든 프로젝트가 함께 씁니다. 다른 곳에 두려면 `STOKE_HOME` 환경변수를 지정합니다. `stoke.lock`에는 사용한 버전과 SHA-256이 남고, 받은 파일의 해시가 다르면 빌드를 중단합니다.

## 테스트

C++ 프로젝트는 [doctest](https://github.com/doctest/doctest)가 내장되어 있습니다.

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

`main()`이 있는 파일은 테스트 프로그램에 넣지 않으므로, 테스트할 코드는 `main()`이 없는 파일에 두세요. C 프로젝트에는 내장 테스트 도구가 없습니다.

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

- `sources`에서 `!`로 시작하는 패턴은 제외합니다. `test_sources`에 해당하는 파일은 자동으로 빠집니다.
- 직접 만든 프로파일은 `stoke build --profile asan`처럼 씁니다.
- `compile_flags`는 컴파일 단계에만 적용됩니다. 링크에도 필요한 옵션(예: `-fsanitize`)은 링크가 실패할 수 있습니다.
- **`pre_build`, `post_build`는 적힌 그대로 셸에서 실행됩니다.** 남의 프로젝트는 빌드 전에 확인하세요.

## 여러 프로젝트를 함께 관리하기

```bash
mkdir mono && cd mono
stoke init --workspace        # 워크스페이스 루트 생성
stoke new server              # server 프로젝트 추가
stoke new tool -l c -V c17    # C 프로젝트 추가
stoke build --all
stoke test --all              # 모든 프로젝트에 test_sources가 있어야 성공
```

`stoke add`는 각 프로젝트 폴더 안에서 실행합니다.

## 컴파일러

기본은 gcc입니다. clang이나 MSVC는 프로파일의 `compiler`로 지정합니다.

```bash
stoke cpp list                # 감지된 C++ 컴파일러
stoke c list                  # 감지된 C 컴파일러
stoke doctor                  # 컴파일러와 프로젝트 설정 점검
```

프로젝트 전용 gcc를 설치할 수도 있습니다. 지금은 Windows용만 받을 수 있습니다.

```bash
stoke install cpp --list
stoke install cpp --version=15.2.0
stoke uninstall cpp --version=15.2.0
```

설치한 gcc를 터미널에서 쓰려면:

```bash
stoke exec -- g++ --version                       # 한 번만 실행
eval "$(stoke env)"                               # bash, zsh: 현재 셸에 적용
stoke env | Out-String | Invoke-Expression        # PowerShell: 현재 셸에 적용
```

## CMake, Meson 프로젝트

이미 `CMakeLists.txt`나 `meson.build`가 있으면 빌드를 맡길 수 있습니다.

```toml
[targets.myapp]
language = "cpp"
build_system = "cmake"        # 또는 "meson"
source_dir = "."
```

`stoke build`, `stoke run`, `stoke test`(ctest 또는 meson test)를 그대로 씁니다. 타겟 이름과 같은 이름의 실행 파일이 만들어져야 `run`이 됩니다. 이 방식에서는 아직 `[dependencies]`를 쓸 수 없습니다.

## 빌드 캐시 공유

컴파일 결과를 여러 PC나 CI에서 함께 쓸 수 있습니다.

```bash
# 공유 폴더
export STOKE_REMOTE_CACHE_DIR=/mnt/share/stoke-cache

# 또는 HTTP 서버
stoke cache-server --host 0.0.0.0 --user ci --password <비밀번호>
export STOKE_REMOTE_CACHE_URL=http://<서버주소>:8080
export STOKE_REMOTE_CACHE_USER=ci
export STOKE_REMOTE_CACHE_PASSWORD=<비밀번호>
```

다른 PC에 공개할 때는 `--user`, `--password`를 지정하고, 믿을 수 없는 네트워크에서는 `--cert`, `--key`로 HTTPS를 쓰세요.

## 업데이트

새 버전이 있으면 명령이 끝난 뒤 하루에 한 번 알려줍니다.

```bash
stoke self-update --check     # 확인만
stoke self-update             # 업데이트
```

알림을 끄려면 `STOKE_NO_UPDATE_CHECK=1`을 지정합니다.

명령어 자동완성은 `stoke completions bash`(또는 `zsh`, `fish`)의 출력을 셸 설정에 넣으면 됩니다.

## 문제 해결

| 증상 | 확인할 것 |
| --- | --- |
| `'add' isn't a valid <command>` | 예전 버전이 실행되고 있습니다. `stoke --version`이 4.1.0 이상인지 확인하고, Windows는 `where.exe stoke`로 어느 파일이 실행되는지 보세요. |
| `No cpp compiler (gcc) detected` | 컴파일러를 설치하고 `PATH`에 등록했는지 확인하세요. |
| `Version conflict` | [의존성과 충돌](#의존성과-충돌)을 참고하세요. |
| `Checksum ... differs from stoke.lock` | 레시피의 파일이 바뀌었습니다. 의도한 변경이면 lock 파일을 지우고 다시 빌드하세요. |
| 빌드 결과가 이상함 | `stoke build --force` 또는 `stoke clean` |

원인을 모르겠으면 `stoke doctor`를 실행하고, [이슈](https://github.com/dvdsvds/stoke/issues)에 출력과 함께 남겨 주세요.
