"""stoke.lock: 라이브러리마다 고른 태그와 커밋."""
import tomllib
from pathlib import Path


def lock_path(root: Path) -> Path:
    return root / "stoke.lock"


def load_lock(root: Path) -> dict[str, dict[str, str]]:
    """"owner/repo" -> {"tag", "commit"}. 파일이 없으면 빈 dict."""
    path = lock_path(root)
    if not path.is_file():
        return {}
    with open(path, "rb") as f:
        return tomllib.load(f).get("dependencies", {})


def save_lock(root: Path, resolved: list) -> None:
    """resolved(Package 목록)를 기록. 비어 있으면 lock 파일 삭제. 내용이 같으면 안 씀."""
    path = lock_path(root)
    if not resolved:
        path.unlink(missing_ok=True)
        return
    content = "".join(
        f'[dependencies."{p.repo}"]\ntag = "{p.tag}"\ncommit = "{p.commit}"\n\n'
        for p in sorted(resolved, key=lambda p: p.repo)
    )
    if not path.is_file() or path.read_text(encoding="utf-8") != content:
        path.write_text(content, encoding="utf-8")
