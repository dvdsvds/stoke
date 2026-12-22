"""진행 상황 출력. 터미널이면 한 줄을 덮어써서 현재 단계를 보여 줌.

CMake configure 중에는 stoke cmake-deps가 CMake의 자식이라 출력이 부모 stoke에 모임.
그때는 부모가 STOKE_PROGRESS_PIPE를 넘기고, 자식은 MARKER로 시작하는 줄을 쓰고,
부모가 그 줄을 읽어 대신 씀 (cmake.configure).
"""
import os
import shutil
import sys

PIPE_ENV = "STOKE_PROGRESS_PIPE"
MARKER = "@@stoke-progress "
_BAR_WIDTH = 30


def bar(percent: int) -> str:
    """'[=======>      ] [25%]'"""
    percent = max(0, min(100, percent))
    filled = _BAR_WIDTH * percent // 100
    inner = ("=" * filled + (">" if filled < _BAR_WIDTH else "")).ljust(_BAR_WIDTH)
    return f"[{inner}] [{percent}%]"


class StatusLine:
    """터미널에서 한 줄을 덮어씀. 터미널이 아니면 아무것도 하지 않음."""

    def __init__(self) -> None:
        self.enabled = sys.stdout.isatty()
        self.shown = False

    def _width(self) -> int:
        return max(20, shutil.get_terminal_size((80, 20)).columns - 1)

    def show(self, text: str) -> None:
        if not self.enabled:
            return
        width = self._width()
        text = text.replace("\t", " ")
        if len(text) > width:
            text = text[:width - 3] + "..."
        # ANSI 지우기 코드 대신 공백으로 덮음 (오래된 Windows 콘솔)
        sys.stdout.write("\r" + text.ljust(width))
        sys.stdout.flush()
        self.shown = True

    def clear(self) -> None:
        if self.shown:
            sys.stdout.write("\r" + " " * self._width() + "\r")
            sys.stdout.flush()
            self.shown = False

    def print(self, text: str) -> None:
        """지우고 남겨 둘 줄을 씀."""
        self.clear()
        print(text, flush=True)

    def handle_marker(self, line: str) -> None:
        """자식 stoke가 쓴 MARKER 줄을 씀. 'status'는 다음 줄이 덮어쓰는 줄 (git의 진행 표시)."""
        kind, _, rest = line[len(MARKER):].rstrip("\r\n").partition(" ")
        if kind == "status":
            self.show(rest)
        else:
            self.print(rest)


def piped() -> bool:
    return bool(os.environ.get(PIPE_ENV))


def message(text: str) -> None:
    """남겨 둘 한 줄."""
    if piped():
        print(f"{MARKER}message {text}", flush=True)
    else:
        print(text, flush=True)


def status(text: str) -> None:
    """다음 줄이 덮어쓸 한 줄. configure 중에만 쓰임 (터미널에서는 git이 직접 씀)."""
    print(f"{MARKER}status {text}", flush=True)


def red(text: str) -> str:
    """터미널이면 빨간색."""
    if not sys.stdout.isatty():
        return text
    _enable_ansi()
    return f"\033[31m{text}\033[0m"


_ansi_enabled = False


def _enable_ansi() -> None:
    """Windows 콘솔에서 ANSI 색 코드를 켬."""
    global _ansi_enabled
    if _ansi_enabled or os.name != "nt":
        return
    _ansi_enabled = True
    try:
        import ctypes
        kernel32 = ctypes.windll.kernel32
        handle = kernel32.GetStdHandle(-11)
        mode = ctypes.c_uint32()
        if kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
            kernel32.SetConsoleMode(handle, mode.value | 0x0004)   # ENABLE_VIRTUAL_TERMINAL_PROCESSING
    except (AttributeError, OSError):
        pass
