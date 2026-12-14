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

명령어 하나로 라이브러리를 추가하고 설치된 컴파일러로 빌드합니다. 빌드 스크립트와 include, 링크 경로는 설정하지 않아도 됩니다.

```bash
stoke init myapp      # C++20 프로젝트 생성
cd myapp
stoke add spdlog      # spdlog와 호환되는 fmt 다운로드
stoke build
stoke run
```

> **초기 단계입니다.** stoke는 4.0.0부터 C/C++ 전용입니다. 패키지 매니저(`stoke add`)는 4.1.0에서 추가됐으며, 지금 사용할 수 있는 라이브러리는 `fmt`와 `spdlog`입니다. 3.0.0까지의 릴리스는 다국어 버전입니다. 문서는 [문서 사이트](https://dvdsvds.github.io/stoke/ko/)에 있습니다.

사용법은 [사용 설명서](HOW_TO_USE_KO.md)에 있습니다.

## 설치

### Windows
[최신 릴리스](https://github.com/dvdsvds/stoke/releases/latest)에서 설치 파일을 내려받아 실행합니다. 설치 중 **stoke를 PATH 환경 변수에 추가**를 선택합니다.

배포 파일에 Python이 포함되어 있으므로 Python은 따로 설치하지 않아도 됩니다.

### macOS / Linux
[최신 릴리스](https://github.com/dvdsvds/stoke/releases/latest)에서 `stoke-X.Y.Z-macos-<arch>.tar.gz` 또는 `stoke-X.Y.Z-linux-<arch>.tar.gz`를 내려받습니다. 다음 명령어를 실행합니다.

```bash
mkdir -p ~/.local/share
tar xzf stoke-*.tar.gz -C ~/.local/share
echo 'export PATH="$HOME/.local/share/stoke:$PATH"' >> ~/.bashrc   # zsh는 ~/.zshrc
```

새 터미널에서 `stoke --version`을 실행해 설치를 확인합니다.

실행 파일에는 코드 서명이 없습니다. macOS의 Gatekeeper가 실행을 차단하면 `stoke` 파일을 Ctrl+클릭하고 "열기"를 선택합니다.

C/C++ 컴파일러(GCC, Clang, MSVC 중 하나)가 필요합니다.

### 다운로드 검증 (선택)

모든 릴리스 파일은 GitHub Actions가 빌드하며 [빌드 증명(provenance attestation)](https://docs.github.com/en/actions/security-guides/using-artifact-attestations-to-establish-provenance-for-builds)이 붙어 있습니다. [GitHub CLI](https://cli.github.com)로 검증하려면 다음 명령어를 실행합니다.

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

`stoke init [name] [standard]`는 프로젝트를 생성합니다. 표준은 `20`, `c++23`, `c17` 형식으로 지정합니다. 인자 없이 실행하면 대화형으로 입력받습니다.

## 라이브러리

```bash
stoke add fmt           # 다른 라이브러리와 호환되는 최신 버전
stoke add fmt@11.2.0    # 특정 버전
stoke add fmt@^11       # 11.x 버전
stoke remove fmt
```

- `stoke add`는 `stoke.toml`의 `[dependencies]`에 선택한 정확한 버전을 기록합니다. 버전 조건(`"^1.2"`, `">=1.2, <2"`, `"*"`)을 지정하면 조건을 그대로 기록합니다.
- 라이브러리의 의존성은 자동으로 추가됩니다. 라이브러리마다 모든 조건을 만족하는 버전 하나를 선택합니다. 해당 버전이 없으면 충돌 원인을 출력합니다.
- `stoke add`는 소스를 내려받고 SHA-256을 확인합니다. 다음 빌드에서 현재 컴파일러와 옵션으로 컴파일합니다. 결과는 `~/.stoke`(또는 `STOKE_HOME`)에 저장되며 프로젝트가 공유합니다.
- `stoke.lock`에는 버전과 해시가 기록됩니다. 이후 빌드는 같은 버전을 사용합니다.

레시피는 [`packages/`](../packages/)에 라이브러리별 TOML 파일로 있습니다. 새 라이브러리를 제안하려면 `python scripts/recipes.py new <owner>/<repo>`로 초안을 생성합니다. 초안을 작성한 뒤 pull request를 생성합니다.

C 타겟과 `build_system = "cmake"` / `"meson"` 타겟은 라이브러리를 지원하지 않습니다.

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

| 명령어 | 기능 |
| --- | --- |
| `stoke init` / `stoke new` | 프로젝트 생성, 워크스페이스에 추가 |
| `stoke add` / `stoke remove` | 라이브러리 관리 |
| `stoke build` / `stoke run` / `stoke test` | 빌드, 실행, 테스트 |
| `stoke watch` / `stoke hot-reload` | 파일 변경 시 빌드 또는 재시작 |
| `stoke install cpp` | 프로젝트 전용 GCC 설치 (Windows 다운로드만 지원) |
| `stoke doctor` | 컴파일러와 프로젝트 설정 점검 |
| `stoke self-update` | stoke 업데이트 |

전체 목록을 확인하려면 `stoke --help`를 실행합니다.

## 기능

- 헤더 의존성을 추적하는 병렬 증분 빌드
- gcc, clang, MSVC 지원 (프로파일에서 지정하지 않으면 gcc)
- debug, release, 사용자 정의 빌드 프로파일
- `build_system = "cmake"` / `"meson"`으로 기존 CMake, Meson 프로젝트 빌드
- 내장 [doctest](https://github.com/doctest/doctest)(C++), ctest, meson test
- 빌드 캐시. 폴더(`STOKE_REMOTE_CACHE_DIR`)나 HTTP(`STOKE_REMOTE_CACHE_URL`, `stoke cache-server` 참고)로 공유 가능
- VSCode 설정과 `compile_commands.json` 생성
- 워크스페이스, `pre_build` / `post_build` 훅

**보안 주의:** `pre_build`와 `post_build`는 `stoke.toml`에 작성한 그대로 셸에서 실행됩니다. 신뢰할 수 없는 프로젝트는 빌드 전에 확인합니다.

## 라이선스

MIT
