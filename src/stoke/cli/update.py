"""stoke check / update: 저장소에 올라온 새 버전을 찾아 보여 주고, 적용."""
import re
import sys

from stoke import lock, packages, project, registry
from stoke.cli.utils import fail, find_root_or_exit
from stoke.cmake_deps import resolve_project
from stoke.progress import StatusLine

_COMMIT_RE = re.compile(r"[0-9a-f]{40}")
_VERSION_RE = re.compile(r"(\D*?)(\d+(?:[._]\d+)*)(.*)")


def newer_tag(current: str, tags) -> str | None:
    """current보다 높은 태그 중 가장 높은 것. 앞부분(release-, v 등)이 같은 태그만 보고,
    current가 정식 버전이면 -rc 같은 시험판은 건너뜀."""
    match = _VERSION_RE.fullmatch(current)
    if not match:
        return None
    prefix, number, suffix = match.groups()

    def version(tag: str):
        other = _VERSION_RE.fullmatch(tag)
        if not other or other.group(1) != prefix or (other.group(3) and not suffix):
            return None
        # 같은 번호면 정식 버전이 시험판(-rc 등)보다 높음
        return [int(n) for n in re.split(r"[._]", other.group(2))], not other.group(3)

    best, best_version = None, ([int(n) for n in re.split(r"[._]", number)], not suffix)
    for tag in tags:
        candidate = version(tag)
        if candidate is not None and candidate > best_version:
            best, best_version = tag, candidate
    return best


def _selected(root, name: str | None) -> dict:
    """CMakeLists.txt의 라이브러리. name이 있으면 그것만 (owner/repo, 저장소 이름, packages.toml 이름)."""
    listed = project.packages(root)
    if name is None:
        return listed
    try:
        known = registry.lookup(name)
    except (RuntimeError, ValueError, OSError):
        known = None
    matches = {repo: spec for repo, spec in listed.items()
               if name.lower() in (repo.lower(), repo.split("/")[1].lower()) or repo == known}
    if not matches:
        fail(f"'{name}' has no stoke_add_package() line in CMakeLists.txt")
    if len(matches) > 1:
        fail(f"'{name}' matches {', '.join(matches)} -- write it as owner/repo")
    return matches


def find_updates(root, name: str | None = None) -> list[dict]:
    """새 태그나 브랜치의 새 커밋이 있는 라이브러리."""
    locked = lock.load_lock(root)
    status = StatusLine()
    updates = []
    try:
        for repo, spec in _selected(root, name).items():
            if _COMMIT_RE.fullmatch(spec.tag):   # 커밋으로 고정한 것은 그대로
                continue
            status.show(f"Checking {repo}...")
            entry = locked.get(repo, {})
            old_commit = entry.get("commit", "") if entry.get("tag") == spec.tag else ""
            tags = packages.list_tags(repo)
            if spec.tag in tags:
                tag = newer_tag(spec.tag, tags)
                if tag:
                    updates.append({"repo": repo, "spec": spec, "old": spec.tag, "new": tag,
                                    "old_commit": old_commit, "new_commit": tags[tag]})
                continue
            commit = packages.resolve_commit(repo, spec.tag)   # 브랜치
            if commit != old_commit:
                updates.append({"repo": repo, "spec": spec, "old": spec.tag, "new": spec.tag,
                                "old_commit": old_commit, "new_commit": commit})
    finally:
        status.clear()
    return updates


def _describe(tag: str, commit: str, branch: bool) -> str:
    if not branch:
        return tag
    return f"{tag} ({commit[:7]})" if commit else f"{tag} (not locked)"


def _print(updates: list[dict]) -> None:
    width = max(len(u["repo"]) for u in updates)
    for u in updates:
        branch = u["old"] == u["new"]
        print(f"  {u['repo']:<{width}}  {_describe(u['old'], u['old_commit'], branch)}"
              f" -> {_describe(u['new'], u['new_commit'], branch)}")


def cmd_check(name: str | None) -> None:
    root = find_root_or_exit()
    try:
        updates = find_updates(root, name)
    except (RuntimeError, ValueError, OSError) as e:
        fail(e)
    if not updates:
        print("All libraries are up to date.")
        return
    print("Updates available:")
    _print(updates)
    print("\nApply them with 'stoke update', or one with 'stoke update <name>'.")


def cmd_update(name: str | None) -> None:
    root = find_root_or_exit()
    try:
        updates = find_updates(root, name)
        if not updates:
            print("All libraries are up to date.")
            return
        for u in updates:
            if u["new"] != u["old"]:
                u["spec"].tag = u["new"]
                project.set_package(root, u["spec"])
        # lock의 이전 커밋을 지워야 브랜치도 새 커밋으로 다시 정해짐
        lock.forget(root, [u["repo"] for u in updates])
        resolved = resolve_project(root)
        lock.save_lock(root, resolved)
    except (RuntimeError, ValueError, OSError) as e:
        fail(e)
    print("Updated:")
    _print(updates)
    packages.prune_sources(root)
    print("\nThe next build uses the new sources.")
    sys.stdout.flush()
