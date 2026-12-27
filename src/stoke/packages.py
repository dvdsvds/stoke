"""git 저장소를 라이브러리로 가져오기: 태그 목록, 커밋 고정, 소스 받기.

`owner/repo`는 GitHub 저장소. 받은 소스는 stoke.lock의 packages 설정에 따라 프로젝트의
.stoke/packages, 또는 STOKE_HOME(기본 ~/.stoke)/src에 두고 프로젝트끼리 공유. 빌드는 저장소의 CMakeLists.txt를 CMake가 add_subdirectory로 함.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path

from stoke import lock, progress
from stoke.fs import remove_tree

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
def _git_logged(*args: str, cwd: Path | None = None) -> None:
    """git 명령을 실행하며 git의 출력을 그대로 보여 줌."""
    if shutil.which("git") is None:
        raise RuntimeError("git not found in PATH. It is needed to download libraries.")
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0"}
    name = next(a for i, a in enumerate(args) if a != "-c" and (i == 0 or args[i - 1] != "-c"))
    if not progress.piped():
        # 터미널에 직접 씀: git이 진행 표시를 알아서 그림
        sys.stdout.flush()
        if subprocess.run(["git", *args], cwd=cwd, env=env, stdout=subprocess.DEVNULL).returncode != 0:
            raise RuntimeError(f"git {name} failed")
        return

    # configure 중: 부모 stoke가 대신 쓰도록 넘김. '\r'로 끝나는 줄은 다음 줄이 덮어씀
    proc = subprocess.Popen(["git", *args], cwd=cwd, env=env,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    pending = b""
    while chunk := proc.stdout.read1(4096):
        pending += chunk
        *parts, pending = re.split(rb"(\r\n|\r|\n)", pending)
        for text, end in zip(parts[0::2], parts[1::2]):
            text = text.decode("utf-8", errors="replace").rstrip()
            if text:
                (progress.status if end == b"\r" else progress.message)(text)
    if pending.strip():
        progress.message(pending.decode("utf-8", errors="replace").rstrip())
    proc.wait()
    if proc.returncode != 0:
        raise RuntimeError(f"git {name} failed")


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


def prune_sources(root: Path) -> None:
    """프로젝트의 .stoke/packages에서 stoke.lock에 없는 커밋의 소스를 지움.

    전역(~/.stoke/src)은 다른 프로젝트가 쓰는지 알 수 없어 지우지 않음.
    """
    if lock.packages_mode(root) != lock.PACKAGES_PROJECT:
        return
    base = root / ".stoke" / "packages"
    used = {source_dir(repo, entry.get("commit", ""), root) for repo, entry in lock.load_lock(root).items()}
    for path in list(base.glob("*/*/*")):
        if path in used or not re.fullmatch(r"[0-9a-f]{40}", path.name) or not path.is_dir():
            continue
        repo = path.parent.relative_to(base).as_posix()
        try:
            remove_tree(path)
            for parent in (path.parent, path.parent.parent):
                if not any(parent.iterdir()):
                    parent.rmdir()
        except OSError as e:   # 편집기 등이 열고 있음. 다음 update/remove 때 다시 지움
            print(f"Warning: could not delete the unused source {path}: {e}", file=sys.stderr)
        else:
            print(f"Deleted unused source: {repo} ({path.name[:12]})")


def _staging_dir(target: Path, root: Path | None) -> tempfile.TemporaryDirectory:
    """소스를 다 받을 때까지 둘 임시 폴더. 이름 변경으로 옮기므로 target과 같은 드라이브여야 함.

    Windows에서는 프로젝트 밖에 만듦: VS Code가 프로젝트를 열고 있으면 그 안에 새로 생긴 폴더를 계속 잡고 있어
    이름 변경이 끝까지 거부됨. 밖에서 받은 폴더를 프로젝트 안으로 옮기는 것은 됨.
    """
    if sys.platform == "win32" and root is not None and root in target.parents:
        for base in (stoke_home() / "tmp", root.resolve().parent):   # 홈이 다른 드라이브면 프로젝트 옆
            try:
                base.mkdir(parents=True, exist_ok=True)
                if base.stat().st_dev == target.parent.stat().st_dev:
                    return tempfile.TemporaryDirectory(prefix=".stoke-", dir=base, ignore_cleanup_errors=True)
            except OSError:   # 쓸 수 없는 위치
                continue
    return tempfile.TemporaryDirectory(dir=target.parent, ignore_cleanup_errors=True)


_MOVE_ATTEMPTS = 8


def _move_into_place(work: Path, target: Path) -> None:
    """work를 target으로 이름 변경.

    Windows는 폴더 안의 파일을 다른 프로세스(바이러스 검사, 편집기)가 열고 있으면 거부하므로
    최대 14초 동안 재시도. 복사로 대신하지 않음: 중간에 끊기면 덜 복사된 target이 받은 소스로 취급됨.
    """
    for attempt in range(1, _MOVE_ATTEMPTS + 1):
        try:
            work.rename(target)
            return
        except OSError as exc:
            if target.is_dir():   # 다른 프로세스가 먼저 만듦
                return
            if sys.platform != "win32" or not isinstance(exc, PermissionError):
                raise
            if attempt == _MOVE_ATTEMPTS:
                raise RuntimeError(
                    f"Could not move the downloaded source into place: {exc}\n"
                    "Another program may have files in this folder open. "
                    "Close your editor (such as VS Code) and try again.") from exc
            if attempt == 1:
                progress.message("Folder is in use by another program, retrying...")
            time.sleep(0.5 * attempt)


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
        progress.message(f"Copying {repo} ({commit[:12]}) from {shared.parent.parent.parent}...")
        with _staging_dir(target, root) as temp:
            work = Path(temp) / "source"
            shutil.copytree(shared, work, symlinks=True)
            _move_into_place(work, target)
        progress.message(f"Copied {repo} ({commit[:12]}) into this project")
        return target

    progress.message(f"Downloading {repo} ({commit[:12]}) from {url_of(repo)}")
    with _staging_dir(target, root) as temp:
        work = Path(temp) / "source"
        _git("init", "--quiet", str(work))
        _git_logged("-c", "core.longpaths=true", "fetch", "--progress", "--depth", "1",
                    url_of(repo), commit, cwd=work)
        _git_logged("-c", "core.longpaths=true", "-c", "advice.detachedHead=false", "checkout", "--progress", "FETCH_HEAD", cwd=work)
        if (work / ".gitmodules").is_file():
            _git_logged("-c", "core.longpaths=true", "submodule", "update", "--progress", "--init",
                        "--recursive", "--depth", "1", cwd=work)
        _move_into_place(work, target)
    progress.message(f"Downloaded {repo} ({commit[:12]})")
    return target
