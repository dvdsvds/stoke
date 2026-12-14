"""다음 버전으로 올리고 릴리스 노트를 작성 (.github/workflows/cut-release.yml에서 사용).

  python scripts/release.py patch|minor|major --notes notes.md

버전 파일 3개만 고치고 새 버전을 출력. 커밋/태그/push는 워크플로가 함.
"""
import argparse
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VERSION_FILES = {
    "pyproject.toml": r'(?m)^(version = ")[^"]+(")',
    "src/stoke/__init__.py": r'(__version__ = ")[^"]+(")',
    "installer.iss": r'(#define MyAppVersion ")[^"]+(")',
}
SKIPPED_SUBJECTS = ("Bump version", "Update package recipes")


def bump(version: str, part: str) -> str:
    major, minor, patch = (int(n) for n in version.split("."))
    if part == "major":
        return f"{major + 1}.0.0"
    if part == "minor":
        return f"{major}.{minor + 1}.0"
    return f"{major}.{minor}.{patch + 1}"


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", check=True).stdout


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("part", choices=["patch", "minor", "major"])
    parser.add_argument("--notes", type=Path, required=True)
    args = parser.parse_args()

    init = (ROOT / "src/stoke/__init__.py").read_text(encoding="utf-8")
    current = re.search(r'__version__ = "([^"]+)"', init).group(1)
    new = bump(current, args.part)

    subjects = git("log", f"v{current}..HEAD", "--no-merges", "--format=%s").splitlines()
    subjects = [s for s in reversed(subjects) if not s.startswith(SKIPPED_SUBJECTS)]
    if not subjects:
        print(f"Nothing to release since v{current}", file=sys.stderr)
        return 1

    for name, pattern in VERSION_FILES.items():
        path = ROOT / name
        data = path.read_bytes().decode("utf-8")
        data, count = re.subn(pattern, rf"\g<1>{new}\g<2>", data, count=1)
        if count != 1:
            print(f"Version not found in {name}", file=sys.stderr)
            return 1
        path.write_bytes(data.encode("utf-8"))

    items = [*subjects, f"버전 {new} 상향"]
    lines = "\n".join(f"{number}. {text}" for number, text in enumerate(items, 1))
    args.notes.write_text(
        f"## 변경 사항\n\n{lines}\n\n"
        f"**Full Changelog**: https://github.com/dvdsvds/stoke/compare/v{current}...v{new}\n",
        encoding="utf-8",
    )
    print(new)
    return 0


if __name__ == "__main__":
    sys.exit(main())
