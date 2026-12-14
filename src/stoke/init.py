import re
import sys
from pathlib import Path

from stoke import __version__
from stoke import git_setup
from stoke.prompts import _prompt, _prompt_choice, _prompt_yes_no, _sanitize_project_name
from stoke.languages.c.init import (
    _select_c_standard,
    _write_stoke_toml_c,
    _write_example_c,
)
from stoke.languages.cpp.init import (
    _select_cpp_standard,
    _write_stoke_toml_cpp,
    _write_example_cpp,
)

def _select_lock_mode() -> str:
    """lock 파일 위치 선택."""
    choices = [
        "commit  - Lock file at project root (stoke.lock), commit to git for team reproducibility",
        "local   - Lock file inside .stoke/ (gitignored), each developer has their own",
    ]
    selected = _prompt_choice(
        "Lock file mode",
        choices,
        default_index=0,
    )
    return "commit" if selected == 0 else "local"

_IDE_CHOICES = ["vscode", "none"]

def _select_ide() -> str:
    """IDE 통합 파일 종류 선택."""
    choices = [
        "VSCode   - .vscode/ settings + compile_commands.json",
        "None     - don't generate any IDE integration files",
    ]
    selected = _prompt_choice("IDE integration", choices, default_index=0)
    return _IDE_CHOICES[selected]

def _write_ide_setting(stoke_toml_path: Path, ide: str) -> None:
    """stoke.toml의 lock_mode 줄 뒤에 ide 설정을 끼워넣음 ("vscode"는 기본값이라 안 씀)."""
    if ide == "vscode":
        return
    text = stoke_toml_path.read_text(encoding="utf-8")
    text = re.sub(
        r'(?m)^(lock_mode = ".+")$',
        rf'\1\nide = "{ide}"',
        text,
        count=1,
    )
    stoke_toml_path.write_text(text, encoding="utf-8")

def _select_language() -> str:
    selected = _prompt_choice("Language", ["C++  (.cpp)", "C    (.c)"], default_index=0)
    return ["cpp", "c"][selected]

_BANNER = r"""
            __            __
    _____  / /_  ____    / /__  ___
   / ___/ / __/ / __ \  / //_/ / _ \
  (__  ) / /_  / /_/ / / ,<   /  __/
 /____/  \__/  \____/ /_/|_|  \___/
"""

def _print_banner() -> None:
    print(f"\033[1;38;5;208m{_BANNER}\033[0m")
    print(f"\033[2m v{__version__} — C/C++ package manager and build tool")
    print(f" https://dvdsvds.github.io/stoke/\033[0m\n")

def _prompt_git_setup(cwd: Path, project_name: str) -> dict:
    """git init + GitHub 원격 생성/연결 여부를 미리 물어봄 (실제 실행은 파일 다 쓴 뒤 맨 마지막에, _apply_git_setup)."""
    choice = {"init_git": False, "remote_mode": None, "owner": None, "repo_name": None, "private": True}

    parent_repo = git_setup.find_parent_git_repo(cwd)
    if parent_repo is not None:
        print(f"Already inside a git repository ({parent_repo}) -- skipping git init.")
        return choice

    if not git_setup.is_git_installed():
        if _prompt_yes_no("Git isn't installed on this system. Install it now?", default=True):
            if not git_setup.install_git_globally():
                print("Git installation failed or was skipped -- continuing without git.")
                return choice
        else:
            return choice

    if not _prompt_yes_no("Initialize a git repo?", default=True):
        return choice
    choice["init_git"] = True

    remote_choices = [
        "Skip     - don't set up a GitHub remote",
        "Create   - create a new GitHub repo",
        "Link     - connect to an existing GitHub repo",
    ]
    remote_selection = _prompt_choice("GitHub remote", remote_choices, default_index=0)
    if remote_selection == 0:
        return choice

    if not git_setup.is_gh_available():
        print("GitHub CLI ('gh') not installed or not logged in -- skipping remote setup.")
        print("  Install: https://cli.github.com, then run 'gh auth login'.")
        return choice

    owners = git_setup.list_github_owners()
    if not owners:
        print("Warning: couldn't determine your GitHub account/orgs -- skipping remote setup.")
        return choice

    if remote_selection == 1:
        private = _prompt_choice("Repository visibility", ["Private", "Public"], default_index=0) == 0

        owner_index = _prompt_choice("Create under which account/organization?", owners, default_index=0)
        owner = owners[owner_index]

        repo_name = project_name
        while git_setup.github_repo_exists(owner, repo_name):
            print(f"'{owner}/{repo_name}' already exists on GitHub.")
            repo_name = _prompt("Repository name", default=f"{repo_name}-2")

        choice["remote_mode"] = "create"
        choice["owner"] = owner
        choice["repo_name"] = repo_name
        choice["private"] = private
        return choice

    # remote_selection == 2: 기존 저장소에 연결
    owner_index = _prompt_choice("Which account/organization owns the repo?", owners, default_index=0)
    owner = owners[owner_index]

    repos = git_setup.list_github_repos(owner)
    if repos:
        repo_choices = repos + ["(enter a name manually)"]
        repo_index = _prompt_choice("Which repository?", repo_choices, default_index=0)
        if repo_index == len(repos):
            repo_name = _prompt("Repository name")
        else:
            repo_name = repos[repo_index]
    else:
        repo_name = _prompt("Repository name")

    if not git_setup.github_repo_exists(owner, repo_name):
        print(f"Warning: '{owner}/{repo_name}' doesn't exist on GitHub -- skipping remote setup.")
        return choice

    choice["remote_mode"] = "link"
    choice["owner"] = owner
    choice["repo_name"] = repo_name
    return choice

def _write_readme(cwd: Path, project_name: str) -> None:
    readme_path = cwd / "README.md"
    if readme_path.exists():
        return
    readme_path.write_text(
        f"# {project_name}\n\n"
        f"Scaffolded with [stoke](https://github.com/dvdsvds/stoke).\n\n"
        f"## Getting started\n\n"
        f"```bash\nstoke build\nstoke run\n```\n",
        encoding="utf-8",
    )

def _apply_git_setup(cwd: Path, choice: dict, project_name: str) -> None:
    """프로젝트 파일을 다 쓴 뒤에 호출 -- git init 성공하면 README.md 추가하고 바로 첫 커밋까지 함
    (lock_mode="local"이라도 상관없음, .gitignore가 이미 뭘 빼야 할지 알아서 처리함)."""
    if not choice["init_git"]:
        return
    if not git_setup.git_init(cwd):
        print("Warning: 'git init' failed.")
        return
    print(f"Initialized git repo in {cwd}")

    _write_readme(cwd, project_name)
    if git_setup.git_commit_all(cwd, "Initial commit (scaffolded with stoke)"):
        print("Created initial commit")
    else:
        print("Warning: initial commit failed.")

    if choice["owner"] is None:
        return
    if choice["remote_mode"] == "link":
        url = git_setup.link_github_remote(cwd, choice["owner"], choice["repo_name"])
        if url:
            print(f"Linked existing GitHub repo as 'origin': {url}")
    else:
        url = git_setup.create_github_remote(cwd, choice["owner"], choice["repo_name"], choice["private"])
        if url:
            print(f"Created GitHub repo and added as 'origin': {url}")

def cmd_init() -> None:
    """대화형 프로젝트 초기화."""
    cwd = Path.cwd()
    stoke_toml_path = cwd / "stoke.toml"

    # 이미 있으면 덮어쓸지 확인
    if stoke_toml_path.exists():
        print(f"stoke.toml already exists at {stoke_toml_path}")
        if not _prompt_yes_no("Overwrite (start over with a new stoke.toml)?", default=False):
            print("Aborted.")
            return

    _print_banner()

    # 1. 프로젝트 이름
    default_name = _sanitize_project_name(cwd.name, "myapp")
    raw_name = _prompt("Project name", default=default_name)
    project_name = _sanitize_project_name(raw_name, "myapp")
    if project_name != raw_name:
        print(f"Note: project name sanitized to '{project_name}' (letters/digits/-/_ only, must start with a letter)")

    # 1.5. git 저장소 초기화 + GitHub 원격 생성 여부 (실제 실행은 파일 다 쓴 뒤 마지막에)
    git_choice = _prompt_git_setup(cwd, project_name)

    # 2. 언어 + 표준
    language = _select_language()
    standard = _select_cpp_standard() if language == "cpp" else _select_c_standard()

    # 3. lock 모드 / IDE 통합
    lock_mode = _select_lock_mode()
    ide = _select_ide()

    print(f"\nCreate stoke.toml: {stoke_toml_path}")
    _write_project(cwd, project_name, language, standard, lock_mode)
    _write_ide_setting(stoke_toml_path, ide)
    print(f"\nCreated {stoke_toml_path}")
    _apply_git_setup(cwd, git_choice, project_name)
    print("Next: run 'stoke build' to build your project.")

def _write_project(root: Path, name: str, language: str, standard: str, lock_mode: str) -> None:
    """stoke.toml + 예시 소스 파일 생성."""
    if language == "cpp":
        _write_stoke_toml_cpp(root / "stoke.toml", name, standard, lock_mode)
        _write_example_cpp(root)
    else:
        _write_stoke_toml_c(root / "stoke.toml", name, standard, lock_mode)
        _write_example_c(root)

_STANDARDS = {
    "c": ["c89", "c99", "c11", "c17"],
    "cpp": ["c++11", "c++14", "c++17", "c++20", "c++23"],
}
_DEFAULT_STANDARD = {"c": "c17", "cpp": "c++20"}

def _resolve_standard(language: str | None, standard: str | None) -> tuple[str, str]:
    """(언어, 표준) 결정. "20" / "c++20" / "cpp20" / "c17" 형태를 받음."""
    if standard is None:
        language = language or "cpp"
        return language, _DEFAULT_STANDARD[language]

    text = standard.lower().replace("cpp", "c++")
    if text.isdigit():
        language = language or "cpp"
        text = ("c++" if language == "cpp" else "c") + text
    else:
        language = language or ("cpp" if text.startswith("c++") else "c")

    if text not in _STANDARDS[language]:
        print(f"Error: '{standard}' is not a {language} standard", file=sys.stderr)
        print(f"Supported: {', '.join(_STANDARDS[language])}", file=sys.stderr)
        sys.exit(1)
    return language, text

def cmd_init_workspace(project_name: str | None = None, yes: bool = False) -> None:
    """워크스페이스 루트 stoke.toml 생성 -- 언어/타겟 없이 [workspace] members만 가짐 (모노레포 루트용, 'stoke new'로 멤버 추가)."""
    cwd = Path.cwd()
    stoke_toml_path = cwd / "stoke.toml"

    if stoke_toml_path.exists() and not yes:
        print(f"Error: stoke.toml already exists at {stoke_toml_path}", file=sys.stderr)
        print("  Pass --yes to overwrite.", file=sys.stderr)
        sys.exit(1)

    project_name = project_name or cwd.name
    sanitized = _sanitize_project_name(project_name, "myworkspace")
    if sanitized != project_name:
        print(
            f"Error: project name '{project_name}' contains invalid characters "
            f"(letters/digits/-/_ only, must start with a letter). Try: --name={sanitized}",
            file=sys.stderr,
        )
        sys.exit(1)

    content = f'''[project]
name = "{project_name}"
version = "0.1.0"

[workspace]
members = []
'''
    stoke_toml_path.write_text(content, encoding="utf-8")
    print(f"Created workspace root {stoke_toml_path}")
    print(f"Next: run 'stoke new <name>' to add a project.")

def cmd_init_noninteractive(
    language: str | None = None,
    project_name: str | None = None,
    standard: str | None = None,
    lock_mode: str = "commit",
    yes: bool = False,
    create_dir: bool = False,
) -> None:
    """비대화형 프로젝트 초기화 (create_dir=True면 ./<project_name>/ 을 만들고 그 안에 생성)."""
    language, standard = _resolve_standard(language, standard)

    cwd = Path.cwd()
    if project_name is not None:
        sanitized = _sanitize_project_name(project_name, "myapp")
        if sanitized != project_name:
            print(
                f"Error: project name '{project_name}' contains invalid characters "
                f"(letters/digits/-/_ only, must start with a letter). Try: {sanitized}",
                file=sys.stderr,
            )
            sys.exit(1)
    else:
        project_name = _sanitize_project_name(cwd.name, "myapp")

    root = cwd / project_name if create_dir else cwd
    stoke_toml_path = root / "stoke.toml"

    if stoke_toml_path.exists() and not yes:
        print(f"Error: stoke.toml already exists at {stoke_toml_path}", file=sys.stderr)
        print("  Pass --yes to overwrite.", file=sys.stderr)
        sys.exit(1)

    root.mkdir(parents=True, exist_ok=True)
    print(f"Initializing {standard} project '{project_name}'...")
    _write_project(root, project_name, language, standard, lock_mode)

    print(f"Created {stoke_toml_path}")
    cd_hint = f"cd {project_name} && " if create_dir else ""
    print(f"Next: run '{cd_hint}stoke build' to build your project.")
