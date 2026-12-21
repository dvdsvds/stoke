"""stoke.lock: 라이브러리마다 고른 태그와 커밋, 패키지 소스를 둘 곳."""
import tomllib
from pathlib import Path

# 패키지 소스를 받는 곳: 이 프로젝트의 .stoke/packages, 또는 모든 프로젝트가 공유하는 ~/.stoke/src
PACKAGES_PROJECT = "project"
PACKAGES_GLOBAL = "global"
PACKAGES_MODES = (PACKAGES_PROJECT, PACKAGES_GLOBAL)


def lock_path(root: Path) -> Path:
    return root / "stoke.lock"


def _load(root: Path) -> dict:
    path = lock_path(root)
    if not path.is_file():
        return {}
    with open(path, "rb") as f:
        return tomllib.load(f)


def load_lock(root: Path) -> dict[str, dict[str, str]]:
    """"owner/repo" -> {"tag", "commit"}. 파일이 없으면 빈 dict."""
    return _load(root).get("dependencies", {})


def packages_mode(root: Path) -> str:
    """패키지 소스를 둘 곳. 이 설정이 없던 이전 프로젝트는 전역."""
    mode = _load(root).get("packages")
    return mode if mode in PACKAGES_MODES else PACKAGES_GLOBAL


def _write(root: Path, mode: str | None, entries: list[tuple[str, str, str]]) -> None:
    """(repo, tag, commit) 목록을 기록. 설정도 라이브러리도 없으면 파일 삭제. 내용이 같으면 안 씀."""
    path = lock_path(root)
    if not entries and mode is None:
        path.unlink(missing_ok=True)
        return
    content = f'packages = "{mode}"\n\n' if mode else ""
    content += "".join(
        f'[dependencies."{repo}"]\ntag = "{tag}"\ncommit = "{commit}"\n\n'
        for repo, tag, commit in sorted(entries)
    )
    if not path.is_file() or path.read_text(encoding="utf-8") != content:
        path.write_text(content, encoding="utf-8")


def save_lock(root: Path, resolved: list) -> None:
    """resolved(Package 목록)를 기록. 패키지 위치 설정은 유지."""
    _write(root, _load(root).get("packages"), [(p.repo, p.tag, p.commit) for p in resolved])


def forget(root: Path, repos: list[str]) -> None:
    """repos의 고정된 커밋을 지움. 다음 확인 때 태그나 브랜치에서 커밋을 다시 정함."""
    entries = [(repo, e.get("tag", ""), e.get("commit", "")) for repo, e in load_lock(root).items() if repo not in repos]
    _write(root, _load(root).get("packages"), entries)


def set_packages_mode(root: Path, mode: str) -> None:
    if mode not in PACKAGES_MODES:
        raise ValueError(f"packages must be one of: {', '.join(PACKAGES_MODES)}")
    entries = [(repo, e.get("tag", ""), e.get("commit", "")) for repo, e in load_lock(root).items()]
    _write(root, mode, entries)
