"""stoke install --language=X --version=Y 명령어."""
import sys
import urllib.request
import tempfile
import zipfile
import tarfile
import shutil
from pathlib import Path
from stoke.install_versions import fetch_versions, find_version, get_platform_key
from stoke.http_utils import basic_auth_headers
from stoke.cmake import remove_tree
from stoke.project import find_root

# c/cpp 둘 다 같은 gcc 툴체인(MinGW-w64)을 받음
SUPPORTED_LANGUAGES = ("c", "cpp")

def _toolchains_dir(project_root: Path) -> Path:
    """언어 툴체인 설치 폴더 반환 (프로젝트 로컬 .stoke/toolchains, 전역 캐시 없음)."""
    return project_root / ".stoke" / "toolchains"

def _find_project_root() -> Path:
    """CMake 프로젝트를 현재 디렉토리부터 상위로 탐색해서 프로젝트 루트 반환."""
    try:
        return find_root()
    except FileNotFoundError:
        print("Error: no CMake project in this directory or any parent.", file=sys.stderr)
        print("stoke install downloads languages into the current project's .stoke/ folder —", file=sys.stderr)
        print("run it from inside a project created with 'stoke init'.", file=sys.stderr)
        sys.exit(1)

def cmd_install_language(language: str, version: str, base_url: str | None = None):
    """stoke install --language=X --version=Y -- .stoke/toolchains/ 안에 설치, PATH는 안 건드림."""
    # 지원 언어 및 환경 확인
    if language not in SUPPORTED_LANGUAGES:
        print(f"Error: unsupported language '{language}'", file=sys.stderr)
        print(f"Supported: {', '.join(SUPPORTED_LANGUAGES)}", file=sys.stderr)
        sys.exit(1)
    project_root = _find_project_root()

    api_language = "gcc"

    # 버전 목록 조회
    print(f"Fetching {api_language} versions...")
    try:
        versions_data = fetch_versions(api_language, base_url=base_url)
    except RuntimeError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

    # 요청 버전 찾기
    version_info = find_version(versions_data, version)
    if version_info is None:
        print(f"Error: version '{version}' not found for {language}", file=sys.stderr)
        print(f"Available versions:", file=sys.stderr)
        for v in versions_data.get("versions", []):
            print(f"  {v['version']}", file=sys.stderr)
        sys.exit(1)

    print(f"Found {language} {version_info['version']} (released {version_info.get('released', 'unknown')})")

    # 플랫폼 확인
    platform_key = get_platform_key()
    download_url = version_info.get("downloads", {}).get(platform_key)
    if not download_url:
        print(f"Error: no download available for {platform_key}", file=sys.stderr)
        print("Install gcc/g++ with your system package manager instead.", file=sys.stderr)
        sys.exit(1)

    # 다운로드
    print(f"Downloading from {download_url}...")
    try:
        installer_path = _download(download_url)
    except Exception as e:
        print(f"Error: download failed: {e}", file=sys.stderr)
        sys.exit(1)

    print(f"Downloaded to {installer_path}")

    # 설치 실행
    if sys.platform == "win32":
        _install_windows(installer_path, language, version_info["version"], project_root)
    else:
        _install_linux(installer_path, language, version_info["version"], project_root)


def _download(url: str) -> Path:
    """URL에서 파일 다운로드. 임시 파일 경로 반환 (필요하면 Basic Auth 헤더 붙임)."""
    filename = url.split("/")[-1]
    tmp_dir = Path(tempfile.gettempdir())
    dest = tmp_dir / filename

    from stoke.install_versions import get_version_api_credentials
    user, password = get_version_api_credentials()
    req = urllib.request.Request(url, headers=basic_auth_headers(user, password))

    with urllib.request.urlopen(req, timeout=30) as response:
        total = int(response.headers.get("Content-Length", 0))
        downloaded = 0
        with open(dest, "wb") as f:
            while True:
                chunk = response.read(8192)
                if not chunk:
                    break
                f.write(chunk)
                downloaded += len(chunk)
                if total > 0:
                    pct = downloaded * 100 // total
                    print(f"  {pct}% ({downloaded // 1024} KB / {total // 1024} KB)", end="\r")
        print()

    return dest

def _install_windows(installer_path: Path, language: str, version: str, project_root: Path):
    """MinGW 아카이브(.zip/.7z)를 .stoke/toolchains/ 안에 풀기. PATH는 안 건드림."""
    suffix = installer_path.suffix.lower()
    dest = _toolchains_dir(project_root) / f"gcc-{version}"

    if suffix == ".zip":
        _extract_zip(installer_path, dest)
    elif suffix == ".7z":
        _extract_7z(installer_path, dest)
    else:
        print(f"Error: unsupported installer format: {suffix}", file=sys.stderr)
        sys.exit(1)

    print(f"\n{language} {version} installed to: {dest}")
    _print_local_hint(dest)

def _check_safe_members(names: list[str], dest: Path) -> None:
    """압축 해제 전 각 엔트리가 dest 밖으로 안 나가는지 확인 (zip-slip/tar-slip 방어)."""
    dest_resolved = dest.resolve()
    for name in names:
        member_path = (dest / name).resolve()
        if not member_path.is_relative_to(dest_resolved):
            raise RuntimeError(f"Refusing to extract unsafe archive entry: {name}")

def _extract_zip(zip_path: Path, dest: Path) -> None:
    """.zip 파일을 dest에 압축 해제."""
    print(f"Extracting to {dest}...")
    dest.mkdir(parents=True, exist_ok=True)

    try:
        with zipfile.ZipFile(zip_path) as zf:
            _check_safe_members(zf.namelist(), dest)
            zf.extractall(dest)
    except zipfile.BadZipFile as e:
        print(f"Error: invalid zip file: {e}", file=sys.stderr)
        sys.exit(1)
    except RuntimeError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

def _extract_7z(archive_path: Path, dest: Path) -> None:
    """.7z 파일을 dest에 압축 해제. py7zr(순수 파이썬)을 써서 외부 7-Zip 설치가 필요 없음."""
    import py7zr

    print(f"Extracting to {dest}...")
    dest.mkdir(parents=True, exist_ok=True)

    try:
        with py7zr.SevenZipFile(archive_path, mode="r") as archive:
            _check_safe_members(archive.getnames(), dest)
            archive.extractall(path=dest)
    except py7zr.exceptions.Bad7zFile as e:
        print(f"Error: invalid 7z file: {e}", file=sys.stderr)
        sys.exit(1)
    except RuntimeError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

def _print_local_hint(dest: Path) -> None:
    print(f"No PATH changes needed - stoke build/run picks this up automatically")
    print(f"in a new build directory (run 'stoke build --force').")

def _install_linux(installer_path: Path, language: str, version: str, project_root: Path):
    """.tar.* 를 .stoke/toolchains/ 안에 풀기. PATH는 안 건드림."""
    dest = _toolchains_dir(project_root) / f"gcc-{version}"
    name = installer_path.name.lower()

    if not name.endswith((".tar.gz", ".tgz", ".tar.xz", ".tar.bz2", ".tar")):
        print(f"Error: unsupported installer format: {installer_path.suffix}", file=sys.stderr)
        sys.exit(1)

    _extract_tar(installer_path, dest)
    print(f"\n{language} {version} installed to: {dest}")
    _print_local_hint(dest)

def _extract_tar(tar_path: Path, dest: Path) -> None:
    """.tar.gz/.tar.xz/.tar.bz2 파일을 dest에 압축 해제 (실행 권한 비트 유지)."""
    print(f"Extracting to {dest}...")
    dest.mkdir(parents=True, exist_ok=True)

    try:
        with tarfile.open(tar_path) as tf:
            _check_safe_members(tf.getnames(), dest)
            tf.extractall(dest)
    except tarfile.TarError as e:
        print(f"Error: invalid tar archive: {e}", file=sys.stderr)
        sys.exit(1)
    except RuntimeError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

def cmd_list_language_versions(language: str, base_url: str | None = None):
    """stoke install --language=X --list [--base-url=<url>]"""
    if language not in SUPPORTED_LANGUAGES:
        print(f"Error: unsupported language '{language}'", file=sys.stderr)
        sys.exit(1)
    api_language = "gcc"

    print(f"Fetching {api_language} versions...")
    try:
        versions_data = fetch_versions(api_language, base_url=base_url)
    except RuntimeError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    print(f"\nAvailable {language} versions:")
    for v in versions_data.get("versions", []):
        released = v.get("released", "unknown")
        print(f"  {v['version']}  (released {released})")
    print()
    print(f"Install: stoke install {language} --version=<version>")

def cmd_uninstall_language(language: str, version: str = None):
    """stoke uninstall --language=X --version=Y"""
    if language not in SUPPORTED_LANGUAGES:
        print(f"Error: unsupported language '{language}'", file=sys.stderr)
        sys.exit(1)

    api_language = "gcc"

    project_root = _find_project_root()
    toolchains = _toolchains_dir(project_root)
    if not toolchains.exists():
        print(f"No stoke-installed toolchains found at: {toolchains}", file=sys.stderr)
        sys.exit(1)

    # 설치된 버전 찾기
    prefix = f"{api_language}-"
    installed = [d for d in toolchains.iterdir() if d.is_dir() and d.name.startswith(prefix)]

    if not installed:
        print(f"No stoke-installed {language} found.", file=sys.stderr)
        sys.exit(1)

    # 버전 지정 안 하면 목록 표시
    if version is None:
        print(f"Installed {language} versions:")
        for d in installed:
            v = d.name[len(prefix):]
            print(f"  {v}")
        print()
        print(f"Usage: stoke uninstall {language} --version=<version>")
        return

    # 특정 버전 삭제
    target_dir = toolchains / f"{api_language}-{version}"
    if not target_dir.exists():
        print(f"Error: {language} {version} not found in {toolchains}", file=sys.stderr)
        print(f"Installed versions:", file=sys.stderr)
        for d in installed:
            v = d.name[len(prefix):]
            print(f"  {v}", file=sys.stderr)
        sys.exit(1)

    # 확인 프롬프트
    print(f"Delete {language} {version}?")
    print(f"  Path: {target_dir}")
    print(f"Confirm? [y/N]: ", end="")
    try:
        answer = input().strip().lower()
    except (EOFError, KeyboardInterrupt):
        print()
        return

    if answer != "y":
        print("Cancelled.")
        return

    # 삭제
    try:
        remove_tree(target_dir)
    except OSError as e:
        print(f"Error: cannot delete: {e}", file=sys.stderr)
        sys.exit(1)

    print(f"Uninstalled {language} {version}.")
