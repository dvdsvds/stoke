"""빌드, 실행, 테스트, watch, hot-reload 명령어."""
import subprocess
import sys

from stoke import cmake
from stoke.cli.utils import fail, find_root_or_exit


def cmd_build(target: str | None, force: bool = False, profile: str = "debug", verbose: bool = False):
    root = find_root_or_exit()
    try:
        cmake.build(root, profile, target=target, force=force, verbose=verbose)
    except RuntimeError as e:
        fail(e)


def cmd_run(target: str | None, profile: str = "debug"):
    root = find_root_or_exit()
    try:
        directory = cmake.build(root, profile)
        executable = cmake.pick_executable(root, directory, profile, target)
        print(f"Running: {executable}\n", flush=True)
        sys.exit(subprocess.run([str(executable)], env=cmake.run_env(directory)).returncode)
    except (RuntimeError, OSError) as e:
        fail(e)


def cmd_test(pattern: str | None, profile: str = "debug", verbose: bool = False):
    root = find_root_or_exit()
    try:
        sys.exit(cmake.test(root, profile, pattern=pattern, verbose=verbose))
    except RuntimeError as e:
        fail(e)


def cmd_watch(profile: str = "debug", verbose: bool = False):
    from stoke.watcher import watch

    watch(find_root_or_exit(), profile=profile, verbose=verbose)


def cmd_hot_reload(target: str | None, profile: str = "debug", verbose: bool = False):
    from stoke.watcher import watch

    watch(find_root_or_exit(), profile=profile, target=target, verbose=verbose, restart=True)
