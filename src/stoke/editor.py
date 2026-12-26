"""에디터 설정 파일.

stoke init은 없는 파일만 만듦. 그 뒤 configure 때마다 c_cpp_properties.json의 "stoke" 구성만 갱신.
"""
import json
import sys
from pathlib import Path

EDITORS = ("vscode", "vim", "none")

_CLANGD = """\
# clangd. compile_commands.json is written by stoke.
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


_PROPERTIES = ".vscode/c_cpp_properties.json"


def _workspace_path(root: Path, path: Path) -> str:
    """프로젝트 안의 경로는 ${workspaceFolder} 기준 (폴더를 옮겨도 동작)."""
    if path.is_relative_to(root):
        return "/".join(["${workspaceFolder}", *path.relative_to(root).parts])
    return path.as_posix()


def _stoke_configuration(root: Path, settings: dict, current: dict) -> dict:
    """current에서 stoke가 관리하는 항목만 바꾼 구성. 그 밖의 항목은 유지."""
    updated = dict(current)
    if (root / "compile_commands.json").is_file():
        updated["compileCommands"] = "${workspaceFolder}/compile_commands.json"
    else:
        updated.pop("compileCommands", None)
    # compile_commands.json에는 헤더가 없으므로 헤더는 아래 값을 씀
    updated["includePath"] = [_workspace_path(root, path) for path in settings["includes"]]
    updated["defines"] = settings["defines"]
    if settings["compiler"]:
        updated["compilerPath"] = settings["compiler"]
    for language, key, prefix in (("CXX", "cppStandard", "c++"), ("C", "cStandard", "c")):
        if standard := settings["standards"].get(language):
            updated[key] = prefix + ("89" if prefix + standard == "c90" else standard)
    return updated


def sync_editor_files(root: Path, settings: dict, notify: bool = False) -> None:
    """의존성의 include 경로를 VS Code에 알리고, 없는 설정 파일은 만듦 (.clangd 포함)."""
    clangd = root / ".clangd"
    if not clangd.exists():
        clangd.write_text(_CLANGD, encoding="utf-8")
        print("Created .clangd")

    path = root / _PROPERTIES
    exists = path.is_file()
    data = {"configurations": [{"name": "stoke"}], "version": 4}
    try:
        if exists:
            data = json.loads(path.read_text(encoding="utf-8-sig"))
        configurations = data["configurations"]
        index = next((i for i, c in enumerate(configurations) if c.get("name") == "stoke"), None)
    except (ValueError, KeyError, TypeError, AttributeError):   # 주석이 있는 JSON 등
        index = None
    if index is None:   # 사용자가 직접 만든 설정
        if notify:
            print(f'Note: {_PROPERTIES} has no "stoke" configuration that stoke can read, so it was left as is.')
        return
    updated = _stoke_configuration(root, settings, configurations[index])
    if exists and updated == configurations[index]:
        return
    configurations[index] = updated
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=4) + "\n", encoding="utf-8")
    print(f"{'Updated' if exists else 'Created'} {_PROPERTIES}")
