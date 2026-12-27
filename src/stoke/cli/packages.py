"""stoke add / remove 명령어."""
import re
import shutil
import sys

from stoke import cmake, packages, project, registry
from stoke.cli.utils import fail, find_root_or_exit
from stoke.cmake_deps import resolve_project
from stoke.lock import save_lock
from stoke.prompts import _prompt_choice

_SHOWN_TAGS = 20
_MAX_DEPENDENCIES = 20
# find_package가 실패할 때 CMake가 출력하는 문장에서 이름을 뽑음
_MISSING_RE = re.compile(r'package configuration file provided by "([^"]+)"')
# 라이브러리가 여러 개라 링크할 것을 못 고를 때 cmake/packages.cmake가 내는 문장
_AMBIGUOUS_RE = re.compile(r"can't tell which target of (\S+) to link\..*?Libraries found: (\S+)")


def _choose_tag(repo: str) -> str:
    tags = list(packages.list_tags(repo))
    if not tags:
        fail(f"{repo} has no tags. Name a branch or commit: stoke add {repo}@<ref>")
    shown = tags[:_SHOWN_TAGS]
    hint = f"choose a version: stoke add {repo}@<tag>\n  Newest tags: {', '.join(shown[:5])}"
    if not sys.stdin.isatty():
        fail(hint)
    if len(tags) > len(shown):
        print(f"Showing the newest {len(shown)} of {len(tags)} tags. For an older one: stoke add {repo}@<tag>")
    try:
        return shown[_prompt_choice(f"{repo} version", shown, default_index=0)]
    except EOFError:   # Windows의 NUL 입력은 isatty()가 True
        fail(hint)


def _repo_for(name: str) -> str:
    """owner/repo는 그대로, 이름은 packages.toml에서 찾음."""
    name = name.removeprefix("https://github.com/").removesuffix("/").removesuffix(".git")
    if "/" in name:
        return name
    repo = registry.lookup(name)
    if repo is None:
        fail(f"'{name}' is not in packages.toml. Name the GitHub repository: stoke add <owner>/{name}")
    return repo


def _choose_target(root, repo: str, libraries: list[str]) -> None:
    """링크할 타겟을 골라 그 줄의 TARGETS에 적음."""
    hint = (f"{repo} has several libraries: {', '.join(libraries)}\n"
            f"  Choose one: stoke add {repo} --target <name>")
    if not sys.stdin.isatty():
        fail(hint)
    # 전부를 묶은 타겟(<이름>_all)이 있으면 기본값
    default = next((i for i, name in enumerate(libraries) if name.lower().endswith("all")), 0)
    try:
        chosen = libraries[_prompt_choice(f"{repo}: library to link", libraries, default_index=default)]
    except EOFError:
        fail(hint)
    spec = project.packages(root)[repo]
    spec.targets = [chosen]
    project.set_package(root, spec)
    print(f"Linking {chosen}")


def _missing_package(root) -> str | None:
    """configure를 해 보고, 찾지 못한 라이브러리 이름을 반환."""
    proc, _, _ = cmake.configure(root)
    if proc.returncode == 0:
        return None
    output = " ".join((proc.stderr + proc.stdout).split())
    match = _AMBIGUOUS_RE.search(output)
    if match and match.group(1) in project.packages(root):
        _choose_target(root, match.group(1), match.group(2).split(";"))
        return _missing_package(root)
    match = _MISSING_RE.search(output)
    if match:
        return match.group(1)
    print(f"Warning: cmake configure failed:\n{proc.stderr.strip()[-2000:]}", file=sys.stderr)
    return None


def _ask_repo(name: str) -> str:
    hint = (f"'{name}' is needed but not in packages.toml. Add it first:\n"
            f"  stoke add <owner>/<repo>   (then add PROVIDES {name} to that line if the names differ)")
    if not sys.stdin.isatty():
        fail(hint)
    try:
        answer = input(f"'{name}' is needed. GitHub repository (owner/repo, empty to skip): ").strip()
    except EOFError:
        fail(hint)
    if not answer:
        fail(f"skipped '{name}'. The build will fail until it is added or installed.")
    return _repo_for(answer)


def _add_dependencies(root) -> None:
    """configure에서 빠진 라이브러리를 하나씩 찾아 추가."""
    if shutil.which("cmake") is None:
        return
    handled: set[str] = set()
    for _ in range(_MAX_DEPENDENCIES):
        name = _missing_package(root)
        if name is None:
            return
        if name.lower() in handled:
            fail(f"'{name}' was added but CMake still can't find it. Install it on the system instead.")
        handled.add(name.lower())
        repo = registry.lookup(name) or _ask_repo(name)
        existing = project.packages(root)
        dependency = existing.get(repo) or packages.Spec(repo, "main")
        if repo not in existing:
            print(f"'{name}' is needed: adding {repo}")
            dependency.tag = _choose_tag(repo)
            dependency.targets, dependency.options = registry.defaults(repo)
        if name.lower() != repo.split("/")[1].lower() and registry.lookup(name) != repo:
            dependency.provides = sorted({*dependency.provides, name})
        resolved = resolve_project(root, {repo: dependency, **{r: s for r, s in existing.items() if r != repo}})
        project.set_package(root, dependency, first=True)
        save_lock(root, resolved)
    fail("too many missing libraries")


def cmd_add(spec: str, options: list[str], targets: list[str]) -> None:
    root = find_root_or_exit()
    if "NONE" in project.languages(root):
        fail("this is a workspace root -- run 'stoke add' inside a member directory")
    name, _, tag = spec.partition("@")
    try:
        repo = _repo_for(name)
        existing = project.packages(root)
        previous = existing.get(repo)
        wanted = packages.Spec(repo, tag or "main", options, targets)
        packages.validate(wanted)   # 네트워크에 접속하기 전에 형식 확인
        wanted.tag = tag or _choose_tag(repo)
        # 새로 추가할 때는 packages.toml의 기본값, 버전만 바꿀 때는 기존 값을 유지
        if previous is None:
            default_targets, default_options = registry.defaults(repo)
            wanted.targets = targets or default_targets
            chosen = {o.partition("=")[0] for o in options}
            wanted.options = options + [o for o in default_options if o.partition("=")[0] not in chosen]
        else:
            wanted.options = options or previous.options
            wanted.targets = targets or previous.targets
            wanted.provides = previous.provides
        resolved = resolve_project(root, {**existing, repo: wanted})
        project.set_package(root, wanted)
        save_lock(root, resolved)
    except (RuntimeError, ValueError, OSError) as e:
        fail(e)
    others = ", ".join(f"{p.repo} {p.tag}" for p in resolved if p.repo not in existing and p.repo != repo)
    print(f"Added {repo} {wanted.tag}" + (f" (with {others})" if others else ""))
    try:
        _add_dependencies(root)
    except (RuntimeError, ValueError, OSError) as e:
        fail(e)
    packages.prune_sources(root)   # 버전을 바꾼 경우의 이전 소스


def cmd_remove(name: str) -> None:
    root = find_root_or_exit()
    try:
        listed = registry.lookup(name)
    except (RuntimeError, ValueError, OSError):
        listed = None
    matches = [repo for repo in project.packages(root) if name in (repo, repo.split("/")[1]) or repo == listed]
    if len(matches) > 1:
        fail(f"'{name}' matches {', '.join(matches)} -- write it as owner/repo")
    repo = matches[0] if matches else name
    if not project.remove_package(root, repo):
        fail(f"'{name}' has no stoke_add_package() line in CMakeLists.txt")
    try:
        save_lock(root, resolve_project(root))
    except (RuntimeError, ValueError, OSError) as e:
        fail(e)
    print(f"Removed {repo}")
    packages.prune_sources(root)
    if shutil.which("cmake"):   # 에디터 설정에서 지운 라이브러리의 경로를 뺌
        try:
            proc, _, _ = cmake.configure(root)
        except (RuntimeError, ValueError, OSError) as e:
            fail(e)
        if proc.returncode != 0:
            print(f"Warning: cmake configure failed:\n{proc.stderr.strip()[-2000:]}", file=sys.stderr)
