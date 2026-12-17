"""stoke watch: 빌드해서 실행 결과를 보여주고, 파일이 바뀌면 다시 빌드해서 실행."""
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


class _DebouncedHandler(FileSystemEventHandler):
    """에디터 저장 시의 다중 이벤트를 모아 콜백 한 번으로."""

    def __init__(self, root: Path, callback):
        super().__init__()
        self._root = root
        self._callback = callback
        self._timer: threading.Timer | None = None
        self._lock = threading.Lock()

    def on_any_event(self, event):
        if event.is_directory or event.event_type not in ("modified", "created", "deleted", "moved"):
            return
        path = getattr(event, "dest_path", "") or event.src_path
        if not _is_source(self._root, path):
            return
        with self._lock:
            if self._timer is not None:
                self._timer.cancel()
            self._timer = threading.Timer(DEBOUNCE_SECONDS, self._callback)
            self._timer.daemon = True
            self._timer.start()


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

    rebuild()
    observer = Observer()
    observer.schedule(_DebouncedHandler(root, rebuild), str(root), recursive=True)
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
