"""stoke exec — 프로젝트 로컬 툴체인(.stoke/toolchains)을 PATH에 얹어서 임의 명령 실행."""
import subprocess
import sys

from stoke.cli.utils import fail, find_root_or_exit
from stoke.tool_install import toolchain_env


def cmd_exec(command: list[str]) -> None:
    """stoke exec -- <command...>"""
    if command[:1] == ["--"]:
        command = command[1:]
    if not command:
        fail("'stoke exec' needs a command to run, e.g. 'stoke exec -- gcc --version'")

    project_root = find_root_or_exit()
    try:
        result = subprocess.run(command, cwd=str(project_root), env=toolchain_env(project_root))
    except FileNotFoundError:
        fail(f"'{command[0]}' not found (checked project-local gcc toolchain and PATH).")
    except KeyboardInterrupt:
        sys.exit(130)

    sys.exit(result.returncode)
