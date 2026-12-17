"""clean 명령어."""
import shutil

from stoke.cli.utils import find_root_or_exit
from stoke.lock import lock_path


def cmd_clean(delete_lock: bool = False):
    root = find_root_or_exit()
    deleted = 0

    build_root = root / ".stoke" / "build"
    if build_root.exists():
        shutil.rmtree(build_root)
        print(f"Deleted build dir: {build_root}")
        deleted += 1

    files = [root / "compile_commands.json"]
    if delete_lock:
        files.append(lock_path(root))
    for path in files:
        if path.is_file():
            path.unlink()
            print(f"Deleted: {path}")
            deleted += 1

    stoke_dir = root / ".stoke"
    if stoke_dir.is_dir() and not any(stoke_dir.iterdir()):
        stoke_dir.rmdir()

    print(f"\nClean complete: {deleted} item(s) removed" if deleted else "Nothing to clean")
