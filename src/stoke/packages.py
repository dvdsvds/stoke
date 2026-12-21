"""git 저장소를 라이브러리로 가져오기: 태그 목록, 커밋 고정, 소스 받기.

`owner/repo`는 GitHub 저장소. 받은 소스는 stoke.lock의 packages 설정에 따라 프로젝트의
.stoke/packages, 또는 STOKE_HOME(기본 ~/.stoke)/src에 두고 프로젝트끼리 공유. 빌드는 저장소의 CMakeLists.txt를 CMake가 add_subdirectory로 함.
"""
import os
import re
import shutil
import subprocess
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

from stoke import lock, progress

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


# git의 진행 출력: "Receiving objects:  45% (123/456), 12.30 MiB | 4.10 MiB/s"
_GIT_PROGRESS_RE = re.compile(r"^(?:remote: )?([A-Za-z ]+):\s+(\d+)%(?:\s*\([^)]*\))?(?:,\s*([^,]*?))?(?:,?\s*done\.)?\s*$")
# git 단계 -> 전체 막대에서 차지하는 구간 (시작 %, 끝 %). 단계마다 0%로 돌아가지 않게 함
_GIT_PHASES = {
    "Counting objects": (0, 5), "Compressing objects": (5, 10), "Receiving objects": (10, 85),
    "Resolving deltas": (85, 95), "Updating files": (95, 100),
}


def _git_progress(label: str, *args: str, cwd: Path | None = None) -> None:
    """--progress를 붙인 git 명령. 진행률을 막대로 보여 줌."""
    if shutil.which("git") is None:
        raise RuntimeError("git not found in PATH. It is needed to download libraries.")
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0"}
    proc = subprocess.Popen(["git", *args], cwd=cwd, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    output = []
    pending = b""
    while chunk := proc.stderr.read1(4096):
        pending += chunk
        *parts, pending = re.split(rb"[\r\n]", pending)
        for part in parts:
            text = part.decode("utf-8", errors="replace").strip()
            if not text:
                continue
            match = _GIT_PROGRESS_RE.match(text)
            if match:
                phase, percent, size = match.groups()
                start, end = _GIT_PHASES.get(phase, (0, 100))
                detail = "" if phase == "Receiving objects" else phase   # 받는 중에는 크기와 속도만
                if size and size != "done.":
                    detail = f"{detail} {size}".strip()
                progress.update(label, start + (end - start) * int(percent) // 100, detail)
            else:
                output.append(text)
    proc.wait()
    if proc.returncode != 0:
        raise RuntimeError(f"git {args[2] if args[0] == '-c' else args[0]} failed:\n" + "\n".join(output))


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


def source_dir(repo: str, commit: str, root: Path | None = None) -> Path:
    """commit의 소스를 둘 폴더. root 프로젝트가 packages = "project"면 그 프로젝트 안."""
    if root is not None and lock.packages_mode(root) == lock.PACKAGES_PROJECT:
        return root / ".stoke" / "packages" / repo / commit
    return stoke_home() / "src" / repo / commit


def _move_into_place(work: Path, target: Path) -> None:
    try:
        work.rename(target)
    except OSError:
        if not target.is_dir():   # 다른 프로세스가 먼저 만든 게 아니면 실패
            raise


def fetch_source(repo: str, commit: str, root: Path | None = None) -> Path:
    """commit의 소스를 받아 폴더 반환. 이미 받았으면 그대로."""
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise RuntimeError(f"{repo}: invalid commit '{commit}' in stoke.lock")
    target = source_dir(repo, commit, root)
    if target.is_dir():
        return target
    target.parent.mkdir(parents=True, exist_ok=True)

    # 프로젝트에 두는 설정이어도 전역에 같은 커밋이 있으면 받지 않고 복사
    shared = stoke_home() / "src" / repo / commit
    if shared != target and shared.is_dir():
        progress.start(f"Copying {repo} ({commit[:12]}) from {shared.parent.parent.parent}...")
        with tempfile.TemporaryDirectory(dir=target.parent, ignore_cleanup_errors=True) as temp:
            work = Path(temp) / "source"
            shutil.copytree(shared, work, symlinks=True)
            _move_into_place(work, target)
        progress.finish(f"Copied {repo} ({commit[:12]}) into this project")
        return target

    label = f"Downloading {repo}"
    progress.start(f"{label} ({commit[:12]})...")
    with tempfile.TemporaryDirectory(dir=target.parent, ignore_cleanup_errors=True) as temp:
        work = Path(temp) / "source"
        _git("init", "--quiet", str(work))
        progress.update(label, 0, "Connecting")
        _git_progress(label, "-c", "core.longpaths=true", "fetch", "--progress", "--depth", "1",
                      url_of(repo), commit, cwd=work)
        _git_progress(label, "-c", "core.longpaths=true", "checkout", "--progress", "FETCH_HEAD", cwd=work)
        if (work / ".gitmodules").is_file():
            _git_progress(label, "-c", "core.longpaths=true", "submodule", "update", "--progress", "--init",
                          "--recursive", "--depth", "1", cwd=work)
        _move_into_place(work, target)
    progress.finish(f"Downloaded {repo} ({commit[:12]})")
    return target
