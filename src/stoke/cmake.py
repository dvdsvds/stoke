"""cmake / ctest 호출."""
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import threading
import time
from pathlib import Path

from stoke import __version__, editor, lock, progress, project, utf8_make
from stoke.languages.c.versions import find_compiler
from stoke.runtime_env import compiler_runtime_env
from stoke.tool_install import find_local_gcc_bin

_BUILD_TYPES = {"debug": "Debug", "release": "Release"}


def build_type(profile: str) -> str:
    """'debug' -> 'Debug'. 그 외 이름은 CMake 빌드 타입 그대로 (RelWithDebInfo 등)."""
    return _BUILD_TYPES.get(profile, profile)


def build_dir(root: Path, profile: str) -> Path:
    return root / ".stoke" / "build" / profile.lower()


def _stoke_command() -> str:
    """.stoke/stoke.cmake가 다시 부를 stoke (CMake 리스트 형식)."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).as_posix()
    return f"{Path(sys.executable).as_posix()};-m;stoke"


def _safe_print(text: str) -> None:
    """콘솔 인코딩이 못 쓰는 문자는 대체 문자로."""
    encoding = sys.stdout.encoding or "utf-8"
    print(text.encode(encoding, errors="replace").decode(encoding), end="" if text.endswith("\n") else "\n")


def _toolchain(root: Path, directory: Path) -> tuple[list[str], Path | None]:
    """첫 configure에 넘길 generator/컴파일러 인자와 컴파일러 bin 폴더.

    Windows의 CMake 기본값은 Visual Studio/NMake라서 gcc만 있으면 실패하므로 gcc를 직접 지정.
    사용자가 환경변수로 골랐거나 gcc가 없으면 CMake에 맡김.
    """
    user_choice = ("CMAKE_GENERATOR", "CMAKE_TOOLCHAIN_FILE", "CC", "CXX")
    local = find_local_gcc_bin(root)
    if (any(os.environ.get(v) for v in user_choice)
            or (directory / "CMakeCache.txt").exists()
            or (sys.platform != "win32" and local is None)):
        return [], None

    found = {
        var: find_compiler(kind, compiler_family="gcc", project_root=root)
        for var, kind in (("CMAKE_C_COMPILER", "c"), ("CMAKE_CXX_COMPILER", "cpp"))
    }
    found = {var: c for var, c in found.items() if c is not None}
    if not found:
        return [], None
    bin_dir = next(iter(found.values())).executable.parent

    args = []
    if shutil.which("ninja"):
        args = ["-G", "Ninja"]
    elif sys.platform == "win32":
        make = shutil.which("mingw32-make", path=str(bin_dir)) or shutil.which("mingw32-make")
        if make is None:
            return [], None
        args = ["-G", "MinGW Makefiles", f"-DCMAKE_MAKE_PROGRAM={Path(make).as_posix()}"]
    args += [f"-D{var}={c.executable.as_posix()}" for var, c in found.items()]
    return args, bin_dir


def _make_program(directory: Path) -> str | None:
    """CMakeCache에 기록된 make/ninja."""
    cache = directory / "CMakeCache.txt"
    text = cache.read_text(encoding="utf-8", errors="replace") if cache.is_file() else ""
    match = re.search(r"^CMAKE_MAKE_PROGRAM:[A-Z]+=(.+)$", text, re.MULTILINE)
    return match.group(1).strip() if match else None


def _utf8_make_args(root: Path, directory: Path, toolchain_args: list[str]) -> list[str]:
    """경로에 한글 등이 있고 MinGW Makefiles를 쓰면 UTF-8 make를 쓰게 하는 인자.

    이미 configure한 빌드 폴더도 CMakeCache에 기록된 make를 바꿈.
    """
    if not utf8_make.is_needed(root, directory):
        return []
    prefix = "-DCMAKE_MAKE_PROGRAM="
    make = next((a[len(prefix):] for a in toolchain_args if a.startswith(prefix)), None)
    if make is None and _generator(directory) == "MinGW Makefiles":
        make = _make_program(directory)
    if make is None:
        return []
    return [prefix + utf8_make.prepare(Path(make)).as_posix()]


def run_env(directory: Path) -> dict | None:
    """CMakeCache에 기록된 컴파일러의 bin을 PATH에 얹음."""
    cache = directory / "CMakeCache.txt"
    if not cache.exists():
        return None
    text = cache.read_text(encoding="utf-8", errors="replace")
    for var in ("CMAKE_CXX_COMPILER", "CMAKE_C_COMPILER"):
        match = re.search(rf"^{var}:[A-Z]+=(.+)$", text, re.MULTILINE)
        if match and Path(match.group(1).strip()).is_file():
            return compiler_runtime_env(Path(match.group(1).strip()).parent)
    return None


def _drop_unfinished_cache(directory: Path) -> None:
    """configure가 실패해서 남은 CMakeCache.txt는 generator를 못 바꾸게 막으므로 삭제."""
    cache = directory / "CMakeCache.txt"
    generated = ("build.ninja", "Makefile", "*.sln", "*.slnx")
    if cache.exists() and not any(any(directory.glob(p)) for p in generated):
        cache.unlink()


def _require(tool: str) -> str:
    path = shutil.which(tool)
    if path is None:
        raise RuntimeError(f"{tool} not found in PATH.\n  Install CMake: https://cmake.org/download/")
    return path


def _reply(directory: Path, kind: str) -> dict | None:
    """configure가 남긴 CMake file API 응답."""
    reply = directory / ".cmake" / "api" / "v1" / "reply"
    indexes = sorted(reply.glob("index-*.json"))
    if not indexes:
        return None
    index = json.loads(indexes[-1].read_text(encoding="utf-8"))
    name = next((o["jsonFile"] for o in index["objects"] if o["kind"] == kind), None)
    return json.loads((reply / name).read_text(encoding="utf-8")) if name else None


def _stamp(directory: Path) -> Path:
    return directory / "stoke" / "configured.json"


def _configure_settings() -> dict:
    """파일 말고 configure 결과를 바꾸는 것."""
    names = ("CC", "CXX", "CFLAGS", "CXXFLAGS", "LDFLAGS")
    return {"stoke": __version__,
            "env": {k: v for k, v in sorted(os.environ.items()) if k in names or k.startswith("CMAKE_")}}


def _mtime(path: str) -> int | None:
    try:
        return os.stat(path).st_mtime_ns
    except OSError:
        return None


def remove_tree(path: Path) -> None:
    """shutil.rmtree + 읽기 전용 파일. git은 .git/objects를 읽기 전용으로 만들고, Windows는 그런 파일을 못 지움."""
    def retry(function, failed, error):
        try:
            os.chmod(failed, stat.S_IWRITE)
        except OSError:
            pass
        function(failed)   # 다른 이유로 못 지우면 여기서 다시 예외

    if sys.version_info >= (3, 12):
        shutil.rmtree(path, onexc=retry)
    else:
        shutil.rmtree(path, onerror=retry)


def _is_configured(directory: Path) -> bool:
    """마지막으로 성공한 configure 뒤에 읽은 파일과 설정이 그대로인지.

    src/나 tests/에 추가되거나 지워진 파일은 cmake --build가 확인함 (CONFIGURE_DEPENDS).
    """
    try:
        stamp = json.loads(_stamp(directory).read_text(encoding="utf-8"))
        return (stamp["settings"] == _configure_settings()
                and (directory / "CMakeCache.txt").is_file()
                and all(_mtime(path) == mtime for path, mtime in stamp["files"].items()))
    except (OSError, ValueError, KeyError):
        return False


def _save_stamp(root: Path, directory: Path, started: int) -> None:
    data = _reply(directory, "cmakeFiles")
    if data is None:   # file API가 없는 CMake: 매번 configure
        return
    source = Path(data["paths"]["source"])
    inputs = [source / i["path"] for i in data["inputs"] if not i.get("isGenerated") and not i.get("isCMake")]
    files = {str(path): _mtime(str(path)) for path in inputs}
    if any(mtime is None or mtime >= started for mtime in files.values()):
        return   # configure 중에 고친 파일은 반영됐는지 알 수 없음
    files[str(lock.lock_path(root))] = _mtime(str(lock.lock_path(root)))   # configure가 직접 쓰기도 함
    path = _stamp(directory)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"settings": _configure_settings(), "files": files}), encoding="utf-8")


def configure(root: Path, profile: str = "debug", force: bool = False,
              reuse: bool = False) -> tuple[subprocess.CompletedProcess, Path, dict]:
    """cmake configure만 실행. (결과, 빌드 폴더, 환경변수) 반환. reuse=True면 바뀐 것이 없을 때 건너뜀."""
    cmake = _require("cmake")
    directory = build_dir(root, profile)
    if force and directory.exists():
        remove_tree(directory)
    directory.mkdir(parents=True, exist_ok=True)
    for change in project.migrate(root):   # 이전 버전 stoke init이 만든 CMakeLists.txt
        print(f"Updated CMakeLists.txt: {change}")
    project.write_helper(root)   # 새로 clone했거나 stoke를 업데이트한 경우
    _drop_unfinished_cache(directory)
    toolchain_args, bin_dir = _toolchain(root, directory)
    env = (compiler_runtime_env(bin_dir) if bin_dir else run_env(directory)) or dict(os.environ)
    env["STOKE_COMMAND"] = _stoke_command()

    make_args = _utf8_make_args(root, directory, toolchain_args)
    make_changed = bool(make_args) and make_args[0].split("=", 1)[1] != _make_program(directory)
    if reuse and not make_changed and _is_configured(directory):
        _sync_editor(root, directory, profile)
        return subprocess.CompletedProcess([], 0, "", ""), directory, env
    _stamp(directory).unlink(missing_ok=True)

    # CMake file API: configure가 타겟 목록과 읽은 파일 목록을 JSON으로 남기게 함
    query = directory / ".cmake" / "api" / "v1" / "query"
    query.mkdir(parents=True, exist_ok=True)
    (query / "codemodel-v2").touch()
    (query / "cmakeFiles-v1").touch()

    sys.stdout.flush()
    command = [
        cmake, "-S", str(root), "-B", str(directory),
        f"-DCMAKE_BUILD_TYPE={build_type(profile)}", "-DCMAKE_EXPORT_COMPILE_COMMANDS=ON",
        *toolchain_args,
        *make_args,
    ]
    started = time.time_ns()
    with utf8_make.console(command, root, directory) as (command, options):
        proc = _run_configure(command, env, options)
    if proc.returncode != 0:
        _drop_unfinished_cache(directory)
    else:
        _save_stamp(root, directory, started)
        _sync_editor(root, directory, profile, notify=True)
    return proc, directory, env


def _compile_settings(root: Path, directory: Path, profile: str) -> dict:
    """프로젝트 타겟을 컴파일할 때 쓰는 include 경로, define, 컴파일러, 언어 표준."""
    includes, defines, standards = {root / "include": None}, {}, {}   # dict: 순서를 지키는 집합
    codemodel = _reply(directory, "codemodel")
    if codemodel is not None:
        reply = directory / ".cmake" / "api" / "v1" / "reply"
        configurations = codemodel["configurations"]
        wanted = build_type(profile)
        configuration = next((c for c in configurations if c["name"] == wanted), configurations[0])
        for entry in configuration["targets"]:
            data = json.loads((reply / entry["jsonFile"]).read_text(encoding="utf-8"))
            # 라이브러리 자신의 타겟은 제외 (내부용 경로). 프로젝트 타겟이 링크한 것의 경로는 모두 여기에 있음
            source = Path(data["paths"]["source"])
            if source.is_absolute() or source.parts[:1] == (".stoke",):
                continue
            for group in data.get("compileGroups", []):
                includes.update((Path(i["path"]), None) for i in group.get("includes", []))
                defines.update((d["define"], None) for d in group.get("defines", []))
                if standard := group.get("languageStandard", {}).get("standard"):
                    standards[group["language"]] = standard

    cache = directory / "CMakeCache.txt"
    text = cache.read_text(encoding="utf-8", errors="replace") if cache.is_file() else ""
    compiler = next((m.group(1).strip() for var in ("CMAKE_CXX_COMPILER", "CMAKE_C_COMPILER")
                     if (m := re.search(rf"^{var}:[A-Z]+=(.+)$", text, re.MULTILINE))), None)
    return {"includes": list(includes), "defines": list(defines), "standards": standards, "compiler": compiler}


def _sync_editor(root: Path, directory: Path, profile: str, notify: bool = False) -> None:
    """configure 결과를 에디터에 알림. 실패해도 빌드는 계속함."""
    try:
        # Visual Studio generator는 compile_commands.json을 만들지 않음
        commands = directory / "compile_commands.json"
        if commands.is_file():
            shutil.copyfile(commands, root / "compile_commands.json")
            project.ensure_gitignore(root)
        editor.sync_editor_files(root, _compile_settings(root, directory, profile), notify)
    except (OSError, ValueError, KeyError) as e:
        print(f"Warning: could not update the editor settings: {e}", file=sys.stderr)


def _run_configure(command: list[str] | str, env: dict, options: dict) -> subprocess.CompletedProcess:
    """cmake configure를 실행하며 현재 단계를 한 줄로 보여 줌. 출력은 모아서 반환."""
    env = {**env, progress.PIPE_ENV: "1"}   # cmake가 부르는 stoke cmake-deps의 다운로드 막대를 여기서 그림
    proc = subprocess.Popen(command, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            text=True, encoding="utf-8", errors="replace", **options)
    errors: list[str] = []
    reader = threading.Thread(target=lambda: errors.extend(proc.stderr), daemon=True)
    reader.start()
    status = progress.StatusLine()
    if not status.enabled:
        print("Configuring with CMake...", flush=True)
    status.show("Configuring...")
    output: list[str] = []
    for line in proc.stdout:
        if line.startswith(progress.MARKER):
            status.handle_marker(line)
            continue
        output.append(line)
        if line.startswith("-- "):
            status.show(f"Configuring: {line[3:].strip()}")
    proc.wait()
    reader.join()
    status.clear()
    return subprocess.CompletedProcess(command, proc.returncode, "".join(output), "".join(errors))


def _generator(directory: Path) -> str:
    cache = directory / "CMakeCache.txt"
    text = cache.read_text(encoding="utf-8", errors="replace") if cache.is_file() else ""
    match = re.search(r"^CMAKE_GENERATOR:INTERNAL=(.+)$", text, re.MULTILINE)
    return match.group(1).strip() if match else ""


# Make: "[ 50%] Building CXX object ...", Ninja: "[3/40] Building CXX object ..."
_STEP_RE = re.compile(r"^\[\s*(\d+)%\]|^\[(\d+)/(\d+)\]")
_MAKE_ERROR_RE = re.compile(r"^\S*make(?:\.exe)?(?:\[\d+\])?: \*\*\* (?:\[(.+?)\])?", re.IGNORECASE)
_NOISE_RE = re.compile(r"^\S*make(?:\.exe)?(?:\[\d+\])?: |^ninja: build stopped", re.IGNORECASE)
_WARNING_RE = re.compile(r":\d+(?::\d+)?: warning:|: warning [A-Z]+\d+:")


def _step_percent(match: re.Match) -> int:
    percent, done, total = match.groups()
    return int(percent) if percent else 100 * int(done) // max(1, int(total))


def _run_build(command: list[str] | str, env: dict, options: dict) -> bool:
    """cmake --build. 진행 막대를 한 줄에 그리고 끝나면 지움.
    실패하면 실패한 단계 줄을 빨간색으로, 그 아래에 오류를 보여 줌."""
    proc = subprocess.Popen(command, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            text=True, encoding="utf-8", errors="replace", **options)
    status = progress.StatusLine()
    percent = 0
    status.show(progress.bar(percent))
    lines: list[str] = []
    for line in proc.stdout:
        line = line.rstrip("\r\n")
        lines.append(line)
        if match := _STEP_RE.match(line):
            percent = max(percent, _step_percent(match))   # 병렬 빌드에서는 순서가 섞여 나옴
            status.show(progress.bar(percent))
    proc.wait()
    status.clear()
    if proc.returncode == 0:
        warnings = sum(1 for line in lines if _WARNING_RE.search(line))
        if warnings:
            print(f"{warnings} compiler warning{'s' if warnings != 1 else ''}. "
                  "See them with 'stoke build --force -v'.", flush=True)
        return True
    step, details = _build_failure(lines)
    if step:
        print(progress.red(step))
    for line in details:
        print(line)
    sys.stdout.flush()
    return False


def _build_failure(lines: list[str]) -> tuple[str | None, list[str]]:
    """실패한 단계 줄과 그 오류 줄들."""
    steps = [i for i, line in enumerate(lines) if _STEP_RE.match(line)]

    # Ninja: 실패한 단계 줄, "FAILED: <출력>", 컴파일 명령, 오류 순서
    failed = next((i for i, line in enumerate(lines) if line.startswith("FAILED: ")), None)
    if failed is not None:
        step = next((lines[i] for i in reversed(steps) if i < failed), None)
        details = []
        for line in lines[failed + 2:]:
            if _STEP_RE.match(line) or line.startswith("FAILED: ") or _NOISE_RE.match(line):
                break
            details.append(line)
        return step, details

    # Make: 단계 줄은 시작할 때 찍히고, 오류 다음에 "make[2]: *** [<출력>] Error 1"
    first_error = next((i for i, line in enumerate(lines) if _MAKE_ERROR_RE.match(line)), len(lines))
    output = None
    for line in lines[first_error:]:
        match = _MAKE_ERROR_RE.match(line)
        if match and match.group(1):
            # GNU make 4: "[build.make:79: CMakeFiles/app.dir/src/main.cpp.obj]"
            output = match.group(1).replace("\\", "/").rsplit(": ", 1)[-1]
            break
    start = None
    if output:
        start = next((i for i in reversed(steps) if output in lines[i].replace("\\", "/")
                      or lines[i].endswith(" " + output.rsplit("/", 1)[-1])), None)
    if start is None:
        start = next((i for i in reversed(steps) if i < first_error), None)
    begin = start + 1 if start is not None else 0
    details = [line for line in lines[begin:first_error]
               if not _STEP_RE.match(line) and not _NOISE_RE.match(line)]
    return (lines[start] if start is not None else None), details


def build(root: Path, profile: str = "debug", target: str | None = None,
          force: bool = False, verbose: bool = False) -> Path:
    """configure + build. 빌드 폴더를 반환."""
    proc, directory, env = configure(root, profile, force, reuse=not force)
    cmake = _require("cmake")
    if proc.returncode != 0:
        raise RuntimeError(f"cmake configure failed:\n{proc.stderr.strip() or proc.stdout.strip()}")
    if verbose:
        _safe_print(proc.stdout)

    command = [cmake, "--build", str(directory), "--config", build_type(profile), "--parallel"]
    if target:
        command += ["--target", target]
    if verbose:
        command.append("--verbose")
    sys.stdout.flush()
    with utf8_make.console(command, root, directory) as (command, options):
        if verbose or _generator(directory).startswith("Visual Studio"):
            ok = subprocess.run(command, env=env, **options).returncode == 0
        else:
            ok = _run_build(command, env, options)
    if not ok:
        raise RuntimeError("cmake build failed")

    project.ensure_gitignore(root)
    return directory


def executables(directory: Path, profile: str) -> dict[str, Path]:
    """실행 파일 타겟 이름 -> 경로."""
    codemodel = _reply(directory, "codemodel")
    if codemodel is None:
        return {}
    reply = directory / ".cmake" / "api" / "v1" / "reply"
    configurations = codemodel["configurations"]
    wanted = build_type(profile)
    configuration = next((c for c in configurations if c["name"] == wanted), configurations[0])

    result = {}
    for entry in configuration["targets"]:
        data = json.loads((reply / entry["jsonFile"]).read_text(encoding="utf-8"))
        if data["type"] == "EXECUTABLE" and data.get("artifacts"):
            result[data["name"]] = directory / data["artifacts"][0]["path"]
    return result


def pick_executable(root: Path, directory: Path, profile: str, target: str | None) -> Path:
    """실행할 타겟: 지정한 것, 프로젝트 이름과 같은 것, 또는 테스트가 아닌 유일한 것."""
    found = executables(directory, profile)
    if target is None:
        name = project.project_name(root)
        candidates = [name] if name in found else [n for n in found if "test" not in n.lower()]
        if len(candidates) != 1:
            listing = ", ".join(sorted(found)) or "none"
            raise RuntimeError(f"Which target? Use 'stoke run <target>'. Executables: {listing}")
        target = candidates[0]
    if target not in found:
        raise RuntimeError(f"No executable target '{target}'. Executables: {', '.join(sorted(found)) or 'none'}")
    return found[target]


def test(root: Path, profile: str = "debug", pattern: str | None = None, verbose: bool = False) -> int:
    directory = build(root, profile, verbose=verbose)
    command = [_require("ctest"), "--test-dir", str(directory),
               "--build-config", build_type(profile), "--output-on-failure"]
    if pattern:
        command += ["-R", pattern]
    if verbose:
        command.append("--verbose")
    sys.stdout.flush()
    return subprocess.run(command, env=run_env(directory)).returncode
