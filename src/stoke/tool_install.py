"""프로젝트 로컬 툴체인(.stoke/toolchains)을 PATH에 얹는 헬퍼 (exec/env 공용)."""
import os
from pathlib import Path


def toolchain_env(project_root: Path) -> dict:
    """프로젝트 로컬 gcc의 bin을 PATH 맨 앞에 얹은 환경변수."""
    env = dict(os.environ)
    bin_dir = find_local_gcc_bin(project_root)
    if bin_dir is not None:
        env["PATH"] = str(bin_dir) + os.pathsep + env.get("PATH", "")
    return env


def find_local_gcc_bin(project_root: Path) -> Path | None:
    """.stoke/toolchains/gcc-*/ 의 bin 폴더. 빌드가 쓰는 것(versions._detect_local)과 같은 순서로 선택."""
    from stoke.languages.c.versions import _detect_local

    install = _detect_local("c", project_root)
    return install.executable.parent if install is not None else None
