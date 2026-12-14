<p align="center">
  <img src="images/logo.png" alt="stoke" width="400">
</p>

<h2 align="center">C/C++ 패키지 매니저 겸 빌드 도구</h2>

<p align="center">
  <a href="https://github.com/dvdsvds/stoke/releases/latest"><img src="https://img.shields.io/github/v/release/dvdsvds/stoke" alt="최신 릴리스"></a>
  <a href="https://github.com/dvdsvds/stoke/actions/workflows/release.yml"><img src="https://img.shields.io/github/actions/workflow/status/dvdsvds/stoke/release.yml?label=build" alt="빌드 상태"></a>
  <a href="https://github.com/dvdsvds/stoke/blob/main/LICENSE"><img src="https://img.shields.io/github/license/dvdsvds/stoke" alt="라이선스"></a>
</p>

<p align="center"><a href="../README.md">English</a> · <b>한국어</b></p>

명령 하나로 라이브러리를 추가하고, 이미 설치된 컴파일러로 빌드합니다. 빌드 스크립트를 짜거나 include, 링크 경로를 맞출 필요가 없습니다.

```bash
stoke init myapp      # C++20 새 프로젝트
cd myapp
stoke add spdlog      # spdlog와 필요한 버전의 fmt를 함께 받음
stoke build
stoke run
```

> **초기 단계입니다.** stoke는 4.0.0부터 C/C++ 전용입니다. 패키지 매니저(`stoke add`)는 4.1.0에서 추가됐으며, 지금 사용할 수 있는 라이브러리는 `fmt`와 `spdlog`입니다. 3.0.0까지의 릴리스는 이전의 다국어 버전이고, [문서 사이트](https://dvdsvds.github.io/stoke/)는 아직 그 버전 기준입니다.

자세한 사용법은 [사용 설명서](HOW_TO_USE_KO.md)를 참고하세요.

## 설치

### Windows
[Releases](https://github.com/dvdsvds/stoke/releases/latest)에서 설치 파일을 받습니다. Python이 포함되어 있어 따로 설치할 것이 없습니다.

### macOS / Linux
[Releases](https://github.com/dvdsvds/stoke/releases/latest)에서 `stoke-X.Y.Z-macos-<arch>.tar.gz` 또는 `stoke-X.Y.Z-linux-<arch>.tar.gz`를 받아 고정된 위치에 압축을 풀고 `PATH`에 영구 등록합니다. Python이 포함되어 있습니다.

```bash
mkdir -p ~/.local/share
tar xzf stoke-*.tar.gz -C ~/.local/share
echo 'export PATH="$HOME/.local/share/stoke:$PATH"' >> ~/.bashrc   # zsh는 ~/.zshrc
```

새 터미널을 열거나 `source ~/.bashrc`를 실행한 뒤 `stoke --version`이 나오면 성공입니다. 실행 파일은 서명되어 있지 않아서 macOS는 처음 실행할 때 Gatekeeper가 막습니다. `stoke` 실행 파일을 우클릭(또는 Ctrl+클릭)해 "열기"로 한 번 허용하면 됩니다.

C/C++ 컴파일러(gcc, clang, MSVC 중 하나)는 있어야 합니다.

### 다운로드 검증 (선택)

모든 릴리스 파일은 GitHub Actions가 빌드하며 [빌드 증명(provenance attestation)](https://docs.github.com/en/actions/security-guides/using-artifact-attestations-to-establish-provenance-for-builds)이 붙어 있습니다. [GitHub CLI](https://cli.github.com)로 확인할 수 있습니다.

```bash
gh attestation verify stoke-4.0.1-linux-x86_64.tar.gz --owner dvdsvds
```

### 소스에서 설치

Python 3.11 이상이 필요합니다.

```bash
git clone https://github.com/dvdsvds/stoke.git
cd stoke
pip install -e .
```

## 프로젝트

`stoke init [name] [standard]`로 프로젝트를 만듭니다. 표준은 `20`, `c++23`, `c17`처럼 적습니다. 이름을 생략하면 현재 폴더를 초기화하고, 인자 없이 실행하면 대화형으로 물어봅니다.

## 라이브러리

```bash
stoke add fmt           # 다른 의존성과 맞는 가장 새 버전
stoke add fmt@11.2.0    # 특정 버전
stoke add fmt@^11       # 호환되는 11.x
stoke remove fmt
```

- `stoke add`는 버전을 `stoke.toml`의 `[dependencies]`에 기록합니다. `"1.2.3"`(정확히), `"^1.2"`, `">=1.2, <2"`, `"*"` 형식을 씁니다.
- 라이브러리의 의존성은 자동으로 추가됩니다. 모든 조건을 만족하는 버전을 패키지마다 하나씩 고르고, 그런 조합이 없으면 충돌 원인을 알려줍니다.
- 다음 빌드에서 소스를 받아 SHA-256을 확인하고, 현재 컴파일러와 옵션으로 컴파일합니다. 결과는 프로젝트끼리 재사용합니다(`~/.stoke`, 또는 `STOKE_HOME`).
- `stoke.lock`에 버전과 해시가 남고, 이후 빌드는 그 버전을 계속 씁니다.

레시피는 [`packages/`](../packages/)에 라이브러리마다 TOML 파일 하나씩 있습니다. 새 라이브러리를 제안하려면 `python scripts/recipes.py new <owner>/<repo>`로 초안을 만들어 채운 뒤 PR을 올려 주세요.

아직 지원하지 않는 것: C 타겟의 패키지 사용, `build_system = "cmake"` / `"meson"`.

## 설정

```toml
[project]
name = "myapp"
version = "0.1.0"
lock_mode = "commit"          # 프로젝트 루트에 stoke.lock

[targets.myapp]
language = "cpp"              # "c" 또는 "cpp"
cpp_standard = "c++20"
sources = ["src/**/*.cpp"]    # "!패턴"은 제외
include_dirs = ["include"]
test_sources = ["tests/*.cpp"]

[dependencies]
spdlog = "1.17.0"

[profiles.asan]
compile_flags = ["-O1", "-g"]
compiler = "clang"            # "gcc"(기본), "clang", "msvc"
```

## 명령어

| 명령어 | 하는 일 |
| --- | --- |
| `stoke init` / `stoke new` | 프로젝트 생성, 워크스페이스에 추가 |
| `stoke add` / `stoke remove` | 라이브러리 관리 |
| `stoke build` / `stoke run` / `stoke test` | 빌드, 실행, 테스트 |
| `stoke watch` / `stoke hot-reload` | 파일이 바뀌면 다시 빌드 또는 재시작 |
| `stoke install cpp` | 프로젝트 전용 gcc 설치 (지금은 Windows 다운로드만) |
| `stoke doctor` | 컴파일러와 프로젝트 설정 점검 |
| `stoke self-update` | stoke 업데이트 |

전체 목록은 `stoke --help`로 확인합니다.

## 기능

- 헤더 의존성을 추적하는 병렬 증분 빌드
- gcc, clang, MSVC 지원 (프로파일에서 지정하지 않으면 gcc)
- debug, release, 사용자 정의 빌드 프로파일
- `build_system = "cmake"` / `"meson"`으로 기존 CMake, Meson 프로젝트 빌드
- 내장 [doctest](https://github.com/doctest/doctest)(C++), ctest, meson test
- 빌드 캐시. 폴더(`STOKE_REMOTE_CACHE_DIR`)나 HTTP(`STOKE_REMOTE_CACHE_URL`, `stoke cache-server` 참고)로 공유 가능
- VSCode 설정과 `compile_commands.json` 생성
- 워크스페이스, `pre_build` / `post_build` 훅

**보안 주의:** `pre_build`와 `post_build`는 `stoke.toml`에 적힌 그대로 셸에서 실행됩니다. 신뢰할 수 없는 프로젝트는 빌드 전에 확인하세요.

## 라이선스

MIT
