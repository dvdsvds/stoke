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

CMake 프로젝트를 생성하고, 명령어 하나로 라이브러리를 추가해 설치된 컴파일러로 빌드합니다. include와 링크 경로는 설정하지 않아도 됩니다.

```bash
stoke init myapp      # C++20 프로젝트 생성
cd myapp
stoke add spdlog      # 버전을 골라 GitHub에서 추가
stoke build
stoke run
```

> **초기 단계입니다.** stoke는 CMake 프로젝트를 빌드합니다. 라이브러리는 GitHub 저장소에서 바로 가져옵니다. 문서는 [문서 사이트](https://dvdsvds.github.io/stoke/ko/)에 있습니다.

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

[CMake](https://cmake.org/download/) 3.20 이상과 C/C++ 컴파일러(GCC, Clang, MSVC 중 하나)가 필요합니다. 라이브러리를 추가하려면 git도 필요합니다.

### 다운로드 검증 (선택)

모든 릴리스 파일은 GitHub Actions가 빌드하며 [빌드 증명(provenance attestation)](https://docs.github.com/en/actions/security-guides/using-artifact-attestations-to-establish-provenance-for-builds)이 붙어 있습니다. [GitHub CLI](https://cli.github.com)로 검증하려면 다음 명령어를 실행합니다.

```bash
gh attestation verify stoke-1.0.0-linux-x86_64.tar.gz --owner dvdsvds
```

### 소스에서 설치

Python 3.11 이상이 필요합니다.

```bash
git clone https://github.com/dvdsvds/stoke.git
cd stoke
pip install -e .
```

## 프로젝트

`stoke init [name] [standard]`는 프로젝트를 생성합니다. 표준은 `20`, `c++23`, `c17` 형식으로 지정합니다. 인자 없이 실행하면 위치(기본값은 현재 폴더)와 프로젝트 이름을 입력받아 그 위치에 프로젝트 이름의 폴더를 생성합니다. 이름 없이 옵션만 지정하면 현재 폴더를 초기화합니다.

```
myapp/
  CMakeLists.txt
  include/
  src/
  tests/
```

일반 CMake 프로젝트이므로 IDE와 `cmake`에서도 빌드됩니다. 패키지를 사용하는 프로젝트는 `stoke`가 `PATH`에 있어야 합니다.

## 라이브러리

```bash
stoke add fmt                     # 태그 목록에서 선택
stoke add fmt@12.2.1              # 태그, 브랜치, 커밋 지정
stoke add owner/repo              # GitHub 저장소 직접 지정
stoke add gabime/spdlog@v1.17.0 -D SPDLOG_FMT_EXTERNAL=ON   # CMake 옵션 전달
stoke remove spdlog
```

```cmake
stoke_add_package(fmtlib/fmt 12.2.1)
stoke_add_package(gabime/spdlog v1.17.0 OPTIONS SPDLOG_FMT_EXTERNAL=ON)
```

- 짧은 이름은 [`packages/packages.toml`](../packages/packages.toml)에 있습니다. `CMakeLists.txt`가 있는 GitHub 저장소는 `owner/repo`로 추가할 수 있습니다. 패키지는 해당 줄 뒤에 선언한 모든 타겟에 링크됩니다.
- 링크할 타겟을 stoke가 고르지 못하면 `--target <이름>`으로 지정합니다.
- **의존성:** 라이브러리의 `CMakeLists.txt`에 `stoke_add_package()`가 있으면 함께 내려받습니다. 라이브러리가 `find_package()`로 다른 라이브러리를 요구하면 `stoke add`가 함께 추가합니다. 저장소는 `packages.toml`에서 찾고, 없으면 한 번 물어봅니다.
- `stoke.lock`에는 태그와 커밋 해시가 기록됩니다. 태그가 옮겨져도 같은 커밋을 사용합니다.
- 내려받은 코드는 빌드할 때 실행됩니다. 신뢰할 수 있는 저장소만 추가합니다.

## 명령어

| 명령어 | 기능 |
| --- | --- |
| `stoke init` | 프로젝트 생성 |
| `stoke add` / `stoke remove` | 라이브러리 관리 |
| `stoke check` / `stoke update` | 라이브러리의 새 버전 확인과 적용 |
| `stoke build` / `stoke run` / `stoke test` | CMake configure와 빌드, 실행, ctest 테스트 |
| `stoke clean` | 빌드 폴더 삭제 |
| `stoke change packages project\|global` | 라이브러리 소스를 이 프로젝트에 둘지 `~/.stoke`에서 공유할지 선택 |
| `stoke watch` | 코드가 바뀔 때마다 빌드 후 실행 |
| `stoke install cpp` | 프로젝트 전용 GCC 설치 (Windows 다운로드만 지원) |
| `stoke self-update` | stoke 업데이트 |

전체 목록을 확인하려면 `stoke --help`를 실행합니다.

표준, 컴파일 옵션, 타겟은 `CMakeLists.txt`에서 설정합니다. `--release`와 `--profile <type>`은 CMake 빌드 타입을 선택합니다. `CC`, `CXX`, `CMAKE_GENERATOR` 환경 변수를 따릅니다. Windows에서는 GCC가 있으면 GCC를 선택합니다.

## 라이선스

MIT
