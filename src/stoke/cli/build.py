"""빌드, 실행, 테스트, watch 명령어."""
import subprocess
import sys

from stoke import cmake, editor, project
from stoke.cli.utils import fail, find_root_or_exit


def cmd_build(target: str | None, force: bool = False, profile: str = "debug", verbose: bool = False):
    root = find_root_or_exit()
    try:
        cmake.build(root, profile, target=target, force=force, verbose=verbose)
    except RuntimeError as e:
        fail(e)


# Windows가 DLL을 못 찾아 프로그램을 시작도 못 했을 때의 종료 코드 (STATUS_DLL_NOT_FOUND)
_DLL_NOT_FOUND = (0xC0000135, -0x3FFFFECB)


def cmd_run(target: str | None, profile: str = "debug", args: list[str] | None = None):
    root = find_root_or_exit()
    try:
        directory = cmake.build(root, profile)
        executable = cmake.pick_executable(root, directory, profile, target)
        print(f"Running: {executable}\n", flush=True)
        code = subprocess.run([str(executable), *(args or [])], env=cmake.run_env(directory)).returncode
        if code in _DLL_NOT_FOUND:
            print(f"error: {executable.name} could not start because a DLL it needs was not found next to it.",
                  file=sys.stderr)
        elif code:
            print(f"\n{executable.name} exited with code {code}", file=sys.stderr)
        sys.exit(code)
    except (RuntimeError, OSError) as e:
        fail(e)


def cmd_test(pattern: str | None, profile: str = "debug", verbose: bool = False):
    root = find_root_or_exit()
    try:
        sys.exit(cmake.test(root, profile, pattern=pattern, verbose=verbose))
    except RuntimeError as e:
        fail(e)


def cmd_watch(target: str | None, profile: str = "debug", verbose: bool = False):
    from stoke.watcher import watch

    watch(find_root_or_exit(), profile=profile, target=target, verbose=verbose)


def cmd_reload():
    """stoke를 업데이트한 뒤, 프로젝트의 stoke 관련 파일을 현재 버전에 맞춤."""
    root = find_root_or_exit()
    try:
        project.ensure_gitignore(root)
        # CMakeLists.txt의 이전 규칙, .stoke/stoke.cmake, 에디터 설정은 configure가 갱신
        proc, _, _ = cmake.configure(root)
    except (RuntimeError, ValueError, OSError) as e:
        fail(e)
    if proc.returncode != 0:
        fail(f"cmake configure failed:\n{proc.stderr.strip() or proc.stdout.strip()}")
    name = project.project_name(root)
    try:
        editor.update_vscode_settings(root, name)
    except OSError as e:
        fail(e)
    print(f"Reloaded {name}")
