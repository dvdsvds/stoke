"""stoke add / remove 명령어."""
import sys

from stoke import packages
from stoke.cli.utils import load_config_or_exit
from stoke.lock import load_lock
from stoke.toml_editor import remove_dependency, set_dependency


def _fail(message: str) -> None:
    print(f"Error: {message}", file=sys.stderr)
    sys.exit(1)


def cmd_add(spec: str) -> None:
    config = load_config_or_exit()
    if not config.targets:
        _fail("this is a workspace root -- run 'stoke add' inside a member directory")
    name, _, wanted = spec.partition("@")
    requested = {**config.project.dependencies, name: wanted or "*"}
    lock = load_lock(config.config_path.parent, config.project.lock_mode)
    locked = lock.packages if lock else {}
    preferred = {n: entry.get("version") for n, entry in locked.items() if n != name}
    try:
        # 버전을 안 적으면 기존 의존성과 맞는 가장 새 버전
        resolved = {p.name: p for p in packages.resolve(requested, preferred=preferred, refresh=True)}
        package = resolved[name]
        for target in config.targets.values():
            if target.build_system:
                _fail(f"dependencies aren't supported for build_system = \"{target.build_system}\" yet")
            if target.language != package.language:
                _fail(f"'{name}' is a {package.language} library, but target '{target.name}' is {target.language}")
        for each in resolved.values():
            packages.fetch_source(each)
    except (RuntimeError, ValueError, OSError) as e:
        _fail(str(e))
    set_dependency(config.config_path, name, wanted or package.version)
    others = ", ".join(f"{p.name} {p.version}" for p in resolved.values() if p.name != name)
    print(f"Added {name} {package.version}" + (f" (with {others})" if others else ""))


def cmd_remove(name: str) -> None:
    config = load_config_or_exit()
    if not remove_dependency(config.config_path, name):
        _fail(f"'{name}' is not in [dependencies]")
    print(f"Removed {name}")
