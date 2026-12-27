"""진행 상황 출력. 터미널이면 한 줄을 덮어써서 현재 단계를 보여 줌.

CMake configure 중에는 stoke cmake-deps가 CMake의 자식이라 출력이 부모 stoke에 모임.
그때는 부모가 STOKE_PROGRESS_PIPE를 넘기고, 자식은 MARKER로 시작하는 줄을 쓰고,
부모가 그 줄을 읽어 대신 씀 (cmake.configure).
"""
import os
import re
import shutil
import sys

PIPE_ENV = "STOKE_PROGRESS_PIPE"
MARKER = "@@stoke-progress "
_ANSI_RE = re.compile(r"\033\[[0-9;]*m")


def _line_width() -> int:
    """한 줄에 쓸 수 있는 칸 수. 마지막 칸까지 쓰면 줄이 넘어가는 콘솔이 있어 하나 뺌."""
    return max(20, shutil.get_terminal_size((80, 20)).columns - 1)


def bar(percent: int) -> str:
    """'초록색 박스      25%'. 터미널 너비를 꽉 채움. 박스는 배경색을 입힌 공백이라 어느 글꼴과 인코딩에서도 나옴."""
    percent = max(0, min(100, percent))
    width = _line_width() - len(" 100%")
    filled = width * percent // 100
    box = _color(" " * filled, _ON_GREEN)
    return f"{box}{' ' * (width - filled)} {percent:>3}%"


class StatusLine:
    """터미널에서 한 줄을 덮어씀. 터미널이 아니면 아무것도 하지 않음."""

    def __init__(self) -> None:
        self.enabled = sys.stdout.isatty()
        self.shown = False

    def show(self, text: str) -> None:
        if not self.enabled:
            return
        width = _line_width()
        text = text.replace("\t", " ")
        visible = len(_ANSI_RE.sub("", text))   # 색 코드는 화면에서 자리를 차지하지 않음
        if visible > width:
            text = _ANSI_RE.sub("", text)[:width - 3] + "..."
            visible = width
        # ANSI 지우기 코드 대신 공백으로 덮음 (오래된 Windows 콘솔)
        sys.stdout.write("\r" + text + " " * (width - visible))
        sys.stdout.flush()
        self.shown = True

    def clear(self) -> None:
        if self.shown:
            sys.stdout.write("\r" + " " * _line_width() + "\r")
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


_RED, _YELLOW, _PURPLE, _ON_GREEN = 31, 33, 35, 42


def _color(text: str, code: int) -> str:
    """터미널이면 색을 입힘."""
    if not sys.stdout.isatty() or not text:
        return text
    _enable_ansi()
    return f"\033[{code}m{text}\033[0m"


def red(text: str) -> str:
    return _color(text, _RED)


def yellow(text: str) -> str:
    return _color(text, _YELLOW)


# "src/a.cpp:3:5: error: ...", MSVC "a.cpp(3,5): warning C4101: ..."
_DIAGNOSTIC_RE = re.compile(r"^(.*?(?::\d+(?::\d+)?|\(\d+(?:,\d+)?\)))(\s*:\s*)((?:fatal )?error|warning)\b(.*)$")
# 링커: "a.cpp:154:(.text+0x37): undefined reference to ..."
_LINKER_RE = re.compile(r"^(.*?:\d+)(:\(.*?\): )(undefined reference.*|multiple definition.*)$")
# 소스 발췌 아래의 표시 줄: "      |   ~~^~"
_CARET_RE = re.compile(r"^(\s*\|)(\s*[\^~][\^~ ]*)$")


def diagnostic(line: str) -> str:
    """컴파일러 출력 한 줄: 위치는 보라색, warning은 노란색, error는 빨간색."""
    if match := _DIAGNOSTIC_RE.match(line):
        location, separator, kind, rest = match.groups()
        paint = yellow if kind == "warning" else red
        return _color(location, _PURPLE) + separator + paint(kind + rest)
    if match := _LINKER_RE.match(line):
        location, separator, message = match.groups()
        return _color(location, _PURPLE) + separator + red(message)
    if match := _CARET_RE.match(line):
        return match.group(1) + _color(match.group(2), _PURPLE)
    if "undefined reference" in line or "error:" in line:
        return red(line)
    return line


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
