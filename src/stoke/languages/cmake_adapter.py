"""build_system = "cmake" 어댑터. stoke 자체 컴파일 모델 대신 cmake configure+build로 위임."""
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

from stoke.adapters.base import BaseAdapter
from stoke.languages.c.versions import find_compiler
from stoke.runtime_env import compiler_runtime_env

_BUILD_TYPE_MAP = {"debug": "Debug", "release": "Release"}

def _executable_name(name: str) -> str:
    import platform
    return f"{name}.exe" if platform.system() == "Windows" else name

def _safe_print(text: str, **kwargs) -> None:
    """cmake 출력에 콘솔 인코딩 못 하는 문자가 있으면 대체 문자로 바꿔서 재출력."""
    try:
        print(text, **kwargs)
    except UnicodeEncodeError:
        encoding = getattr(sys.stdout, "encoding", None) or "utf-8"
        print(text.encode(encoding, errors="replace").decode(encoding), **kwargs)

class CMakeAdapter(BaseAdapter):
    def __init__(self, target, project, project_root: Path, profile=None, verbose: bool = False):
        super().__init__(target, project, project_root, verbose=verbose)
        self.profile = profile
        profile_name = profile.name if profile else "default"
        self.source_path = project_root / target.source_dir
        self.build_dir = project_root / ".stoke" / "cmake" / target.name / profile_name
        self.output_path: Path | None = None

    def _build_type(self) -> str:
        return _BUILD_TYPE_MAP.get(self.profile.name if self.profile else "debug", "Debug")

    def _find_executable(self) -> Path | None:
        """빌드 디렉토리에서 타겟 이름과 일치하는 실행 파일 탐색 (가장 최근 수정된 것 우선)."""
        wanted = _executable_name(self.target.name)
        matches = [p for p in self.build_dir.rglob(wanted) if p.is_file()]
        if not matches:
            return None
        return max(matches, key=lambda p: p.stat().st_mtime)

    def _drop_unfinished_cache(self) -> None:
        """configure가 실패해서 남은 CMakeCache.txt는 generator를 못 바꾸게 막으므로 삭제."""
        cache = self.build_dir / "CMakeCache.txt"
        generated = ("build.ninja", "Makefile", "*.sln", "*.slnx")
        if cache.exists() and not any(any(self.build_dir.glob(p)) for p in generated):
            cache.unlink()

    def _toolchain(self) -> tuple[list[str], Path | None]:
        """Windows 첫 configure에 넘길 generator/컴파일러 인자와 컴파일러 bin 폴더.

        CMake 기본값은 Visual Studio/NMake라서 gcc만 있으면 실패함. 사용자가 직접 지정했거나
        msvc 프로파일이면 손대지 않음.
        """
        family = (self.profile.compiler if self.profile else None) or "gcc"
        user_choice = ("CMAKE_GENERATOR", "CMAKE_TOOLCHAIN_FILE", "CC", "CXX")
        if (sys.platform != "win32" or family == "msvc"
                or any(os.environ.get(v) for v in user_choice)
                or (self.build_dir / "CMakeCache.txt").exists()):
            return [], None

        found = {
            var: find_compiler(kind, compiler_family=family, project_root=self.project_root)
            for var, kind in (("CMAKE_C_COMPILER", "c"), ("CMAKE_CXX_COMPILER", "cpp"))
        }
        found = {var: c for var, c in found.items() if c is not None}
        if not found:
            return [], None
        bin_dir = next(iter(found.values())).executable.parent

        if shutil.which("ninja"):
            args = ["-G", "Ninja"]
        else:
            make = shutil.which("mingw32-make", path=str(bin_dir)) or shutil.which("mingw32-make")
            if make is None:
                return [], None
            args = ["-G", "MinGW Makefiles", f"-DCMAKE_MAKE_PROGRAM={Path(make).as_posix()}"]
        args += [f"-D{var}={c.executable.as_posix()}" for var, c in found.items()]
        return args, bin_dir

    def run_env(self) -> dict | None:
        """CMakeCache에 기록된 컴파일러의 bin을 PATH에 얹음."""
        cache = self.build_dir / "CMakeCache.txt"
        if not cache.exists():
            return None
        text = cache.read_text(encoding="utf-8", errors="replace")
        for var in ("CMAKE_CXX_COMPILER", "CMAKE_C_COMPILER"):
            match = re.search(rf"^{var}:[A-Z]+=(.+)$", text, re.MULTILINE)
            if match:
                compiler = Path(match.group(1).strip())
                if compiler.is_file():
                    return compiler_runtime_env(compiler.parent)
        return None

    def build(self, force: bool = False) -> None:
        cmake = shutil.which("cmake")
        if cmake is None:
            raise RuntimeError(
                "cmake not found in PATH.\n"
                "  Install CMake: https://cmake.org/download/"
            )

        cmakelists = self.source_path / "CMakeLists.txt"
        if not cmakelists.exists():
            raise RuntimeError(f"CMakeLists.txt not found: {cmakelists}")

        if force and self.build_dir.exists():
            shutil.rmtree(self.build_dir)
        self.build_dir.mkdir(parents=True, exist_ok=True)
        self._drop_unfinished_cache()
        toolchain_args, bin_dir = self._toolchain()
        env = compiler_runtime_env(bin_dir) if bin_dir else self.run_env()

        print(f"Configuring '{self.target.name}' with CMake ({self._build_type()})...")
        configure_cmd = [
            cmake, "-S", str(self.source_path), "-B", str(self.build_dir),
            f"-DCMAKE_BUILD_TYPE={self._build_type()}",
            *toolchain_args,
        ]
        proc = subprocess.run(configure_cmd, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if self.verbose and proc.stdout:
            _safe_print(proc.stdout)
        if proc.returncode != 0:
            raise RuntimeError(f"cmake configure failed:\n{proc.stderr.strip() or proc.stdout.strip()}")

        print(f"Building '{self.target.name}'...")
        build_cmd = [cmake, "--build", str(self.build_dir), "--config", self._build_type()]
        if self.project.jobs:
            build_cmd.extend(["--parallel", str(self.project.jobs)])
        proc = subprocess.run(build_cmd, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if proc.stdout:
            _safe_print(proc.stdout, end="" if proc.stdout.endswith("\n") else "\n")
        if proc.returncode != 0:
            raise RuntimeError(f"cmake build failed:\n{proc.stderr.strip()}")

        self.output_path = self._find_executable()
        self._ensure_gitignore()
        print(f"\nBuild complete: {self.target.name}")

    def run(self) -> int:
        if self.output_path is None:
            self.output_path = self._find_executable()
        if self.output_path is None:
            raise RuntimeError(
                f"No executable named '{_executable_name(self.target.name)}' found under {self.build_dir}\n"
                f"  Run 'stoke build' first, and make sure the CMake target produces an executable with that name."
            )
        print(f"Running: {self.output_path}\n")
        try:
            result = subprocess.run([str(self.output_path)], env=self.run_env())
            return result.returncode
        except KeyboardInterrupt:
            return 130

    def get_run_command(self) -> list[str]:
        if self.output_path is None:
            self.output_path = self._find_executable()
        if self.output_path is None:
            raise RuntimeError(
                f"No executable named '{_executable_name(self.target.name)}' found under {self.build_dir}\n"
                f"  Run 'stoke build' first."
            )
        return [str(self.output_path)]

    def _gitignore_entries(self) -> list[str]:
        return [".stoke/"]

    def test(self, verbose: bool = False) -> int:
        """ctest 실행 (cmake 설치 시 보통 같이 깔림). CTest가 등록돼 있어야 함(enable_testing()/add_test())."""
        ctest = shutil.which("ctest")
        if ctest is None:
            raise RuntimeError(
                "ctest not found in PATH (usually installed alongside cmake)."
            )
        cmd = [ctest, "--test-dir", str(self.build_dir), "--build-config", self._build_type(), "--output-on-failure"]
        if verbose:
            cmd.append("--verbose")
        print(f"Running: ctest --test-dir {self.build_dir}\n")
        try:
            result = subprocess.run(cmd, env=self.run_env())
            return result.returncode
        except KeyboardInterrupt:
            return 130
