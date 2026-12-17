"""stoke doctor -- 아무것도 빌드하지 않는 읽기 전용 환경 진단."""
import json
import shutil
import sys

from stoke import project
from stoke.cli.utils import find_root_or_exit
from stoke.languages.c.versions import find_compiler
from stoke.lock import load_lock

_ICON = {"ok": "✓", "warn": "!", "error": "✗"}
_ASCII_ICON = {"ok": "OK", "warn": "!", "error": "X"}


def _icons() -> dict:
    """콘솔 인코딩(예: cp949)이 기호를 못 쓰면 ASCII로."""
    try:
        "".join(_ICON.values()).encode(sys.stdout.encoding or "ascii")
    except (UnicodeEncodeError, LookupError):
        return _ASCII_ICON
    return _ICON


def _run_checks(root) -> list[tuple[str, str]]:
    results = []
    for tool in ("cmake", "ctest"):
        results.append(("ok", f"{tool} found") if shutil.which(tool) else ("error", f"'{tool}' not found in PATH"))

    for language, kind in (("C", "c"), ("CXX", "cpp")):
        if language not in project.languages(root):
            continue
        compiler = find_compiler(kind, project_root=root) or find_compiler(kind, compiler_family="msvc")
        if compiler is None:
            results.append(("error", f"no {language} compiler found"))
        else:
            results.append(("ok", f"{language} compiler: {compiler.family} {compiler.version}"))

    wanted = project.packages(root)
    missing = sorted(set(wanted) - set(load_lock(root)))
    if missing:
        results.append(("warn", f"not in stoke.lock: {', '.join(missing)} -- run 'stoke build'"))
    elif wanted:
        results.append(("ok", "stoke.lock matches CMakeLists.txt"))
    return results


def cmd_doctor(json_output: bool = False) -> None:
    root = find_root_or_exit()
    results = _run_checks(root)
    errors = sum(1 for level, _ in results if level == "error")
    warnings = sum(1 for level, _ in results if level == "warn")
    name = project.project_name(root)

    if json_output:
        print(json.dumps({
            "project": name,
            "checks": [{"level": level, "message": message} for level, message in results],
            "error_count": errors,
            "warning_count": warnings,
        }, indent=2))
        sys.exit(1 if errors else 0)

    print(f"Checking '{name}'...\n")
    icons = _icons()
    for level, message in results:
        print(f"  [{icons[level]}] {message}")
    print()
    print("Everything looks good." if not errors and not warnings else f"{errors} error(s), {warnings} warning(s).")
    sys.exit(1 if errors else 0)
