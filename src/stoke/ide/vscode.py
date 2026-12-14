"""VSCode .vscode/settings.json 관리 -- 프로젝트별 IDE 설정 자동 생성/병합."""

import json
import platform
import re
import sys
from pathlib import Path
from stoke.ide import write_if_changed

# stoke가 관리하는 키 목록 (프로젝트 폴더 settings.json)
STOKE_MANAGED_KEYS_PROJECT = {
    "files.exclude",
}

# 병합 시 값을 통째로 덮어쓰지 않고 nested dict로 합쳐야 하는 키
# (그렇지 않으면 사용자가 직접 추가한 files.exclude 항목 등이 매 빌드마다 사라짐)
_DEEP_MERGE_KEYS = {"files.exclude", "search.exclude", "files.watcherExclude"}

# VSCode settings.json은 JSONC(주석 + trailing comma 허용)라 표준 json.loads가
# 실패할 수 있음. 실패 시 기존 설정을 통째로 버리면 사용자 설정이 날아가므로
# 주석/trailing comma를 제거한 뒤 다시 시도한다.
def _strip_jsonc(text: str) -> str:
    result = []
    in_string = False
    escape = False
    i = 0
    length = len(text)
    while i < length:
        ch = text[i]
        if in_string:
            result.append(ch)
            if escape:
                escape = False
            elif ch == "\\":
                escape = True
            elif ch == '"':
                in_string = False
            i += 1
            continue
        if ch == '"':
            in_string = True
            result.append(ch)
            i += 1
            continue
        if ch == "/" and i + 1 < length and text[i + 1] == "/":
            while i < length and text[i] not in "\r\n":
                i += 1
            continue
        if ch == "/" and i + 1 < length and text[i + 1] == "*":
            i += 2
            while i + 1 < length and not (text[i] == "*" and text[i + 1] == "/"):
                i += 1
            i += 2
            continue
        result.append(ch)
        i += 1
    stripped = "".join(result)
    # trailing comma 제거: , 다음에 공백/개행만 있고 } 또는 ]가 오는 경우
    return re.sub(r",(\s*[}\]])", r"\1", stripped)


def _load_existing(path: Path) -> dict:
    """기존 settings.json 로드. 파싱 실패 시 원본을 .bak으로 백업하고 빈 dict 반환."""
    if not path.exists():
        return {}
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return {}
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    try:
        return json.loads(_strip_jsonc(text))
    except json.JSONDecodeError:
        backup_path = path.with_suffix(path.suffix + ".bak")
        try:
            backup_path.write_text(text, encoding="utf-8")
            print(
                f"Warning: could not parse {path}, backed up to {backup_path} "
                f"before regenerating it.",
                file=sys.stderr,
            )
        except OSError as e:
            print(f"Warning: could not parse {path} and failed to back it up: {e}", file=sys.stderr)
        return {}


def _merge_stoke_keys(existing: dict, stoke_config: dict) -> dict:
    """기존 설정을 유지하면서 stoke 관리 키만 갱신 (dict 값은 nested key 단위로 병합)."""
    result = dict(existing)
    for key, value in stoke_config.items():
        if key in _DEEP_MERGE_KEYS and isinstance(value, dict) and isinstance(result.get(key), dict):
            merged_nested = dict(result[key])
            merged_nested.update(value)
            result[key] = merged_nested
        else:
            result[key] = value
    return result

def write_project_settings(
    project_root: Path,
    settings: dict,
) -> tuple[Path, bool]:
    """프로젝트 폴더의 .vscode/settings.json 생성/병합. 반환: (파일 경로, 변경 여부)."""
    vscode_dir = project_root / ".vscode"
    vscode_dir.mkdir(exist_ok=True)
    settings_path = vscode_dir / "settings.json"
    existing = _load_existing(settings_path)
    merged = _merge_stoke_keys(existing, settings)

    new_content = json.dumps(merged, indent=2, ensure_ascii=False) + "\n"

    changed = write_if_changed(settings_path, new_content)
    return settings_path, changed

def _stoke_vscode_excludes() -> dict:
    return {
        "files.exclude": {"**/.stoke": True},
        "search.exclude": {"**/.stoke": True},
        "files.watcherExclude": {"**/.stoke/**": True},
    }

# 재귀 스캔 시 제외할 폴더들
EXCLUDED_DIRS = {
    ".stoke",
    ".git",
    "build",
    "dist",
    ".idea",
    ".vscode",
}

def _intellisense_mode(compiler_family: str | None) -> str:
    """VSCode C/C++ 확장의 intelliSenseMode: "<os>-<compiler>-<arch>" 형식."""
    if sys.platform == "win32":
        os_name = "windows"
    elif sys.platform == "darwin":
        os_name = "macos"
    else:
        os_name = "linux"

    if compiler_family == "msvc":
        compiler_tag = "msvc"
    elif compiler_family == "clang":
        compiler_tag = "clang"
    else:
        compiler_tag = "gcc"

    machine = platform.machine().lower()
    arch = "arm64" if machine in ("arm64", "aarch64") else "x64"

    return f"{os_name}-{compiler_tag}-{arch}"

def make_cpp_settings(
    language: str,
    standard: str,
    compiler_path: str | None = None,
    compiler_family: str | None = None,
) -> dict:
    """VSCode C/C++ 확장용 c_cpp_properties.json 설정."""
    config = {
        "name": "stoke",
        "compileCommands": "${workspaceFolder}/compile_commands.json",
        "intelliSenseMode": _intellisense_mode(compiler_family),
    }
    if compiler_path:
        config["compilerPath"] = compiler_path.replace("\\", "/")

    # 표준 매핑 (c17, c++17 형식 → VSCode 형식)
    if language == "c":
        config["cStandard"] = standard or "c17"
        config["cppStandard"] = "c++17"  # 기본값
    elif language == "cpp":
        config["cStandard"] = "c17"  # 기본값
        config["cppStandard"] = standard or "c++17"

    return {
        "configurations": [config],
        "version": 4,
    }

def write_cpp_properties(project_root: Path, settings: dict) -> tuple[Path, bool]:
    """c_cpp_properties.json 저장. 반환: (파일 경로, 실제 변경 여부)"""
    import json
    vscode_dir = project_root / ".vscode"
    vscode_dir.mkdir(exist_ok=True)
    settings_path = vscode_dir / "c_cpp_properties.json"
    new_content = json.dumps(settings, indent=4) + "\n"

    changed = write_if_changed(settings_path, new_content)
    return settings_path, changed

def find_stoke_projects(root: Path) -> list[Path]:
    """root 아래에서 stoke.toml이 있는 폴더들을 재귀 탐색 (EXCLUDED_DIRS는 스캔 안 함)."""
    projects = []

    def walk(current: Path):
        # 현재 폴더에 stoke.toml 있으면 등록
        if (current / "stoke.toml").is_file():
            projects.append(current)
            # stoke 프로젝트 발견하면 그 하위는 스캔 안 함
            # (프로젝트 안에 다른 프로젝트가 있는 경우는 드물고,
            #  있어도 별도로 관리하는 게 나음)
            return

        # 하위 폴더 탐색
        try:
            for entry in current.iterdir():
                if not entry.is_dir():
                    continue
                if entry.name in EXCLUDED_DIRS:
                    continue
                walk(entry)
        except (OSError, PermissionError):
            pass

    walk(root)
    return projects


def make_project_settings() -> dict:
    """프로젝트 폴더의 .vscode/settings.json 기본 설정 (.stoke/ 감시 제외)."""
    return _stoke_vscode_excludes()

def make_workspace_file(project_paths: list[Path], workspace_root: Path) -> dict:
    """VSCode multi-root workspace 파일 (.code-workspace) 내용 생성."""
    folders = []
    for project_path in project_paths:
        try:
            rel_path = project_path.relative_to(workspace_root)
            folders.append({
                "name": project_path.name,
                "path": str(rel_path).replace("\\", "/"),
            })
        except ValueError:
            # workspace_root의 하위가 아니면 절대 경로
            folders.append({
                "name": project_path.name,
                "path": str(project_path).replace("\\", "/"),
            })

    return {
        "folders": folders,
        "settings": {},
    }


def write_workspace_file(workspace_root: Path, workspace_content: dict) -> Path:
    """.code-workspace 파일 저장 (파일 이름은 workspace_root의 폴더 이름 사용)."""
    import json

    workspace_name = workspace_root.name
    workspace_path = workspace_root / f"{workspace_name}.code-workspace"

    workspace_path.write_text(
        json.dumps(workspace_content, indent=4) + "\n",
        encoding="utf-8",
    )
    return workspace_path
