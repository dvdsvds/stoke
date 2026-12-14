"""clean 명령어."""
import sys
import shutil
from stoke.lock import _lock_path
from stoke.cli.utils import load_config_or_exit


def cmd_clean(target_name: str | None = None, delete_lock: bool = False):
    config = load_config_or_exit()
    project_root = config.config_path.parent

    # 타겟 지정됐으면 그것만, 아니면 전체
    if target_name is not None:
        if target_name not in config.targets:
            print(
                f"Error: target '{target_name}' not found in stoke.toml",
                file=sys.stderr,
            )
            print(
                f"Available targets: {', '.join(config.targets.keys())}",
                file=sys.stderr,
            )
            sys.exit(1)
        targets_to_clean = [target_name]
    else:
        targets_to_clean = list(config.targets.keys())

    deleted_count = 0

    # 1. 타겟별 빌드 폴더 삭제
    for name in targets_to_clean:
        target = config.targets[name]
        kind = target.build_system or target.language
        build_dirs = [project_root / ".stoke" / kind / name]
        if target.language == "cpp":
            build_dirs.append(project_root / ".stoke" / "cpp-tests" / name)
        for build_dir in build_dirs:
            if build_dir.exists():
                shutil.rmtree(build_dir)
                print(f"Deleted build dir: {build_dir}")
                deleted_count += 1

    # 1.5. 비게 된 상위 폴더 삭제
    for kind in ["c", "cpp", "cpp-tests", "cmake", "meson"]:
        parent = project_root / ".stoke" / kind
        if parent.exists() and not any(parent.iterdir()):
            parent.rmdir()

    # 2.5. cache.json 삭제 (타겟 지정 안 됐을 때만)
    if target_name is None:
        cache_file = project_root / ".stoke" / "cache.json"
        if cache_file.exists():
            cache_file.unlink()
            print(f"Deleted cache: {cache_file}")
            deleted_count += 1

    # 3. lock 파일 삭제 (--all 옵션인 경우만)
    if delete_lock:
        lock_path = _lock_path(project_root, config.project.lock_mode)
        if lock_path.exists():
            lock_path.unlink()
            print(f"Deleted lock file: {lock_path}")
            deleted_count += 1

    # 4. .stoke 폴더 자체가 비었으면 삭제
    stoke_dir = project_root / ".stoke"
    if stoke_dir.exists():
        remaining = list(stoke_dir.rglob("*"))
        if not remaining:
            stoke_dir.rmdir()
            print(f"Removed empty .stoke directory")

    if deleted_count == 0:
        print("Nothing to clean")
    else:
        print(f"\nClean complete: {deleted_count} item(s) removed")
