"""stoke init의 에디터 설정 파일. 이미 있는 파일은 건드리지 않음."""
import json
import sys
from pathlib import Path

EDITORS = ("vscode", "vim", "none")

_CLANGD = """\
# clangd (vim, neovim). compile_commands.json is written by 'stoke build'.
CompileFlags:
  CompilationDatabase: .
"""


def _vscode_files(name: str) -> dict[str, dict]:
    program = f"${{workspaceFolder}}/.stoke/build/debug/{name}" + (".exe" if sys.platform == "win32" else "")
    return {
        ".vscode/c_cpp_properties.json": {
            "configurations": [{
                "name": "stoke",
                "compileCommands": "${workspaceFolder}/compile_commands.json",
                "includePath": ["${workspaceFolder}/include"],   # 첫 빌드 전
            }],
            "version": 4,
        },
        ".vscode/tasks.json": {
            "version": "2.0.0",
            "tasks": [{
                "label": "stoke build", "type": "shell", "command": "stoke build",
                "group": {"kind": "build", "isDefault": True}, "problemMatcher": ["$gcc"],
            }],
        },
        ".vscode/launch.json": {
            "version": "0.2.0",
            "configurations": [{
                "name": f"Debug {name}", "type": "cppdbg", "request": "launch", "program": program,
                "cwd": "${workspaceFolder}", "preLaunchTask": "stoke build",
                "MIMode": "lldb" if sys.platform == "darwin" else "gdb",
            }],
        },
    }


def write_editor_files(root: Path, name: str, editor: str) -> None:
    if editor == "vscode":
        files = {path: json.dumps(data, indent=4) + "\n" for path, data in _vscode_files(name).items()}
    elif editor == "vim":
        files = {".clangd": _CLANGD}
    else:
        return
    for relative, content in files.items():
        path = root / relative
        if not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
            print(f"Created {relative}")
