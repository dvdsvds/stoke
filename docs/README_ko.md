# stoke

C/C++ 패키지 매니저 겸 빌드 도구
[← 메인 README (English)](../README.md)

C/C++ 개발자가 프로젝트 설정이 아니라 개발에 집중할 수 있게 하는 것이 목표.

> **개발 중.** `main`은 이제 C/C++ 전용. 라이브러리 설치 기능은 stoke 자체 패키지 매니저로 새로 만드는 중이라 **아직 사용할 수 없음**. 3.0.0까지의 릴리스는 이전의 다국어 버전이며, [문서 사이트](https://dvdsvds.github.io/stoke/)도 그 버전 기준.

## 설치

### Windows
[Releases](https://github.com/dvdsvds/stoke/releases/latest)에서 인스톨러 다운로드. Python 포함되어 있어 별도 설치 필요 없음.

### macOS / Linux
[Releases](https://github.com/dvdsvds/stoke/releases/latest)에서 `stoke-X.Y.Z-macos-<arch>.tar.gz` 또는 `stoke-X.Y.Z-linux-<arch>.tar.gz` 다운로드 후 고정된 위치에 압축 풀고 `PATH`에 영구 등록. Python 포함되어 있어 별도 설치 필요 없음.
```bash
mkdir -p ~/.local/share
tar xzf stoke-*.tar.gz -C ~/.local/share
echo 'export PATH="$HOME/.local/share/stoke:$PATH"' >> ~/.bashrc   # zsh는 ~/.zshrc
```
새 터미널을 열거나 `source ~/.bashrc` 후 `stoke --version`이 되면 성공. `export PATH=...`만 따로 입력하면 현재 셸 세션에서만 유지됨.
서명이 안 돼 있어서 macOS는 처음 실행 시 Gatekeeper가 막음 — `stoke` 실행 파일을 우클릭 → "열기"로 한 번만 허용하면 됨.

### 다운로드 검증 (선택)

모든 릴리스 파일(Windows 인스톨러, macOS/Linux tarball)은 GitHub Actions가 빌드하고 [빌드 증명(provenance attestation)](https://docs.github.com/en/actions/security-guides/using-artifact-attestations-to-establish-provenance-for-builds)이 붙어있어서, 이 저장소의 소스코드를 이 저장소의 릴리스 워크플로우가 실제로 빌드한 게 맞는지(중간에 변조 안 됐는지) 확인 가능함. [GitHub CLI](https://cli.github.com)로 검증:
```bash
gh attestation verify stoke-4.0.0-linux-x86_64.tar.gz --owner dvdsvds
```

### 소스에서 설치

Python 3.11 이상 필요.

```bash
git clone https://github.com/dvdsvds/stoke.git
cd stoke
pip install -e .
```

## 빠른 시작

```bash
stoke init myapp        # 기본 C++20
cd myapp
stoke build
stoke run
```

`stoke init [name] [standard]` — 표준은 `20`, `c++23`, `c17` 형태. 이름을 생략하면 현재 폴더를 초기화하고, 인자 없이 실행하면 대화형으로 물어봄.

설정 파일 형식과 기능 목록은 [메인 README](../README.md) 참고.
