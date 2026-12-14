import tomllib
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from stoke import __version__

@dataclass
class CLock:
    compiler: str      # "gcc"
    version: str       # "15.2.0"
    executable: str
    standard: str      # "c17"
    def to_toml_section(self) -> str:
        escaped = self.executable.replace("\\", "\\\\")
        return f'[c]\ncompiler = "{self.compiler}"\nversion = "{self.version}"\nexecutable = "{escaped}"\nstandard = "{self.standard}"\n\n'
    @classmethod
    def from_dict(cls, d: dict) -> "CLock":
        if "version" not in d:
            raise KeyError("version")
        return cls(compiler=d.get("compiler", "gcc"), version=d["version"], executable=d.get("executable", ""), standard=d.get("standard", ""))

@dataclass
class CppLock:
    compiler: str      # "g++"
    version: str       # "15.2.0"
    executable: str
    standard: str      # "c++17"
    def to_toml_section(self) -> str:
        escaped = self.executable.replace("\\", "\\\\")
        return f'[cpp]\ncompiler = "{self.compiler}"\nversion = "{self.version}"\nexecutable = "{escaped}"\nstandard = "{self.standard}"\n\n'
    @classmethod
    def from_dict(cls, d: dict) -> "CppLock":
        if "version" not in d:
            raise KeyError("version")
        return cls(compiler=d.get("compiler", "g++"), version=d["version"], executable=d.get("executable", ""), standard=d.get("standard", ""))

@dataclass
class LockFile:
    c: CLock | None
    cpp: CppLock | None
    created_at: str
    stoke_version: str
    packages: dict[str, dict[str, str]]  # 이름 -> {"version", "sha256"}

def _lock_path(project_root: Path, lock_mode: str) -> Path:
    """lock_mode에 따라 lock 파일 경로 결정."""
    if lock_mode == "commit":
        return project_root / "stoke.lock"
    elif lock_mode == "local":
        return project_root / ".stoke" / "lock.toml"
    else:
        raise ValueError(f"Unknown lock_mode: {lock_mode}")

def _parse_section(data: dict, key: str, cls, path: Path):
    if key not in data:
        return None
    try:
        return cls.from_dict(data[key])
    except KeyError as e:
        raise ValueError(f"Invalid lock file at {path}: missing {key}.{e.args[0]}")

def load_lock(project_root: Path, lock_mode: str) -> LockFile | None:
    """lock 파일 읽기. 없으면 None."""
    path = _lock_path(project_root, lock_mode)
    if not path.exists():
        return None

    with open(path, "rb") as f:
        data = tomllib.load(f)

    c_lock = _parse_section(data, "c", CLock, path)
    cpp_lock = _parse_section(data, "cpp", CppLock, path)
    meta = data.get("meta", {})

    return LockFile(
        c=c_lock,
        cpp=cpp_lock,
        created_at=meta.get("created_at", ""),
        stoke_version=meta.get("stoke_version", ""),
        packages=data.get("dependencies", {}),
    )

def save_lock(
    project_root: Path,
    lock_mode: str,
    c: CLock | None = None,
    cpp: CppLock | None = None,
    packages: dict[str, dict[str, str]] | None = None,
) -> tuple[Path, bool]:
    """lock 파일 쓰기. 반환: (저장된 경로, 실제로 내용이 바뀌어서 썼는지)."""
    path = _lock_path(project_root, lock_mode)
    path.parent.mkdir(parents=True, exist_ok=True)

    # 여러 타겟이 lock 파일 하나를 공유하므로, 호출자가 안 준 섹션은
    # 기존 lock 파일 값으로 채워서 다른 타겟 정보를 덮어쓰지 않게 함
    existing = load_lock(project_root, lock_mode)
    if existing is not None:
        c = c or existing.c
        cpp = cpp or existing.cpp
        if packages is None:
            packages = existing.packages

    content = ""
    if c is not None:
        content += c.to_toml_section()
    if cpp is not None:
        content += cpp.to_toml_section()
    for name, info in sorted((packages or {}).items()):
        content += f'[dependencies.{name}]\nversion = "{info["version"]}"\nsha256 = "{info["sha256"]}"\n\n'
    content += f'[meta]\nstoke_version = "{__version__}"\n'

    # 기존 내용이랑 같으면 write 스킵
    if path.exists() and path.read_text(encoding="utf-8") == content:
        return path, False

    path.write_text(content, encoding="utf-8")
    return path, True
