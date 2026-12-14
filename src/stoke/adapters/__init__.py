from pathlib import Path

from stoke.adapters.base import BaseAdapter
from stoke.config import ProjectInfo, Target, Profile

def make_adapter(
    target: Target,
    project: ProjectInfo,
    project_root: Path,
    profile: Profile | None = None,
    verbose: bool = False,
) -> BaseAdapter:
    """target 설정에 맞는 C/C++ 어댑터를 생성해서 반환."""
    if project.dependencies and target.build_system:
        raise RuntimeError(
            f"[dependencies] is not supported for build_system = \"{target.build_system}\" yet "
            f"(target '{target.name}')"
        )
    if target.build_system == "cmake":
        from stoke.languages.cmake_adapter import CMakeAdapter
        return CMakeAdapter(target, project, project_root, profile=profile, verbose=verbose)
    if target.build_system == "meson":
        from stoke.languages.meson_adapter import MesonAdapter
        return MesonAdapter(target, project, project_root, profile=profile, verbose=verbose)
    if target.language == "c":
        from stoke.languages.c.adapter import CAdapter
        return CAdapter(target, project, project_root, profile=profile, verbose=verbose)
    if target.language == "cpp":
        from stoke.languages.cpp.adapter import CppAdapter
        return CppAdapter(target, project, project_root, profile=profile, verbose=verbose)
    raise RuntimeError(f"Unsupported language: '{target.language}' (only 'c' and 'cpp')")
