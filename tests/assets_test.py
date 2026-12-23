"""assets/ 복사 시험. 실제 프로젝트를 만들어 stoke를 실행함.

usage: python tests/assets_test.py <빈 작업 폴더> <files|names|own-rules|watch>
"""
import os
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

WINDOWS = os.name == "nt"
ENV = {**os.environ, "STOKE_NO_UPDATE_CHECK": "1", "PYTHONIOENCODING": "utf-8", "PYTHONUNBUFFERED": "1"}
READ_STYLE = """#include <fstream>
int main() { std::ifstream file("assets/style.css"); return file ? 0 : 1; }
"""
RUN_FOREVER = """#include <chrono>
#include <iostream>
#include <thread>
int main() {
    std::cout << "START" << std::endl;
    for (;;) std::this_thread::sleep_for(std::chrono::seconds(1));
}
"""
failures = 0


def check(name, passed, detail=""):
    global failures
    failures += not passed
    print(("ok    " if passed else "FAIL  ") + name + ("" if passed else f"\n{detail}"), flush=True)


def stoke(folder, *args):
    process = subprocess.run([sys.executable, "-m", "stoke", *args], cwd=folder, env=ENV, stdin=subprocess.DEVNULL,
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8",
                             errors="replace")
    process.text = " ".join(process.stdout.split())   # CMake가 줄을 나눈 메시지도 찾을 수 있게
    return process


def new_project(parent, name):
    parent.mkdir(parents=True, exist_ok=True)
    process = stoke(parent, "init", name)
    assert process.returncode == 0, process.stdout
    return parent / name


def write(path, text="x"):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def files(folder):
    return sorted(p.relative_to(folder).as_posix() for p in folder.rglob("*") if p.is_file())


def built(project, profile="debug"):
    return project / ".stoke" / "build" / profile / (project.name + (".exe" if WINDOWS else ""))


def test_files(project):
    assets, copy = project / "assets", built(project).parent / "assets"
    write(assets / "style.css", "v1")
    write(assets / "images/a.png")
    write(assets / "글꼴 폴더/한글 이름.txt")
    write(project / "tests/find.cpp", READ_STYLE)
    r = stoke(project, "build")
    check("first build: subfolders, Korean and spaces", r.returncode == 0 and files(copy) == files(assets), r.stdout)
    linked = built(project).stat().st_mtime_ns

    write(assets / "style.css", "v2")
    r = stoke(project, "run")
    check("edit only", (copy / "style.css").read_text() == "v2", r.stdout)
    write(assets / "new/b.txt")
    r = stoke(project, "build")
    check("add only", files(copy) == files(assets), r.stdout)

    write(copy / "save.dat")
    shutil.rmtree(assets / "images")
    (assets / "글꼴 폴더/한글 이름.txt").unlink()
    r = stoke(project, "build")
    check("delete only, files of the program stay",
          files(copy) == sorted([*files(assets), "save.dat"]) and not (copy / "images").exists(), r.stdout)
    check("program not linked again", built(project).stat().st_mtime_ns == linked)

    before = (copy / "style.css").stat()
    stoke(project, "build")
    after = (copy / "style.css").stat()
    check("unchanged file not copied again", (before.st_ino, before.st_ctime_ns) == (after.st_ino, after.st_ctime_ns))
    r = stoke(project, "test")
    check("test program finds assets/", r.returncode == 0 and "1/1" in r.stdout, r.stdout)
    r = stoke(project, "build", "--release")
    check("release has its own copy", files(built(project, "release").parent / "assets") == files(assets), r.stdout)
    shutil.rmtree(assets)
    r = stoke(project, "build")
    check("assets/ deleted", r.returncode == 0 and files(copy) == ["save.dat"], r.stdout)


def test_names(project):
    assets, copy = project / "assets", built(project).parent / "assets"
    for name in ("a[1].png", "b].txt", "c[.txt", "d[x]/e [2].txt", "$ENV{X} ${Y}.txt", "it's #1 & 100%.txt"):
        write(assets / name)
    r = stoke(project, "build")
    check("brackets and symbols", r.returncode == 0 and files(copy) == files(assets), r.stdout)
    shutil.rmtree(assets / "d[x]")
    r = stoke(project, "build")
    check("brackets: delete", files(copy) == files(assets) and not (copy / "d[x]").exists(), r.stdout)
    for name in ("semi;colon.txt", "dir;x/f.txt", *(() if WINDOWS else ("back\\slash.txt", "line\nbreak.txt"))):
        write(assets / name)
        r = stoke(project, "build")
        check(f"error for {name!r}", r.returncode != 0 and "cannot contain" in r.text, r.stdout)
        (assets / name).unlink()
        if (assets / name).parent != assets:
            (assets / name).parent.rmdir()
    r = stoke(project, "build")
    check("builds again without them", r.returncode == 0, r.stdout)


def test_own_rules(project):
    folder = built(project).parent
    r = stoke(project, "build")
    check("no assets/: nothing added", r.returncode == 0 and not (folder / "assets").exists()
          and not (folder / "stoke/assets").exists(), r.stdout)
    cmakelists = project / "CMakeLists.txt"
    write(cmakelists, cmakelists.read_text(encoding="utf-8").replace(
        "stoke_project()", 'add_executable(viewer src/main.cpp)\nset_target_properties(viewer PROPERTIES '
        'RUNTIME_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/bin")\nstoke_copy_assets(viewer)'))
    write(project / "assets/x.txt")
    r = stoke(project, "build")
    check("stoke_copy_assets(<target>)", (folder / "bin/assets/x.txt").exists(), r.stdout)


def test_watch(project):
    assets, copy = project / "assets", built(project).parent / "assets"
    write(assets / "style.css", "v1")
    write(project / "src/main.cpp", RUN_FOREVER)
    r = stoke(project, "build")
    assert r.returncode == 0, r.stdout
    output = project.parent / "watch.log"

    def log():
        return output.read_text(encoding="utf-8", errors="replace")

    def wait(condition, seconds=30):
        end = time.time() + seconds
        while time.time() < end:
            try:
                if condition():
                    return True
            except OSError:
                pass
            time.sleep(0.1)
        return False

    with open(output, "w", encoding="utf-8") as stream:
        process = subprocess.Popen([sys.executable, "-m", "stoke", "watch"], cwd=project, env=ENV,
                                   stdin=subprocess.DEVNULL, stdout=stream, stderr=subprocess.STDOUT)
    try:
        check("watch starts", wait(lambda: "START" in log()), log())
        time.sleep(3)
        starts = log().count("START")
        write(assets / "style.css", "v2")
        check("watch: edit", wait(lambda: (copy / "style.css").read_text() == "v2"), log())
        write(assets / "하위 폴더/한글.txt")
        check("watch: add", wait(lambda: (copy / "하위 폴더/한글.txt").exists()), log())
        (assets / "하위 폴더/한글.txt").unlink()
        check("watch: delete", wait(lambda: not (copy / "하위 폴더/한글.txt").exists()), log())
        write(assets / "bad;name.txt")
        check("watch: failure is a warning", wait(lambda: "warning: could not copy assets" in log()), log())
        (assets / "bad;name.txt").unlink()
        time.sleep(3)
        check("watch: program not restarted", log().count("START") == starts and process.poll() is None, log())
        write(project / "src/main.cpp", RUN_FOREVER + "// changed\n")
        check("watch: source change restarts", wait(lambda: log().count("START") == starts + 1, 60), log())
    finally:
        if WINDOWS:
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(process.pid)], capture_output=True)
        else:
            process.send_signal(signal.SIGINT)
            process.wait(20)


if __name__ == "__main__":
    work, group = Path(sys.argv[1]).resolve(), sys.argv[2]
    if group == "files":
        test_files(new_project(work, "app"))
        test_files(new_project(work / "한글 폴더", "app"))
    else:
        {"names": test_names, "own-rules": test_own_rules, "watch": test_watch}[group](new_project(work, "app"))
    print(f"{group}: {failures} failed")
    sys.exit(failures > 0)
