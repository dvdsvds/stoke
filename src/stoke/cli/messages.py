"""CLI 메시지 다국어 지원."""
import os


MESSAGES = {
    "en": {
        # stoke
        "prog.description": "C/C++ package manager and build tool",

        # build
        "build.help": "Build a target",
        "build.target": "Target name",
        "build.force": "Ignore cache and rebuild everything",
        "build.all": "Build every member of the workspace (run at a workspace root created with 'stoke init --workspace')",
        "build.debug": "Debug build (default): -O0 -g, easy to debug",
        "build.release": "Release build: -O2, optimized for deployment",
        "build.profile": "Custom build profile name (defined in stoke.toml)",
        "build.verbose": "Show detailed build output",

        # c/cpp tools
        "c.help": "C compiler tools",
        "c.list.help": "List installed C compilers",
        "cpp.help": "C++ compiler tools",
        "cpp.list.help": "List installed C++ compilers",

        # install/uninstall
        "add.help": "Add a library to [dependencies]",
        "add.package": "Package name, optionally with a version requirement (fmt, fmt@11.2.0 or fmt@^11)",
        "remove.help": "Remove a library from [dependencies]",
        "remove.package": "Package name",
        "install.help": "Install a gcc toolchain into the project",
        "install.tool": "'c' or 'cpp'",
        "uninstall.help": "Uninstall a project-local gcc toolchain",
        "uninstall.tool": "'c' or 'cpp'",

        # clean
        "clean.help": "Clean build artifacts",
        "clean.all": "Also delete lock file (full reset)",
        "clean.target": "Target name (default: all targets)",

        # init
        "init.help": "Initialize a new C/C++ project",
        "init.name": "Project name; creates a directory of that name (default: initialize the current directory)",
        "init.standard": "C/C++ standard, e.g. 20, c++23, c17 (default: c++20)",

        # watch
        "watch.help": "Watch for file changes and rebuild automatically",
        "watch.target": "Target name",
        "watch.debug": "Debug build (default)",
        "watch.release": "Release build",
        "watch.profile": "Custom build profile name",
        "watch.verbose": "Show detailed build output",

        # run
        "run.help": "Run the built target",
        "run.target": "Target name, or a source file name with its own main()",
        "run.debug": "Run debug build (default)",
        "run.release": "Run release build",
        "run.profile": "Run specific custom profile build",

        # ide-sync
        "ide-sync.help": "Scan for stoke projects and generate workspace .vscode/settings.json",

        # hot-reload
        "hot-reload.help": "Watch, rebuild, and restart the running process on changes",
        "hot-reload.target": "Target name",
        "hot-reload.debug": "Debug build (default)",
        "hot-reload.release": "Release build",
        "hot-reload.profile": "Custom build profile name",
        "hot-reload.verbose": "Show detailed build output",

        # test
        "test.help": "Run the target's tests (doctest, ctest or meson test)",
        "test.target": "Target name",
        "test.debug": "Use the debug build's test output directory",
        "test.release": "Use the release build's test output directory",
        "test.profile": "Custom build profile name",
        "test.verbose": "Show detailed test output",
        "test.all": "Test every member of the workspace (run at a workspace root created with 'stoke init --workspace')",

        # exec
        "exec.help": "Run a command with the project-local gcc on PATH (e.g. 'stoke exec -- gcc --version')",
        "exec.command": "Command to run (put -- before it to separate from stoke's own flags)",
        "exec.target": "Target name (default: first target)",

        # env
        "env.help": "Print a script that puts the project-local gcc on PATH",
        "env.shell": "Shell to generate for (default: powershell on Windows, bash elsewhere)",
        "env.off": "Print a script that removes what 'stoke env' added",

        # doctor
        "doctor.help": "Diagnose the target's environment (compiler, lock file) without building anything",
        "doctor.target": "Target name (default: first target)",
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

        # cache-server
        "cache-server.help": "Run a reference HTTP server for STOKE_REMOTE_CACHE_URL (a simple key-value blob store, file-backed)",
        "cache-server.port": "Port to listen on (default: 8080)",
        "cache-server.dir": "Directory to store cache entries in (default: ./stoke-cache)",
        "cache-server.user": "Require HTTP Basic Auth with this username (matches STOKE_REMOTE_CACHE_USER on the client)",
        "cache-server.password": "Password for --user (matches STOKE_REMOTE_CACHE_PASSWORD on the client)",
        "cache-server.host": "Address to bind to (default: 127.0.0.1, localhost only -- pass 0.0.0.0 to accept connections from other machines)",
        "cache-server.cert": "TLS certificate file (with --key, serves HTTPS instead of plain HTTP)",
        "cache-server.key": "TLS private key file (with --cert)",
        "cache-server.max_upload_mb": "Reject uploads larger than this many MB (default: 200)",

        # new
        "new.help": "Create a new project as its own subdirectory (for a monorepo -- adds it to the workspace's members if run inside one)",
        "new.name": "Project name (also the subdirectory name)",
        "new.language": "'c' or 'cpp' (default: cpp)",
        "new.version": "C/C++ standard, e.g. 20, c++23, c17",
        "new.lock_mode": "Lock file mode (default commit)",
    },
    "ko": {
        # stoke
        "prog.description": "C/C++ 패키지 매니저 겸 빌드 툴",

        # build
        "build.help": "타겟 빌드",
        "build.target": "타겟 이름",
        "build.force": "캐시 무시하고 전체 재빌드",
        "build.all": "워크스페이스의 모든 멤버 빌드 ('stoke init --workspace'로 만든 워크스페이스 루트에서 실행)",
        "build.debug": "Debug 빌드 (기본): -O0 -g, 디버깅 편함",
        "build.release": "Release 빌드: -O2, 배포용 최적화",
        "build.profile": "커스텀 빌드 프로파일 이름 (stoke.toml에서 정의)",
        "build.verbose": "상세 빌드 출력 표시",

        # c/cpp tools
        "c.help": "C 컴파일러 도구",
        "c.list.help": "설치된 C 컴파일러 목록",
        "cpp.help": "C++ 컴파일러 도구",
        "cpp.list.help": "설치된 C++ 컴파일러 목록",

        # install/uninstall
        "add.help": "[dependencies]에 라이브러리 추가",
        "add.package": "패키지 이름, 필요하면 버전 조건까지 (fmt, fmt@11.2.0, fmt@^11)",
        "remove.help": "[dependencies]에서 라이브러리 제거",
        "remove.package": "패키지 이름",
        "install.help": "프로젝트에 gcc 툴체인 설치",
        "install.tool": "'c' 또는 'cpp'",
        "uninstall.help": "프로젝트 로컬 gcc 툴체인 제거",
        "uninstall.tool": "'c' 또는 'cpp'",

        # clean
        "clean.help": "빌드 산출물 정리",
        "clean.all": "lock 파일도 삭제 (전체 초기화)",
        "clean.target": "타겟 이름 (기본: 모든 타겟)",

        # init
        "init.help": "새 C/C++ 프로젝트 초기화",
        "init.name": "프로젝트 이름. 그 이름의 폴더를 만듦 (생략하면 현재 폴더를 초기화)",
        "init.standard": "C/C++ 표준, 예: 20, c++23, c17 (기본값: c++20)",

        # watch
        "watch.help": "파일 변경 감시 및 자동 재빌드",
        "watch.target": "타겟 이름",
        "watch.debug": "Debug 빌드 (기본)",
        "watch.release": "Release 빌드",
        "watch.profile": "커스텀 빌드 프로파일 이름",
        "watch.verbose": "상세 빌드 출력 표시",

        # run
        "run.help": "빌드된 타겟 실행",
        "run.target": "타겟 이름, 또는 main()이 있는 소스 파일 이름",
        "run.debug": "Debug 빌드 실행 (기본)",
        "run.release": "Release 빌드 실행",
        "run.profile": "특정 커스텀 프로파일 빌드 실행",

        # ide-sync
        "ide-sync.help": "stoke 프로젝트 스캔 및 워크스페이스 .vscode/settings.json 생성",

        # hot-reload
        "hot-reload.help": "감시, 재빌드, 실행 프로세스 재시작",
        "hot-reload.target": "타겟 이름",
        "hot-reload.debug": "Debug 빌드 (기본)",
        "hot-reload.release": "Release 빌드",
        "hot-reload.profile": "커스텀 빌드 프로파일 이름",
        "hot-reload.verbose": "상세 빌드 출력 표시",

        # test
        "test.help": "타겟의 테스트 실행 (doctest, ctest, meson test)",
        "test.target": "타겟 이름",
        "test.debug": "Debug 빌드의 테스트 출력 디렉토리 사용",
        "test.release": "Release 빌드의 테스트 출력 디렉토리 사용",
        "test.profile": "커스텀 빌드 프로파일 이름",
        "test.verbose": "상세 테스트 출력 표시",
        "test.all": "워크스페이스의 모든 멤버 테스트 ('stoke init --workspace'로 만든 워크스페이스 루트에서 실행)",

        # exec
        "exec.help": "프로젝트 로컬 gcc를 PATH에 얹은 채로 명령 실행 (예: 'stoke exec -- gcc --version')",
        "exec.command": "실행할 명령 (stoke 자체 플래그와 구분하려면 앞에 -- 를 붙일 것)",
        "exec.target": "타겟 이름 (기본값: 첫 번째 타겟)",

        # env
        "env.help": "프로젝트 로컬 gcc를 PATH에 올리는 스크립트 출력",
        "env.shell": "생성할 셸 (기본: Windows는 powershell, 그 외 bash)",
        "env.off": "'stoke env'가 추가한 항목을 제거하는 스크립트 출력",

        # doctor
        "doctor.help": "아무것도 빌드하지 않고 타겟 환경(컴파일러, lock 파일) 진단",
        "doctor.target": "타겟 이름 (기본값: 첫 번째 타겟)",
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

        # cache-server
        "cache-server.help": "STOKE_REMOTE_CACHE_URL용 레퍼런스 HTTP 서버 실행 (파일 기반 단순 키-값 저장소)",
        "cache-server.port": "리스닝할 포트 (기본값: 8080)",
        "cache-server.dir": "캐시 항목을 저장할 디렉토리 (기본값: ./stoke-cache)",
        "cache-server.user": "이 사용자명으로 HTTP Basic Auth 요구 (클라이언트의 STOKE_REMOTE_CACHE_USER와 매칭)",
        "cache-server.password": "--user의 비밀번호 (클라이언트의 STOKE_REMOTE_CACHE_PASSWORD와 매칭)",
        "cache-server.host": "바인딩할 주소 (기본값: 127.0.0.1, localhost 전용 -- 다른 머신에서 접속받으려면 0.0.0.0 지정)",
        "cache-server.cert": "TLS 인증서 파일 (--key와 같이 주면 평문 HTTP 대신 HTTPS로 서빙)",
        "cache-server.key": "TLS 개인키 파일 (--cert와 같이)",
        "cache-server.max_upload_mb": "이 MB보다 큰 업로드는 거부 (기본값: 200)",

        # new
        "new.help": "새 프로젝트를 독립된 서브디렉토리로 생성 (모노레포용 -- 워크스페이스 안에서 실행하면 members에 자동 추가)",
        "new.name": "프로젝트 이름 (서브디렉토리 이름으로도 씀)",
        "new.language": "'c' 또는 'cpp' (기본값: cpp)",
        "new.version": "C/C++ 표준, 예: 20, c++23, c17",
        "new.lock_mode": "Lock 파일 모드 (기본값 commit)",
    },
}

def get_message(key: str) -> str:
    """환경변수 STOKE_LANG에 따라 언어별 메시지 반환."""
    lang = os.getenv("STOKE_LANG", "en")
    if lang not in MESSAGES:
        lang = "en"
    return MESSAGES[lang].get(key, MESSAGES["en"].get(key, key))
