"""clean 명령어."""
from stoke.cli.utils import find_root_or_exit
from stoke.cmake import remove_tree
from stoke.lock import load_lock, lock_path, save_lock


def cmd_clean(delete_lock: bool = False):
    root = find_root_or_exit()
    deleted = 0

    build_root = root / ".stoke" / "build"
    if build_root.exists():
        remove_tree(build_root)
        print(f"Deleted build dir: {build_root}")
        deleted += 1

    files = [root / "compile_commands.json"]
    if delete_lock and load_lock(root):
        save_lock(root, [])   # 라이브러리 목록만 지우고 packages 설정은 남김
        print(f"Cleared: {lock_path(root)}")
        deleted += 1
    for path in files:
        if path.is_file():
            path.unlink()
            print(f"Deleted: {path}")
            deleted += 1

    stoke_dir = root / ".stoke"
    if stoke_dir.is_dir() and not any(stoke_dir.iterdir()):
        stoke_dir.rmdir()

    print(f"\nClean complete: {deleted} item(s) removed" if deleted else "Nothing to clean")
