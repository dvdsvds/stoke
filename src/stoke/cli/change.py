"""stoke change: stoke.lock에 두는 프로젝트 설정 확인·변경."""
from stoke import lock, packages
from stoke.cli.utils import fail, find_root_or_exit

_WHERE = {
    lock.PACKAGES_PROJECT: "this project (.stoke/packages)",
    lock.PACKAGES_GLOBAL: "global (~/.stoke/src, shared by every project)",
}


def cmd_change(key: str | None, value: str | None) -> None:
    root = find_root_or_exit()
    current = lock.packages_mode(root)
    if key is None or value is None:
        print(f"packages = {current}   # {_WHERE[current]}")
        if key is None:
            print("Change it with: stoke change packages project|global")
        return
    if value == current:
        print(f"packages is already {value}: {_WHERE[value]}")
        return
    try:
        lock.set_packages_mode(root, value)
    except (ValueError, OSError) as e:
        fail(e)
    print(f"Library sources now go in {_WHERE[value]}.")
    print("The next build uses them there, copying or downloading what is missing.")
    old = root / ".stoke" / "packages" if current == lock.PACKAGES_PROJECT else packages.stoke_home() / "src"
    if current == lock.PACKAGES_PROJECT and old.is_dir():
        print(f"The copies in {old} are no longer used; you can delete that folder.")
