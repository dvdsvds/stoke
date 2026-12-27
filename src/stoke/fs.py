"""파일 시스템 공통 함수."""
import os
import shutil
import stat
import sys
from pathlib import Path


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
