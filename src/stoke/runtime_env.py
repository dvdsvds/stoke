"""빌드한 실행 파일이 컴파일러 런타임 DLL을 제대로 찾게 하는 환경변수 헬퍼."""
import os
import sys
from pathlib import Path


def compiler_runtime_env(bin_dir: Path) -> dict | None:
    """Windows에서 컴파일러 bin을 PATH 맨 앞에 얹음 (다른 MinGW의 libstdc++가 먼저 잡히는 것 방지).

    다른 OS는 None(현재 환경 그대로).
    """
    if sys.platform != "win32":
        return None
    env = dict(os.environ)
    env["PATH"] = str(bin_dir) + os.pathsep + env.get("PATH", "")
    return env
