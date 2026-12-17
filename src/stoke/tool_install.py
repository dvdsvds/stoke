"""프로젝트 로컬 툴체인(.stoke/toolchains) 찾기."""
from pathlib import Path


def find_local_gcc_bin(project_root: Path) -> Path | None:
    """.stoke/toolchains/gcc-*/ 의 bin 폴더. 빌드가 쓰는 것(versions._detect_local)과 같은 순서로 선택."""
    from stoke.languages.c.versions import _detect_local

    install = _detect_local("c", project_root)
    return install.executable.parent if install is not None else None
