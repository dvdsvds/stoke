"""CLI 메시지 다국어 지원."""
import os


MESSAGES = {
    "en": {
        # stoke
        "prog.description": "C/C++ package manager and build tool",

        # build
        "build.help": "Configure and build with CMake",
        "build.target": "CMake target (default: all)",
        "build.force": "Delete the build directory and build from scratch",
        "build.debug": "Debug build (default)",
        "build.release": "Release build",
        "build.profile": "CMake build type (e.g. RelWithDebInfo, MinSizeRel)",
        "build.verbose": "Show detailed build output",

        # c/cpp tools
        "c.help": "C compiler tools",
        "c.list.help": "List installed C compilers",
        "cpp.help": "C++ compiler tools",
        "cpp.list.help": "List installed C++ compilers",

        # install/uninstall
        "add.help": "Add a library from a GitHub repository",
        "add.package": "Library name or owner/repo, optionally with a tag (fmt, fmt@12.2.1, gabime/spdlog)",
        "add.option": "CMake option for the library (repeatable)",
        "add.target": "Library target to link, if stoke can't tell (repeatable)",
        "remove.help": "Remove a library from CMakeLists.txt",
        "remove.package": "owner/repo, or the repository name",
        "install.help": "Install a gcc toolchain into the project",
        "install.tool": "'c' or 'cpp'",
        "uninstall.help": "Uninstall a project-local gcc toolchain",
        "uninstall.tool": "'c' or 'cpp'",

        # clean
        "clean.help": "Delete the build directories",
        "clean.all": "Also delete lock file (full reset)",

        # init
        "init.help": "Initialize a new C/C++ project",
        "init.name": "Project name; creates a directory of that name (default: initialize the current directory)",
        "init.standard": "C/C++ standard, e.g. 20, c++23, c17 (default: c++20)",

        # watch
        "watch.help": "Watch for file changes and rebuild automatically",
        "watch.debug": "Debug build (default)",
        "watch.release": "Release build",
        "watch.profile": "CMake build type",
        "watch.verbose": "Show detailed build output",

        # run
        "run.help": "Build and run an executable target",
        "run.target": "Executable target (default: the one named after the project)",
        "run.debug": "Run debug build (default)",
        "run.release": "Run release build",
        "run.profile": "CMake build type",

        # hot-reload
        "hot-reload.help": "Watch, rebuild, and restart the running process on changes",
        "hot-reload.target": "Executable target",
        "hot-reload.debug": "Debug build (default)",
        "hot-reload.release": "Release build",
        "hot-reload.profile": "CMake build type",
        "hot-reload.verbose": "Show detailed build output",

        # test
        "test.help": "Build and run the tests with ctest",
        "test.target": "Only run tests whose name matches this regex",
        "test.debug": "Test the debug build (default)",
        "test.release": "Test the release build",
        "test.profile": "CMake build type",
        "test.verbose": "Show detailed test output",

        # exec
        "exec.help": "Run a command with the project-local gcc on PATH (e.g. 'stoke exec -- gcc --version')",
        "exec.command": "Command to run (put -- before it to separate from stoke's own flags)",

        # env
        "env.help": "Print a script that puts the project-local gcc on PATH",
        "env.shell": "Shell to generate for (default: powershell on Windows, bash elsewhere)",
        "env.off": "Print a script that removes what 'stoke env' added",

        # doctor
        "doctor.help": "Check cmake, compiler and lock file without building",
        "doctor.json": "Print machine-readable JSON instead of human-readable text",

        # self-update
        "self-update.help": "Update the standalone stoke binary to the latest release",
        "self-update.check": "Only check whether a newer version is available, don't install it",
        "self-update.yes": "Don't prompt for confirmation before updating",

        # completions
        "completions.help": "Print a shell completion script for bash/zsh/fish",
        "completions.shell": "Shell to generate a completion script for",

        # git
        "git.help": "Interactive menu to add/commit/push (requires an existing git repo)",

        # new
        "new.help": "Create a project in a subdirectory and add_subdirectory() it from here",
        "new.name": "Project name (also the subdirectory name)",
        "new.language": "'c' or 'cpp' (default: cpp)",
        "new.version": "C/C++ standard, e.g. 20, c++23, c17",
    },
    "ko": {
        # stoke
        "prog.description": "C/C++ 패키지 매니저 겸 빌드 툴",

        # build
        "build.help": "CMake로 configure 후 빌드",
        "build.target": "CMake 타겟 (기본: 전체)",
        "build.force": "빌드 폴더를 지우고 처음부터 빌드",
        "build.debug": "Debug 빌드 (기본)",
        "build.release": "Release 빌드",
        "build.profile": "CMake 빌드 타입 (예: RelWithDebInfo, MinSizeRel)",
        "build.verbose": "상세 빌드 출력 표시",

        # c/cpp tools
        "c.help": "C 컴파일러 도구",
        "c.list.help": "설치된 C 컴파일러 목록",
        "cpp.help": "C++ 컴파일러 도구",
        "cpp.list.help": "설치된 C++ 컴파일러 목록",

        # install/uninstall
        "add.help": "GitHub 저장소의 라이브러리 추가",
        "add.package": "라이브러리 이름 또는 owner/repo, 필요하면 태그까지 (fmt, fmt@12.2.1, gabime/spdlog)",
        "add.option": "라이브러리에 넘길 CMake 옵션 (반복 가능)",
        "add.target": "링크할 라이브러리 타겟. stoke가 못 고를 때 지정 (반복 가능)",
        "remove.help": "CMakeLists.txt에서 라이브러리 제거",
        "remove.package": "owner/repo 또는 저장소 이름",
        "install.help": "프로젝트에 gcc 툴체인 설치",
        "install.tool": "'c' 또는 'cpp'",
        "uninstall.help": "프로젝트 로컬 gcc 툴체인 제거",
        "uninstall.tool": "'c' 또는 'cpp'",

        # clean
        "clean.help": "빌드 폴더 삭제",
        "clean.all": "lock 파일도 삭제 (전체 초기화)",

        # init
        "init.help": "새 C/C++ 프로젝트 초기화",
        "init.name": "프로젝트 이름. 그 이름의 폴더를 만듦 (생략하면 현재 폴더를 초기화)",
        "init.standard": "C/C++ 표준, 예: 20, c++23, c17 (기본값: c++20)",

        # watch
        "watch.help": "파일 변경 감시 및 자동 재빌드",
        "watch.debug": "Debug 빌드 (기본)",
        "watch.release": "Release 빌드",
        "watch.profile": "CMake 빌드 타입",
        "watch.verbose": "상세 빌드 출력 표시",

        # run
        "run.help": "빌드 후 실행 파일 타겟 실행",
        "run.target": "실행 파일 타겟 (기본: 프로젝트 이름과 같은 것)",
        "run.debug": "Debug 빌드 실행 (기본)",
        "run.release": "Release 빌드 실행",
        "run.profile": "CMake 빌드 타입",

        # hot-reload
        "hot-reload.help": "감시, 재빌드, 실행 프로세스 재시작",
        "hot-reload.target": "실행 파일 타겟",
        "hot-reload.debug": "Debug 빌드 (기본)",
        "hot-reload.release": "Release 빌드",
        "hot-reload.profile": "CMake 빌드 타입",
        "hot-reload.verbose": "상세 빌드 출력 표시",

        # test
        "test.help": "빌드 후 ctest로 테스트 실행",
        "test.target": "이름이 이 정규식에 맞는 테스트만 실행",
        "test.debug": "Debug 빌드 테스트 (기본)",
        "test.release": "Release 빌드 테스트",
        "test.profile": "CMake 빌드 타입",
        "test.verbose": "상세 테스트 출력 표시",

        # exec
        "exec.help": "프로젝트 로컬 gcc를 PATH에 얹은 채로 명령 실행 (예: 'stoke exec -- gcc --version')",
        "exec.command": "실행할 명령 (stoke 자체 플래그와 구분하려면 앞에 -- 를 붙일 것)",

        # env
        "env.help": "프로젝트 로컬 gcc를 PATH에 올리는 스크립트 출력",
        "env.shell": "생성할 셸 (기본: Windows는 powershell, 그 외 bash)",
        "env.off": "'stoke env'가 추가한 항목을 제거하는 스크립트 출력",

        # doctor
        "doctor.help": "빌드 없이 cmake, 컴파일러, lock 파일 점검",
        "doctor.json": "사람이 읽는 텍스트 대신 기계가 읽는 JSON 출력",

        # self-update
        "self-update.help": "단일 실행 파일 배포판 stoke를 최신 릴리스로 업데이트",
        "self-update.check": "새 버전이 있는지 확인만 하고 설치는 안 함",
        "self-update.yes": "업데이트 전 확인 프롬프트 생략",

        # completions
        "completions.help": "bash/zsh/fish용 셸 자동완성 스크립트 출력",
        "completions.shell": "자동완성 스크립트를 생성할 셸",

        # git
        "git.help": "add/commit/push 대화형 메뉴 (기존 git 저장소 필요)",

        # new
        "new.help": "하위 폴더에 프로젝트를 만들고 여기서 add_subdirectory()로 연결",
        "new.name": "프로젝트 이름 (서브디렉토리 이름으로도 씀)",
        "new.language": "'c' 또는 'cpp' (기본값: cpp)",
        "new.version": "C/C++ 표준, 예: 20, c++23, c17",
    },
}

def get_message(key: str) -> str:
    """환경변수 STOKE_LANG에 따라 언어별 메시지 반환."""
    lang = os.getenv("STOKE_LANG", "en")
    if lang not in MESSAGES:
        lang = "en"
    return MESSAGES[lang].get(key, MESSAGES["en"].get(key, key))
