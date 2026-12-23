"""한글 등 ASCII가 아닌 경로에서도 동작하는 mingw32-make.

CMake는 Makefile을 UTF-8로 쓰지만 mingw32-make는 시스템 코드 페이지(한국어 Windows는 CP949)로 읽어서
경로가 깨짐. 매니페스트로 코드 페이지를 UTF-8로 바꾼 복사본을 씀 (Windows 10 1903 이상).
make가 "cd /d <경로> && ..." 단계를 실행하려고 만드는 배치 파일은 cmd가 콘솔 코드 페이지로 읽으므로
빌드하는 동안 콘솔도 UTF-8로 둠.
"""
import contextlib
import ctypes
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

_MANIFEST = b"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<assembly xmlns="urn:schemas-microsoft-com:asm.v1" manifestVersion="1.0">
  <trustInfo xmlns="urn:schemas-microsoft-com:asm.v3">
    <security><requestedPrivileges><requestedExecutionLevel level="asInvoker"/></requestedPrivileges></security>
  </trustInfo>
  <compatibility xmlns="urn:schemas-microsoft-com:compatibility.v1">
    <application><supportedOS Id="{8e0f7a12-bfb3-4fe8-b9a5-48fd50a15a9a}"/></application>
  </compatibility>
  <application xmlns="urn:schemas-microsoft-com:asm.v3">
    <windowsSettings>
      <activeCodePage xmlns="http://schemas.microsoft.com/SMI/2019/WindowsSettings">UTF-8</activeCodePage>
    </windowsSettings>
  </application>
</assembly>
"""
_RT_MANIFEST = 24
_MANIFEST_ID = 1
_LANGUAGES = (0, 1033)   # MinGW 빌드들이 매니페스트를 넣는 언어 (neutral, en-US)
_RUNTIME_DLLS = ("libintl-8.dll", "libiconv-2.dll")   # MSYS2의 make가 같은 폴더에서 찾는 것


def _set_manifest(exe: Path) -> None:
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.BeginUpdateResourceW.restype = ctypes.c_void_p
    kernel32.BeginUpdateResourceW.argtypes = [ctypes.c_wchar_p, ctypes.c_int]
    kernel32.UpdateResourceW.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                                         ctypes.c_ushort, ctypes.c_char_p, ctypes.c_uint32]
    kernel32.EndUpdateResourceW.argtypes = [ctypes.c_void_p, ctypes.c_int]

    handle = kernel32.BeginUpdateResourceW(str(exe), False)
    if not handle:
        raise ctypes.WinError(ctypes.get_last_error())
    for language in _LANGUAGES:
        if not kernel32.UpdateResourceW(handle, _RT_MANIFEST, _MANIFEST_ID, language, _MANIFEST, len(_MANIFEST)):
            error = ctypes.WinError(ctypes.get_last_error())
            kernel32.EndUpdateResourceW(handle, True)
            raise error
    if not kernel32.EndUpdateResourceW(handle, False):
        raise ctypes.WinError(ctypes.get_last_error())


def is_needed(*paths: Path) -> bool:
    return sys.platform == "win32" and not all(str(p).isascii() for p in paths)


def _cache_root() -> Path:
    """프로젝트 밖에 둠: Makefile이 make 경로를 따옴표 없이 써서 '&' 등이 있으면 실패함."""
    return Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local") / "stoke" / "make"


def prepare(make: Path) -> Path:
    """make의 UTF-8 복사본 경로. 없으면 만들고, 만들 수 없으면 원래 make."""
    root = _cache_root()
    if make.is_relative_to(root):   # 이미 configure한 프로젝트의 CMakeCache에서 읽은 복사본
        if make.is_file():
            return make
        found = shutil.which("mingw32-make")
        if found is None:
            return make
        make = Path(found)
    try:
        info = make.stat()
    except OSError:
        return make
    folder = root / f"{info.st_size:x}-{info.st_mtime_ns:x}"
    copy = folder / "mingw32-make.exe"
    if copy.is_file():
        return copy
    temporary = folder / f"make-{os.getpid()}.tmp.exe"
    for attempt in range(5):   # 백신이 방금 복사한 파일을 잠깐 잡을 수 있음
        try:
            folder.mkdir(parents=True, exist_ok=True)
            for name in _RUNTIME_DLLS:
                if (make.parent / name).is_file() and not (folder / name).is_file():
                    shutil.copyfile(make.parent / name, folder / name)
            shutil.copyfile(make, temporary)
            _set_manifest(temporary)
            temporary.replace(copy)
            return copy
        except OSError:
            if copy.is_file():   # 동시에 실행된 다른 stoke가 만듦
                break
            time.sleep(0.2 * (attempt + 1))
    with contextlib.suppress(OSError):
        temporary.unlink(missing_ok=True)
    return copy if copy.is_file() else make


@contextlib.contextmanager
def console(command: list[str], *paths: Path):
    """콘솔 코드 페이지를 UTF-8로 두고 실행할 (명령, Popen 추가 인자). 끝나면 되돌림."""
    if not is_needed(*paths):
        yield command, {}
        return
    kernel32 = ctypes.WinDLL("kernel32")
    before = kernel32.GetConsoleCP(), kernel32.GetConsoleOutputCP()
    if not all(before):   # IDE 등 콘솔 없이 실행됨: 창 없는 새 콘솔에서 실행
        line = f'cmd.exe /d /s /c "chcp 65001 >nul & {subprocess.list2cmdline(command)}"'
        yield line, {"creationflags": subprocess.CREATE_NO_WINDOW}
        return
    kernel32.SetConsoleCP(65001)
    kernel32.SetConsoleOutputCP(65001)
    try:
        yield command, {}
    finally:
        kernel32.SetConsoleCP(before[0])
        kernel32.SetConsoleOutputCP(before[1])
