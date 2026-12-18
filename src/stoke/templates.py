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

# Everything in src/ except main goes into a library that the tests can link.
file(GLOB_RECURSE sources CONFIGURE_DEPENDS src/*.@EXT@)
list(FILTER sources EXCLUDE REGEX "/src/main\\\\.@EXT@$")
if(sources)
  add_library(@NAME@_core STATIC ${sources})
  target_include_directories(@NAME@_core PUBLIC include)
else()
  add_library(@NAME@_core INTERFACE)
  target_include_directories(@NAME@_core INTERFACE include)
endif()

add_executable(@NAME@ src/main.@EXT@)
target_link_libraries(@NAME@ PRIVATE @NAME@_core)

option(BUILD_TESTING "Build the tests" ON)
if(BUILD_TESTING)
  enable_testing()
  file(GLOB tests CONFIGURE_DEPENDS tests/*.@EXT@)
  foreach(source IN LISTS tests)
    get_filename_component(test ${source} NAME_WE)
    add_executable(@NAME@_${test} ${source})
    target_link_libraries(@NAME@_${test} PRIVATE @NAME@_core)
    add_test(NAME @NAME@_${test} COMMAND @NAME@_${test})
  endforeach()
endif()
"""

_SOURCES = {
    "cpp": {
        "include/@NAME@/greet.hpp":
            "#pragma once\n\n#include <string>\n\nstd::string greet(const std::string& name);\n",
        "src/greet.cpp":
            '#include "@NAME@/greet.hpp"\n\n'
            'std::string greet(const std::string& name) {\n    return "Hello from " + name + "!";\n}\n',
        "src/main.cpp":
            '#include <iostream>\n\n#include "@NAME@/greet.hpp"\n\n'
            'int main() {\n    std::cout << greet("stoke") << std::endl;\n    return 0;\n}\n',
        "tests/test_greet.cpp":
            '#include "@NAME@/greet.hpp"\n\n'
            'int main() {\n    return greet("test") == "Hello from test!" ? 0 : 1;\n}\n',
    },
    "c": {
        "include/@NAME@/greet.h":
            "#pragma once\n\nconst char *greeting(void);\n",
        "src/greet.c":
            '#include "@NAME@/greet.h"\n\nconst char *greeting(void) {\n    return "Hello from stoke!";\n}\n',
        "src/main.c":
            '#include <stdio.h>\n\n#include "@NAME@/greet.h"\n\n'
            'int main(void) {\n    puts(greeting());\n    return 0;\n}\n',
        "tests/test_greet.c":
            '#include <string.h>\n\n#include "@NAME@/greet.h"\n\n'
            'int main(void) {\n    return strcmp(greeting(), "Hello from stoke!") == 0 ? 0 : 1;\n}\n',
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
    for folder in ("include", "src"):
        (root / folder).mkdir(exist_ok=True)

    project.write_helper(root)
    project.ensure_gitignore(root)
