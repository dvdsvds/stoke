"""packages/packages.toml: 라이브러리 이름 -> GitHub 저장소."""
import os
import sys
import tomllib
import urllib.error
import urllib.request
from pathlib import Path

from stoke.packages import stoke_home

DEFAULT_URL = "https://raw.githubusercontent.com/dvdsvds/stoke/main/packages/packages.toml"


def _text() -> str:
    """STOKE_PACKAGES, 저장소 체크아웃의 파일, GitHub, 받아 둔 사본 순."""
    override = os.environ.get("STOKE_PACKAGES")
    if override:
        return Path(override).read_text(encoding="utf-8")
    checkout = Path(__file__).resolve().parents[2] / "packages" / "packages.toml"
    if not getattr(sys, "frozen", False) and checkout.is_file():
        return checkout.read_text(encoding="utf-8")
    cached = stoke_home() / "packages.toml"
    try:
        request = urllib.request.Request(DEFAULT_URL, headers={"User-Agent": "stoke"})
        with urllib.request.urlopen(request, timeout=30) as response:
            text = response.read().decode("utf-8")
    except (urllib.error.URLError, OSError) as e:
        if cached.is_file():
            return cached.read_text(encoding="utf-8")
        raise RuntimeError(f"Could not fetch the package list from {DEFAULT_URL}: {e}")
    cached.parent.mkdir(parents=True, exist_ok=True)
    cached.write_text(text, encoding="utf-8")
    return text


def _entries() -> dict[str, dict]:
    return {name: {"repo": value} if isinstance(value, str) else value
            for name, value in tomllib.loads(_text()).items()}


def load() -> dict[str, str]:
    return {name: entry["repo"] for name, entry in _entries().items()}


def defaults(repo: str) -> tuple[list[str], list[str]]:
    """추가할 때 쓸 (타겟, 옵션) 기본값."""
    for entry in _entries().values():
        if entry["repo"].lower() == repo.lower():
            return list(entry.get("targets", [])), list(entry.get("options", []))
    return [], []


def lookup(name: str) -> str | None:
    """대소문자를 가리지 않고 저장소를 찾음."""
    return next((repo for key, repo in load().items() if key.lower() == name.lower()), None)
