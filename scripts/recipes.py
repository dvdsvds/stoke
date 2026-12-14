"""packages/ 레시피 관리 (저장소 관리용, stoke 배포물에는 포함 안 됨).

  python scripts/recipes.py new <owner>/<repo> [--name NAME]   최신 릴리스로 레시피 초안 생성
  python scripts/recipes.py update                             새 릴리스를 추가하고 빌드 확인

레시피의 `homepage`가 GitHub 저장소여야 하고, `test`(main.cpp 내용)가 있어야 update가 동작.
"""
import argparse
import hashlib
import io
import os
import re
import subprocess
import sys
import tempfile
import tomllib
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from stoke.packages import satisfies  # noqa: E402


def _open(url: str):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "stoke"}), timeout=60)


def latest_tag(repo: str) -> str:
    """releases/latest가 넘겨주는 주소에서 태그 이름 (API 호출 제한 없음)."""
    with _open(f"https://github.com/{repo}/releases/latest") as response:
        url = response.geturl()
    if "/releases/tag/" not in url:
        raise RuntimeError(f"{repo} has no release")
    return url.rsplit("/", 1)[1]


def version_of(tag: str) -> str:
    match = re.fullmatch(r"v?(\d+(?:\.\d+)*)", tag)
    if not match:
        raise RuntimeError(f"can't read a version from tag '{tag}'")
    return match.group(1)


def version_key(version: str) -> list[int]:
    return [int(n) for n in version.split(".")]


def newest_version(registry: Path, name: str) -> str:
    data = tomllib.loads((registry / f"{name}.toml").read_text(encoding="utf-8"))
    return max(data["versions"], key=version_key)


def download(url: str) -> bytes:
    with _open(url) as response:
        return response.read()


def toml_string(value: str) -> str:
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


def version_block(version: str, url: str, sha256: str, root: str, dependencies: dict) -> str:
    block = f'\n[versions."{version}"]\nurl = {toml_string(url)}\nsha256 = "{sha256}"\nroot = {toml_string(root)}\n'
    if dependencies:
        pairs = ", ".join(f"{name} = {toml_string(v)}" for name, v in dependencies.items())
        block += f"dependencies = {{ {pairs} }}\n"
    return block


def verify(registry: Path, name: str, version: str, test_code: str) -> str | None:
    """임시 프로젝트에서 add + build + run. 실패하면 출력 반환."""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as temp:
        env = {**os.environ, "STOKE_REGISTRY": str(registry), "STOKE_HOME": str(Path(temp) / "home"),
               "STOKE_NO_UPDATE_CHECK": "1", "PYTHONUTF8": "1",
               "PYTHONPATH": str(ROOT / "src")}   # 설치된 stoke가 아니라 이 저장소 코드로 확인
        project = Path(temp) / "check"

        def stoke(*args: str, cwd: Path) -> str | None:
            proc = subprocess.run([sys.executable, "-m", "stoke", *args], cwd=cwd, env=env,
                                  capture_output=True, text=True, encoding="utf-8", errors="replace")
            return None if proc.returncode == 0 else proc.stdout + proc.stderr

        if error := stoke("init", "check", "--yes", cwd=Path(temp)):
            return error
        (project / "src" / "main.cpp").write_text(test_code, encoding="utf-8")
        for args in (("add", f"{name}@{version}"), ("build",), ("run",)):
            if error := stoke(*args, cwd=project):
                return error
    return None


def update(registry: Path) -> int:
    failed = 0
    for path in sorted(registry.glob("*.toml")):
        name = path.stem
        try:
            original = path.read_bytes()
            data = tomllib.loads(original.decode("utf-8"))
            repo = re.fullmatch(r"https://github\.com/([^/]+/[^/]+?)/?", data.get("homepage", ""))
            if repo is None or not data.get("test"):
                print(f"{name}: skipped (needs a GitHub 'homepage' and a 'test')")
                continue
            current = max(data["versions"], key=version_key)
            latest = version_of(latest_tag(repo.group(1)))
            if version_key(latest) <= version_key(current):
                print(f"{name}: up to date ({current})")
                continue

            entry = data["versions"][current]
            url = entry["url"].replace(current, latest)
            root = entry.get("root", "").replace(current, latest)
            sha256 = hashlib.sha256(download(url)).hexdigest()
            newline = b"\r\n" if b"\r\n" in original else b"\n"
            previous = entry.get("dependencies", {})
            # 최신 버전이 기존 범위 밖이면 범위를 올려서 먼저 시도
            newest = {}
            for dep, constraint in previous.items():
                candidate = newest_version(registry, dep)
                newest[dep] = constraint if satisfies(candidate, constraint) else f"^{candidate}"

            # 의존성은 최신 버전을 먼저 시도하고, 빌드가 안 되면 이전 값 그대로
            for dependencies in ([newest, previous] if newest != previous else [previous]):
                block = version_block(latest, url, sha256, root, dependencies)
                path.write_bytes(original.rstrip() + newline + block.encode("utf-8").replace(b"\n", newline))
                error = verify(registry, name, latest, data["test"])
                if error is None:
                    print(f"{name}: added {latest}")
                    break
            else:
                path.write_bytes(original)
                raise RuntimeError(f"{latest} doesn't build:\n{error}")
        except Exception as e:   # 한 패키지의 실패가 나머지를 막지 않게
            print(f"{name}: FAILED - {e}", file=sys.stderr)
            failed += 1
    return 1 if failed else 0


def new(registry: Path, repo: str, name: str | None) -> int:
    name = (name or repo.split("/")[1]).lower()
    path = registry / f"{name}.toml"
    if path.exists():
        print(f"{path} already exists", file=sys.stderr)
        return 1
    tag = latest_tag(repo)
    version = version_of(tag)
    url = f"https://github.com/{repo}/archive/refs/tags/{tag}.zip"
    data = download(url)
    names = zipfile.ZipFile(io.BytesIO(data)).namelist()
    root = names[0].split("/")[0]
    path.write_text(
        f'name = "{name}"\nlicense = ""\nhomepage = "https://github.com/{repo}"\nlanguage = "cpp"\n'
        f'include_dirs = ["include"]\n# 컴파일할 파일이 있으면: sources = ["src/a.cpp"]\n'
        f"# 빌드 확인용 main.cpp -- 헤더를 include하고 실제로 호출하게 채울 것\n"
        f'test = """\nint main() {{}}\n"""\n'
        + version_block(version, url, hashlib.sha256(data).hexdigest(), root, {}),
        encoding="utf-8",
    )
    print(f"Created {path} ({version}). Fill in license, include_dirs, sources and test.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--dir", type=Path, default=ROOT / "packages", help="recipe folder")
    sub = parser.add_subparsers(dest="command", required=True)
    new_parser = sub.add_parser("new")
    new_parser.add_argument("repo")
    new_parser.add_argument("--name")
    sub.add_parser("update")
    args = parser.parse_args()
    if args.command == "new":
        return new(args.dir.resolve(), args.repo, args.name)
    return update(args.dir.resolve())


if __name__ == "__main__":
    sys.exit(main())
