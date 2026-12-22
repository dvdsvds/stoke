import re
import sys
from pathlib import Path

from stoke import __version__
from stoke import git_setup
from stoke import lock, project
from stoke.editor import write_editor_files
from stoke.prompts import _prompt, _prompt_choice, _prompt_yes_no, _sanitize_project_name
from stoke.templates import write_project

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

# CMake가 예약한 타겟 이름이라 프로젝트 이름으로 쓰면 configure가 실패함
_RESERVED_NAMES = {"all", "clean", "help", "install", "test", "package", "package_source"}


def _select_standard(language: str) -> str:
    standards = list(reversed(_STANDARDS[language]))
    default = standards.index(_DEFAULT_STANDARD[language])
    label = "C++ standard" if language == "cpp" else "C standard"
    return standards[_prompt_choice(label, standards, default_index=default)]


def _select_editor() -> str:
    choices = [
        "VSCode      - .vscode/ (IntelliSense, build and F5 debugging)",
        "Vim/Neovim  - .clangd",
        "None",
    ]
    return ("vscode", "vim", "none")[_prompt_choice("Editor", choices, default_index=0)]


def _select_packages() -> str:
    choices = [
        "This project  - .stoke/packages (deleted with the project)",
        "Global        - ~/.stoke/src (shared by every project, downloaded once)",
    ]
    return (lock.PACKAGES_PROJECT, lock.PACKAGES_GLOBAL)[_prompt_choice("Library sources", choices, default_index=0)]


def _prompt_location() -> Path:
    """프로젝트 폴더를 만들 위치. 기본값은 현재 폴더, 상대 경로는 현재 폴더 기준."""
    while True:
        text = _prompt("Location", default=str(Path.cwd())).strip("\"' ")
        try:
            location = Path(text).expanduser().resolve()
            existing = next(p for p in (location, *location.parents) if p.exists())
        except (OSError, RuntimeError, ValueError, StopIteration):   # 없는 드라이브 등
            print(f"Can't use this location: {text}")
            continue
        if sys.platform == "win32" and re.search(r'[<>:"|?*]', str(location)[len(location.drive):]):
            print('A folder name can\'t contain any of < > : " | ? *')
            continue
        if existing.is_dir():
            return location
        print(f"Not a folder: {existing}")


def _confirm_existing(root: Path) -> bool:
    """이미 있는 폴더에 만들어도 되는지. 비어 있으면 묻지 않음."""
    if (root / "CMakeLists.txt").exists():
        print(f"CMakeLists.txt already exists at {root / 'CMakeLists.txt'}")
        return _prompt_yes_no("Overwrite it?", default=False)
    if root.is_dir() and any(root.iterdir()):
        print(f"{root} already exists and is not empty")
        return _prompt_yes_no("Create the project in it?", default=False)
    return True


def cmd_init() -> None:
    """대화형 프로젝트 초기화. <위치>/<프로젝트 이름>/ 폴더를 만들고 그 안에 생성."""
    _print_banner()

    # 1. 위치 + 프로젝트 이름
    location = _prompt_location()
    raw_name = _prompt("Project name", default="myapp")
    name = _sanitize_project_name(raw_name, "myapp")
    if name.lower() in _RESERVED_NAMES:
        name = f"{name}-app"
    if name != raw_name:
        print(f"Note: project name changed to '{name}' (letters/digits/-/_ only, not a CMake reserved word)")
    root = location / name
    if root.exists() and not root.is_dir():
        print(f"Error: {root} already exists and is not a folder", file=sys.stderr)
        sys.exit(1)
    if not _confirm_existing(root):
        print("Aborted.")
        return

    # 1.5. git 저장소 초기화 + GitHub 원격 생성 여부 (실제 실행은 파일 다 쓴 뒤 마지막에)
    git_choice = _prompt_git_setup(root, name)

    # 2. 언어 + 표준
    language = _select_language()
    standard = _select_standard(language)

    # 3. 에디터
    editor = _select_editor()

    # 4. 라이브러리 소스를 둘 곳 ('stoke change packages'로 나중에 바꿀 수 있음)
    packages = _select_packages()

    try:
        write_project(root, name, language, standard)
    except OSError as e:
        print(f"Error: could not create the project in {root}: {e}", file=sys.stderr)
        sys.exit(1)
    lock.set_packages_mode(root, packages)
    print(f"\nCreated {root / 'CMakeLists.txt'}")
    write_editor_files(root, name, editor)
    _apply_git_setup(root, git_choice, name)
    folder = name if location == Path.cwd().resolve() else str(root)
    print("Next:")
    print(f'  cd "{folder}"' if " " in folder else f"  cd {folder}")
    print("  stoke build")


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

def _checked_name(project_name: str | None, fallback: str) -> str:
    """인자로 받은 이름은 검증만 하고, 폴더 이름에서 온 것은 고쳐서 씀."""
    if project_name is None:
        name = _sanitize_project_name(Path.cwd().name, fallback)
        return f"{name}-app" if name.lower() in _RESERVED_NAMES else name
    sanitized = _sanitize_project_name(project_name, fallback)
    if sanitized != project_name or project_name.lower() in _RESERVED_NAMES:
        if sanitized.lower() in _RESERVED_NAMES:
            sanitized = f"{sanitized}-app"
        print(
            f"Error: invalid project name '{project_name}' (letters/digits/-/_ only, must start "
            f"with a letter, not a CMake reserved word). Try: {sanitized}",
            file=sys.stderr,
        )
        sys.exit(1)
    return project_name


def _refuse_existing(cmakelists: Path, yes: bool) -> None:
    if cmakelists.exists() and not yes:
        print(f"Error: CMakeLists.txt already exists at {cmakelists}", file=sys.stderr)
        print("  Pass --yes to overwrite.", file=sys.stderr)
        sys.exit(1)


def cmd_init_noninteractive(
    language: str | None = None,
    project_name: str | None = None,
    standard: str | None = None,
    yes: bool = False,
    create_dir: bool = False,
    editor: str = "none",
    packages: str = lock.PACKAGES_PROJECT,
) -> None:
    """비대화형 프로젝트 초기화 (create_dir=True면 ./<project_name>/ 을 만들고 그 안에 생성)."""
    language, standard = _resolve_standard(language, standard)
    name = _checked_name(project_name, "myapp")

    root = Path.cwd() / name if create_dir else Path.cwd()
    cmakelists = root / "CMakeLists.txt"
    _refuse_existing(cmakelists, yes)

    root.mkdir(parents=True, exist_ok=True)
    print(f"Initializing {standard} project '{name}'...")
    write_project(root, name, language, standard)
    lock.set_packages_mode(root, packages)

    print(f"Created {cmakelists}")
    write_editor_files(root, name, editor)
    cd_hint = f"cd {name} && " if create_dir else ""
    print(f"Next: run '{cd_hint}stoke build' to build your project.")
