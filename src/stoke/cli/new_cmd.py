"""stoke new -- 서브디렉토리에 새 프로젝트를 만들고, 상위 CMakeLists.txt에 add_subdirectory 추가."""
from pathlib import Path

from stoke import project
from stoke.cli.utils import fail
from stoke.init import cmd_init_noninteractive


def cmd_new(name: str, language: str | None, version: str | None) -> None:
    parent = Path.cwd()
    if (parent / name).exists():
        fail(f"'{parent / name}' already exists")
    # 이름 검증은 init이 하며, 실패하면 폴더를 만들기 전에 끝남
    cmd_init_noninteractive(language=language, project_name=name, standard=version, create_dir=True)

    if (parent / "CMakeLists.txt").is_file():
        project.add_subdirectory(parent, name)
        print(f"Added add_subdirectory({name}) to {parent / 'CMakeLists.txt'}")
