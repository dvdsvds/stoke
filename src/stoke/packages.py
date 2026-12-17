"""git 저장소를 라이브러리로 가져오기: 태그 목록, 커밋 고정, 소스 받기.

`owner/repo`는 GitHub 저장소. 받은 소스는 STOKE_HOME(기본 ~/.stoke) 아래에 두고 프로젝트끼리
공유. 빌드는 저장소의 CMakeLists.txt를 CMake가 add_subdirectory로 함.
"""
import os
import re
import shutil
import subprocess
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

DEFAULT_GIT_BASE = "https://github.com"
_REPO_RE = re.compile(r"^[A-Za-z0-9_-][A-Za-z0-9_.-]*/[A-Za-z0-9_-][A-Za-z0-9_.-]*$")
_TAG_RE = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_.+/-]*$")
_OPTION_RE = re.compile(r'^[A-Za-z_][A-Za-z0-9_]*=[^"()#\r\n]*$')
_TARGET_RE = re.compile(r"^[A-Za-z0-9_.+:-]+$")


@dataclass
class Spec:
    """stoke_add_package 한 줄."""
    repo: str                                          # "owner/repo"
    tag: str
    options: list[str] = field(default_factory=list)   # "KEY=VALUE"
    targets: list[str] = field(default_factory=list)   # 링크할 타겟 (비면 자동으로 고름)
    provides: list[str] = field(default_factory=list)  # 이 라이브러리를 찾는 find_package 이름


@dataclass
class Package(Spec):
    commit: str = ""
    dependencies: list[str] = field(default_factory=list)


def validate(spec: Spec) -> None:
    """CMake 코드와 경로에 들어가는 값이라 형식을 제한."""
    if not _REPO_RE.match(spec.repo):
        raise ValueError(f"Invalid repository '{spec.repo}': write it as owner/repo")
    if not _TAG_RE.match(spec.tag) or ".." in spec.tag:
        raise ValueError(f"{spec.repo}: invalid or missing tag '{spec.tag}'")
    for option in spec.options:
        if not _OPTION_RE.match(option) or "]==]" in option:
            raise ValueError(f"{spec.repo}: invalid option '{option}', write it as NAME=VALUE")
    for target in [*spec.targets, *spec.provides]:
        if not _TARGET_RE.match(target):
            raise ValueError(f"{spec.repo}: invalid name '{target}'")


def stoke_home() -> Path:
    return Path(os.environ.get("STOKE_HOME") or Path.home() / ".stoke")


def url_of(repo: str) -> str:
    base = os.environ.get("STOKE_GIT_BASE") or DEFAULT_GIT_BASE
    return f"{base.rstrip('/')}/{repo}"


def _git(*args: str, cwd: Path | None = None) -> str:
    if shutil.which("git") is None:
        raise RuntimeError("git not found in PATH. It is needed to download libraries.")
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0"}   # 없는 저장소에서 로그인 입력을 기다리지 않게
    proc = subprocess.run(["git", *args], cwd=cwd, env=env, capture_output=True, text=True,
                          encoding="utf-8", errors="replace")
    if proc.returncode != 0:
        raise RuntimeError(f"git {args[0]} failed:\n{proc.stderr.strip()}")
    return proc.stdout


def list_tags(repo: str) -> dict[str, str]:
    """태그 -> 커밋. 버전이 높은 것부터. 주석 태그는 가리키는 커밋으로."""
    output = _git("ls-remote", "--tags", url_of(repo))
    tags: dict[str, str] = {}
    for line in output.splitlines():
        commit, _, ref = line.partition("\t")
        name = ref.removeprefix("refs/tags/")
        if name.endswith("^{}"):
            tags[name[:-3]] = commit
        else:
            tags.setdefault(name, commit)

    def key(tag: str):
        match = re.fullmatch(r"\D*?(\d+(?:[._]\d+)*)(.*)", tag)
        if not match:
            return (0, [], False, tag)
        numbers = [int(n) for n in re.split(r"[._]", match.group(1))]
        return (1, numbers, not match.group(2), tag)   # 같은 번호면 rc보다 정식 버전 먼저

    return {tag: tags[tag] for tag in sorted(tags, key=key, reverse=True)}


def resolve_commit(repo: str, tag: str) -> str:
    """태그, 브랜치 또는 전체 커밋 해시를 커밋으로."""
    if re.fullmatch(r"[0-9a-f]{40}", tag):
        return tag
    tags = list_tags(repo)
    if tag in tags:
        return tags[tag]
    heads = _git("ls-remote", url_of(repo), f"refs/heads/{tag}").split()
    if heads:
        return heads[0]
    raise RuntimeError(f"{repo} has no tag or branch '{tag}'")


def fetch_source(repo: str, commit: str) -> Path:
    """commit의 소스를 받아 폴더 반환. 이미 받았으면 그대로."""
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise RuntimeError(f"{repo}: invalid commit '{commit}' in stoke.lock")
    target = stoke_home() / "src" / repo / commit
    if target.is_dir():
        return target
    print(f"Downloading {repo} ({commit[:12]})...", flush=True)
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent, ignore_cleanup_errors=True) as temp:
        work = Path(temp) / "source"
        _git("init", "--quiet", str(work))
        _git("-c", "core.longpaths=true", "fetch", "--quiet", "--depth", "1", url_of(repo), commit, cwd=work)
        _git("-c", "core.longpaths=true", "checkout", "--quiet", "FETCH_HEAD", cwd=work)
        if (work / ".gitmodules").is_file():
            _git("submodule", "update", "--quiet", "--init", "--recursive", "--depth", "1", cwd=work)
        try:
            work.rename(target)
        except OSError:
            if not target.is_dir():   # 다른 프로세스가 먼저 만든 게 아니면 실패
                raise
    return target
