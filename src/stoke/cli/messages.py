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

        # install/uninstall
        "add.help": "Add a library from a GitHub repository",
        "add.package": "Library name or owner/repo, optionally with a tag (fmt, fmt@12.2.1, gabime/spdlog)",
        "add.option": "CMake option for the library (repeatable)",
        "add.target": "Library target to link, if stoke can't tell (repeatable)",
        "remove.help": "Remove a library from CMakeLists.txt",
        "remove.package": "owner/repo, or the repository name",
        "check.help": "List libraries with a newer tag or new commits on their branch",
        "update.help": "Move libraries to the versions 'stoke check' lists",
        "update.package": "Only this library: owner/repo, or the repository name (default: all)",
        "install.help": "Install a gcc toolchain into the project",
        "install.tool": "'c' or 'cpp'",
        "uninstall.help": "Uninstall a project-local gcc toolchain",
        "uninstall.tool": "'c' or 'cpp'",

        # clean
        "reload.help": "Update this project's stoke files after upgrading stoke",
        "clean.help": "Delete the build directories",
        "clean.all": "Also delete lock file (full reset)",

        # init
        "init.help": "Initialize a new C/C++ project",
        "init.name": "Project name; creates a directory of that name (default: ask for the location and name)",
        "init.standard": "C/C++ standard, e.g. 20, c++23, c17 (default: c++20)",
        "init.packages": "Where library sources go: 'project' (.stoke/packages) or 'global' (~/.stoke/src, shared) (default: project)",

        # change
        "change.help": "Show or change project settings in stoke.lock",
        "change.key": "Setting: packages",
        "change.value": "New value. packages: 'project' (.stoke/packages) or 'global' (~/.stoke/src, shared)",

        # watch
        "watch.help": "Build and run, and do it again whenever a source file is saved",
        "watch.target": "Executable target (default: the one named after the project)",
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

        # test
        "test.help": "Build and run the tests with ctest",
        "test.target": "Only run tests whose name matches this regex",
        "test.debug": "Test the debug build (default)",
        "test.release": "Test the release build",
        "test.profile": "CMake build type",
        "test.verbose": "Show detailed test output",

        # self-update
        "self-update.help": "Update the standalone stoke binary to the latest release",
        "self-update.check": "Only check whether a newer version is available, don't install it",
        "self-update.yes": "Don't prompt for confirmation before updating",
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

        # install/uninstall
        "add.help": "GitHub 저장소의 라이브러리 추가",
        "add.package": "라이브러리 이름 또는 owner/repo, 필요하면 태그까지 (fmt, fmt@12.2.1, gabime/spdlog)",
        "add.option": "라이브러리에 넘길 CMake 옵션 (반복 가능)",
        "add.target": "링크할 라이브러리 타겟. stoke가 못 고를 때 지정 (반복 가능)",
        "remove.help": "CMakeLists.txt에서 라이브러리 제거",
        "remove.package": "owner/repo 또는 저장소 이름",
        "check.help": "새 태그나 브랜치의 새 커밋이 있는 라이브러리 목록",
        "update.help": "'stoke check'가 보여 준 버전으로 라이브러리 업데이트",
        "update.package": "이 라이브러리만: owner/repo 또는 저장소 이름 (기본: 전체)",
        "install.help": "프로젝트에 gcc 툴체인 설치",
        "install.tool": "'c' 또는 'cpp'",
        "uninstall.help": "프로젝트 로컬 gcc 툴체인 제거",
        "uninstall.tool": "'c' 또는 'cpp'",

        # clean
        "reload.help": "stoke를 업데이트한 뒤 프로젝트의 stoke 관련 파일 갱신",
        "clean.help": "빌드 폴더 삭제",
        "clean.all": "lock 파일도 삭제 (전체 초기화)",

        # init
        "init.help": "새 C/C++ 프로젝트 초기화",
        "init.name": "프로젝트 이름. 그 이름의 폴더를 만듦 (생략하면 위치와 이름을 물어봄)",
        "init.standard": "C/C++ 표준, 예: 20, c++23, c17 (기본값: c++20)",
        "init.packages": "라이브러리 소스를 둘 곳: 'project'(.stoke/packages) 또는 'global'(~/.stoke/src, 공유) (기본값: project)",

        # change
        "change.help": "stoke.lock의 프로젝트 설정 확인·변경",
        "change.key": "설정: packages",
        "change.value": "바꿀 값. packages: 'project'(.stoke/packages) 또는 'global'(~/.stoke/src, 공유)",

        # watch
        "watch.help": "빌드해 실행하고, 소스 파일이 저장되면 다시 빌드해 실행",
        "watch.target": "실행 파일 타겟 (기본: 프로젝트 이름과 같은 것)",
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

        # test
        "test.help": "빌드 후 ctest로 테스트 실행",
        "test.target": "이름이 이 정규식에 맞는 테스트만 실행",
        "test.debug": "Debug 빌드 테스트 (기본)",
        "test.release": "Release 빌드 테스트",
        "test.profile": "CMake 빌드 타입",
        "test.verbose": "상세 테스트 출력 표시",

        # self-update
        "self-update.help": "단일 실행 파일 배포판 stoke를 최신 릴리스로 업데이트",
        "self-update.check": "새 버전이 있는지 확인만 하고 설치는 안 함",
        "self-update.yes": "업데이트 전 확인 프롬프트 생략",
    },
}

def get_message(key: str) -> str:
    """환경변수 STOKE_LANG에 따라 언어별 메시지 반환."""
    lang = os.getenv("STOKE_LANG", "en")
    if lang not in MESSAGES:
        lang = "en"
    return MESSAGES[lang].get(key, MESSAGES["en"].get(key, key))
