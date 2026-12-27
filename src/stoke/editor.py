"""에디터 설정 파일.

코드 분석은 clangd가 compile_commands.json을 읽어서 함. stoke는 없는 파일만 만듦.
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


# clangd가 gcc/g++에 헤더 위치를 물어볼 수 있게 허용 (MinGW의 표준 헤더를 찾는 데 필요)
_QUERY_DRIVER = "--query-driver=**/*g++*,**/*gcc*,**/c++,**/cc"


def _vscode_files(name: str) -> dict[str, dict]:
    program = f"${{workspaceFolder}}/.stoke/build/debug/{name}" + (".exe" if sys.platform == "win32" else "")
    return {
        # 자동완성은 clangd, 디버깅은 C/C++ 확장 (launch.json의 cppdbg)
        ".vscode/settings.json": {
            "C_Cpp.intelliSenseEngine": "disabled",
            "clangd.arguments": [_QUERY_DRIVER, "--header-insertion=never"],   # 자동완성 때 #include를 덧붙이지 않음
            "editor.inlayHints.enabled": "off",   # clangd가 코드 사이에 끼워 보여 주는 회색 글자
        },
        ".vscode/extensions.json": {
            "recommendations": ["llvm-vs-code-extensions.vscode-clangd", "ms-vscode.cpptools"],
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


def update_vscode_settings(root: Path, name: str) -> None:
    """stoke reload: .vscode가 있는 프로젝트의 settings.json에 빠진 항목만 추가. 이미 있는 값은 유지."""
    if not (root / ".vscode").is_dir():
        return
    files = _vscode_files(name)
    path = root / ".vscode/settings.json"
    if path.is_file():
        wanted = files[".vscode/settings.json"]
        try:
            current = json.loads(path.read_text(encoding="utf-8-sig"))
            missing = {key: value for key, value in wanted.items() if key not in current}
        except (ValueError, TypeError):   # 주석이 있는 JSON 등
            print(f"Note: stoke can't read .vscode/settings.json, so add these by hand: {json.dumps(wanted)}")
            return
        if missing:
            path.write_text(json.dumps({**current, **missing}, indent=4, ensure_ascii=False) + "\n", encoding="utf-8")
            print("Updated .vscode/settings.json")
    for relative in (".vscode/settings.json", ".vscode/extensions.json"):
        if not (root / relative).exists():
            (root / relative).write_text(json.dumps(files[relative], indent=4) + "\n", encoding="utf-8")
            print(f"Created {relative}")


def ensure_clangd(root: Path) -> None:
    """새로 clone했거나 이전 버전이 만든 프로젝트에 .clangd가 없으면 만듦."""
    clangd = root / ".clangd"
    if not clangd.exists():
        clangd.write_text(_CLANGD, encoding="utf-8")
        print("Created .clangd")
