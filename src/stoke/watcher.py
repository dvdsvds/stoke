"""stoke watch: 빌드해서 실행 결과를 보여주고, 소스 파일이 저장되면 다시 빌드해서 실행. assets/만 바뀌면 복사만 함."""
import os
import re
import subprocess
import sys
import threading
import time
from pathlib import Path

from watchdog.events import FileSystemEventHandler
from watchdog.observers import Observer

from stoke import cmake

DEBOUNCE_SECONDS = 0.3
GRACEFUL_TIMEOUT_SECONDS = 5
_EXTENSIONS = {".c", ".cpp", ".cc", ".cxx", ".h", ".hpp", ".hh", ".hxx", ".inl", ".cmake"}
_IGNORED_DIRS = {".stoke", ".git", "build"}


def _is_source(root: Path, path: str) -> bool:
    p = Path(path)
    try:
        parts = p.relative_to(root).parts
    except ValueError:
        return False
    if _IGNORED_DIRS.intersection(parts[:-1]):
        return False
    return p.suffix in _EXTENSIONS or p.name == "CMakeLists.txt"


def _source_mtimes(root: Path) -> dict[str, int]:
    """지금 있는 소스 파일의 수정 시각. 저장인지 가릴 때의 기준."""
    mtimes = {}
    for folder, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in _IGNORED_DIRS]
        for name in files:
            path = os.path.join(folder, name)
            if _is_source(root, path):
                try:
                    mtimes[path] = os.stat(path).st_mtime_ns
                except OSError:
                    continue
    return mtimes


def _asset_scripts(directory: Path, profile: str) -> dict[Path, Path]:
    """assets/ 폴더 -> 그 폴더를 복사하는 스크립트 (stoke_copy_assets가 빌드 폴더에 만듦)."""
    found = {}
    for script in (directory / "stoke" / "assets").glob(f"*-{cmake.build_type(profile)}.cmake"):
        try:
            text = script.read_text(encoding="utf-8")
        except OSError:   # configure가 바꾸는 중
            continue
        match = re.search(r"^_stoke_sync_assets\(\[==\[(.+?)\]==\]", text, re.MULTILINE)
        if match:
            found[Path(match.group(1))] = script
    return found


def _is_new_assets(root: Path, path: Path) -> bool:
    """아직 복사 단계가 없는 assets/ 안의 파일인지 (watch 중에 assets/를 처음 만든 경우)."""
    for folder in path.parents:
        if folder.name != "assets" or root not in folder.parents:
            continue
        cmakelists = folder.parent / "CMakeLists.txt"
        if _IGNORED_DIRS.isdisjoint(folder.relative_to(root).parts) and cmakelists.is_file():
            text = cmakelists.read_text(encoding="utf-8", errors="replace")
            return re.search(r"^[ \t]*stoke_(project|copy_assets)[ \t]*\(", text, re.MULTILINE) is not None
    return False


class _DebouncedHandler(FileSystemEventHandler):
    """에디터 저장 시의 다중 이벤트를 모아 콜백 한 번으로."""

    def __init__(self, root: Path, callback, is_asset, assets_callback):
        super().__init__()
        self._root = root
        self._callback = callback
        self._is_asset = is_asset
        self._assets_callback = assets_callback
        self._timers: dict = {}
        self._lock = threading.Lock()
        self._mtimes = _source_mtimes(root)

    def _is_saved(self, path: str) -> bool:
        """내용이 새로 쓰였는지. 삭제, 이름 변경, 속성 변경, 빈 파일 생성은 저장이 아님."""
        try:
            stat = os.stat(path)
        except OSError:
            return False
        # 이름을 바꾼 파일은 수정 시각이 그대로라 이미 본 값임
        saved = stat.st_mtime_ns not in self._mtimes.values() and (stat.st_size > 0 or path in self._mtimes)
        self._mtimes[path] = stat.st_mtime_ns
        return saved

    def on_any_event(self, event):
        if event.event_type not in ("modified", "created", "deleted", "moved"):
            return
        if event.is_directory and event.event_type == "modified":
            return
        paths = [p for p in (event.src_path, getattr(event, "dest_path", "")) if p]
        assets = [p for p in paths if self._is_asset(Path(p))]
        if assets:
            self._start(self._assets_callback)
        if not event.is_directory and paths[-1] not in assets and _is_source(self._root, paths[-1]) \
                and self._is_saved(paths[-1]):
            self._start(self._callback)

    def _start(self, callback) -> None:
        with self._lock:
            if callback in self._timers:
                self._timers[callback].cancel()
            timer = threading.Timer(DEBOUNCE_SECONDS, callback)
            timer.daemon = True
            self._timers[callback] = timer
            timer.start()


def _stop(process: subprocess.Popen | None) -> None:
    if process is None or process.poll() is not None:
        return
    process.stopped = True
    process.terminate()
    try:
        process.wait(timeout=GRACEFUL_TIMEOUT_SECONDS)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait(timeout=2)


def _report_exit(process: subprocess.Popen) -> None:
    """프로그램이 스스로 끝나면 알림 (재시작하려고 종료시킨 경우는 제외)."""
    code = process.wait()
    if not getattr(process, "stopped", False):
        print(f"\n[watch] Exited with code {code}. Waiting for changes... (Ctrl+C to stop)", flush=True)


def watch(root: Path, profile: str = "debug", target: str | None = None, verbose: bool = False) -> None:
    process: subprocess.Popen | None = None
    lock = threading.Lock()

    def rebuild() -> None:
        nonlocal process
        with lock:
            _stop(process)   # 실행 중인 exe는 링크를 막으므로 먼저 종료
            process = None
            try:
                directory = cmake.build(root, profile, verbose=verbose)
                executable = cmake.pick_executable(root, directory, profile, target)
                print(f"\n[watch] Running: {executable}", flush=True)
                process = subprocess.Popen([str(executable)], cwd=str(root), env=cmake.run_env(directory))
                threading.Thread(target=_report_exit, args=(process,), daemon=True).start()
            except (RuntimeError, OSError) as e:
                print(f"\n[watch] {e}\n[watch] Waiting for changes... (Ctrl+C to stop)", file=sys.stderr, flush=True)

    directory = cmake.build_dir(root, profile)

    def is_asset(path: Path) -> bool:
        folders = _asset_scripts(directory, profile)
        return any(folder == path or folder in path.parents for folder in folders) or _is_new_assets(root, path)

    def copy_assets() -> None:
        """실행 중인 프로그램은 그대로 두고 assets/만 복사."""
        with lock:
            try:
                scripts = _asset_scripts(directory, profile)
                if not scripts:   # 복사 단계를 만들려면 configure가 필요함
                    cmake.build(root, profile, verbose=verbose)
                for script in scripts.values():
                    proc = subprocess.run([cmake._require("cmake"), "-P", str(script)], capture_output=True,
                                          text=True, encoding="utf-8", errors="replace")
                    if proc.returncode != 0:
                        raise RuntimeError(proc.stderr.strip())
                print("\n[watch] Copied assets", flush=True)
            except (RuntimeError, OSError) as e:
                print(f"\n[watch] warning: could not copy assets: {e}", file=sys.stderr, flush=True)

    rebuild()
    observer = Observer()
    observer.schedule(_DebouncedHandler(root, rebuild, is_asset, copy_assets), str(root), recursive=True)
    observer.start()
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n[watch] Stopping...")
    finally:
        observer.stop()
        _stop(process)
        observer.join()
