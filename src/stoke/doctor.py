"""stoke doctor -- 빠르고 읽기 전용인 환경 진단 (stoke build처럼 실제로 설치/컴파일하지 않음)."""
import shutil
from dataclasses import dataclass
from pathlib import Path

from stoke.lock import load_lock

@dataclass
class CheckResult:
    level: str  # "ok" | "warn" | "error"
    message: str

def _check_sources(target, project_root: Path) -> list[CheckResult]:
    if not target.sources or target.build_system:
        return []
    include = [p for p in target.sources if not p.startswith("!")]
    if any(list(project_root.glob(pattern)) for pattern in include):
        return []
    return [CheckResult("warn", f"sources {target.sources} match no files")]

def _check_lock_and_compiler(config, target) -> list[CheckResult]:
    if target.build_system:
        if shutil.which(target.build_system) is None:
            return [CheckResult("error", f"'{target.build_system}' not found in PATH")]
        return [CheckResult("ok", f"{target.build_system} found")]

    lock = load_lock(config.config_path.parent, config.project.lock_mode)
    if lock is None:
        return [CheckResult("warn", "no lock file found -- run 'stoke build' once to create it")]

    results = [CheckResult("ok", "lock file found")]
    locked = getattr(lock, target.language)
    if locked is None:
        results.append(CheckResult("warn", "no locked compiler found -- run 'stoke build' once"))
    elif locked.executable and not Path(locked.executable).exists() and shutil.which(locked.executable) is None:
        results.append(CheckResult("error", f"locked compiler not found: {locked.executable}"))
    else:
        results.append(CheckResult("ok", f"compiler: {locked.compiler} {locked.version}"))
    return results

def _check_gitignore(config) -> list[CheckResult]:
    if config.project.lock_mode != "commit":
        return []
    project_root = config.config_path.parent
    gitignore = project_root / ".gitignore"
    if not gitignore.is_file():
        return []
    try:
        lines = [l.strip() for l in gitignore.read_text(encoding="utf-8").splitlines()]
    except OSError:
        return []
    if any(l in ("stoke.lock", "*.lock") for l in lines if l and not l.startswith("#")):
        return [CheckResult(
            "warn",
            "lock_mode is 'commit' but .gitignore appears to ignore stoke.lock -- "
            "teammates/CI won't get the same reproducible build",
        )]
    return []

def run_checks(config, target) -> list[CheckResult]:
    project_root = config.config_path.parent
    results = []
    results.extend(_check_sources(target, project_root))
    results.extend(_check_lock_and_compiler(config, target))
    results.extend(_check_gitignore(config))
    return results
