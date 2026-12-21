"""stoke init이 만드는 CMake 프로젝트 파일."""
from pathlib import Path

from stoke import project

_CMAKELISTS = """\
cmake_minimum_required(VERSION 3.20)
project(@NAME@ VERSION 0.1.0 LANGUAGES @LANGUAGE@)

set(CMAKE_@LANGUAGE@_STANDARD @STANDARD@)
set(CMAKE_@LANGUAGE@_STANDARD_REQUIRED ON)
set(CMAKE_@LANGUAGE@_EXTENSIONS OFF)

# 'stoke add' lists libraries below. They are linked to every target declared after them.
include(.stoke/stoke.cmake)

# Builds src/main as the program, the rest of src/ as a library, and each file in tests/ as a test.
stoke_project()
"""

_SOURCES = {
    "cpp": {
        "src/main.cpp":
            '#include <iostream>\n\n'
            'int main() {\n    std::cout << "Hello from stoke!" << std::endl;\n    return 0;\n}\n',
    },
    "c": {
        "src/main.c":
            '#include <stdio.h>\n\n'
            'int main(void) {\n    puts("Hello from stoke!");\n    return 0;\n}\n',
    },
}


def write_project(root: Path, name: str, language: str, standard: str) -> None:
    """CMakeLists.txt, include/, src/, tests/ 생성. 이미 있는 소스는 건드리지 않음."""
    cmake_language = "CXX" if language == "cpp" else "C"
    number = standard.removeprefix("c++").removeprefix("c")
    number = "90" if number == "89" else number

    cmakelists = _CMAKELISTS
    for key, value in (("@NAME@", name), ("@LANGUAGE@", cmake_language),
                       ("@STANDARD@", number), ("@EXT@", language)):
        cmakelists = cmakelists.replace(key, value)
    root.mkdir(parents=True, exist_ok=True)
    (root / "CMakeLists.txt").write_text(cmakelists, encoding="utf-8")

    # 이미 소스가 있는 폴더(기존 코드)에는 예시 파일을 섞지 않음
    if not any((root / "src").rglob("*.*")):
        for relative, content in _SOURCES[language].items():
            path = root / relative.replace("@NAME@", name)
            path.parent.mkdir(parents=True, exist_ok=True)
            if not path.exists():
                path.write_text(content.replace("@NAME@", name), encoding="utf-8")
    for folder in ("include", "src", "tests"):
        (root / folder).mkdir(exist_ok=True)

    project.write_helper(root)
    project.ensure_gitignore(root)
