"""진행 표시. 터미널이면 한 줄을 덮어써서 [=====>    ] 막대나 현재 단계를 보여 줌.

CMake configure 중에는 stoke cmake-deps가 CMake의 자식이라 터미널에 직접 쓰지 못함.
그때는 부모 stoke가 STOKE_PROGRESS_PIPE를 넘기고, 자식은 MARKER로 시작하는 줄을 쓰고,
부모가 그 줄을 읽어 대신 그림 (cmake.configure).
"""
import os
import shutil
import sys

PIPE_ENV = "STOKE_PROGRESS_PIPE"
MARKER = "@@stoke-progress "
_BAR_WIDTH = 24


def bar(label: str, percent: int, detail: str = "") -> str:
    percent = max(0, min(100, percent))
    filled = _BAR_WIDTH * percent // 100
    inner = ("=" * filled + (">" if filled < _BAR_WIDTH else "")).ljust(_BAR_WIDTH)
    return f"{label} [{inner}] {percent:3d}% {detail}".rstrip()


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
        """자식 stoke가 쓴 MARKER 줄을 그림."""
        kind, _, rest = line[len(MARKER):].rstrip("\r\n").partition(" ")
        if kind == "message":
            self.print(rest)
        elif kind == "bar":
            percent, _, rest = rest.partition(" ")
            label, _, detail = rest.partition("\t")
            self.show(bar(label, int(percent) if percent.isdigit() else 0, detail))


_line = StatusLine()


def _piped() -> bool:
    return bool(os.environ.get(PIPE_ENV))


def start(message: str) -> None:
    """작업 시작. 막대를 그릴 수 없을 때만 한 줄을 씀."""
    if not _piped() and not _line.enabled:
        print(message, flush=True)


def update(label: str, percent: int, detail: str = "") -> None:
    if _piped():
        print(f"{MARKER}bar {percent} {label}\t{detail}", flush=True)
    else:
        _line.show(bar(label, percent, detail))


def finish(message: str) -> None:
    """막대를 지우고 결과 한 줄을 남김."""
    if _piped():
        print(f"{MARKER}message {message}", flush=True)
    elif _line.enabled:
        _line.print(message)
