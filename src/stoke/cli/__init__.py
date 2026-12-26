"""stoke CLI 진입점."""
import argparse
import re
import shutil
import sys
from pathlib import Path

from stoke import __version__
from stoke.cmake_deps import sync
from stoke.cli.packages import cmd_add, cmd_remove
from stoke.cli.messages import get_message as _

from stoke.cli.utils import resolve_profile_from_args, add_debug_release_profile_args
from stoke.cli.build import cmd_build, cmd_run, cmd_watch, cmd_test, cmd_reload
from stoke.cli.clean import cmd_clean
from stoke.cli.change import cmd_change
from stoke.cli.update import cmd_check, cmd_update
from stoke.cli.install_lang import (
    cmd_install_language,
    cmd_list_language_versions,
    cmd_uninstall_language,
    SUPPORTED_LANGUAGES,
)
from stoke.cli.self_update import cmd_self_update
from stoke.init import cmd_init, cmd_init_noninteractive

def _help_formatter(prog):
    """기본 HelpFormatter보다 넓게(터미널 폭까지) + 설명 칸을 더 띄움."""
    width = min(shutil.get_terminal_size(fallback=(100, 24)).columns - 2, 100)
    return argparse.HelpFormatter(prog, max_help_position=32, width=width)

_INVALID_CHOICE_RE = re.compile(
    r"^argument ([^:]+): invalid choice: '([^']+)' \(choose from (.+)\)$"
)

class _StokeArgumentParser(argparse.ArgumentParser):
    """invalid-choice 에러를 한 줄 콤마 나열 대신 후보를 한 줄에 하나씩 보여주도록 재포맷."""

    def error(self, message):
        match = _INVALID_CHOICE_RE.match(message)
        if match:
            arg, choice, options = match.groups()
            option_list = [o.strip().strip("'\"") for o in options.split(",")]
            self.print_usage(sys.stderr)
            print(f"{self.prog}: error: '{choice}' isn't a valid {arg}. Choose from:", file=sys.stderr)
            for opt in option_list:
                print(f"  {opt}", file=sys.stderr)
            self.exit(2)
        super().error(message)

def _build_parser():
    """argparse 파서 구성."""
    parser = _StokeArgumentParser(
        prog="stoke",
        description=_("prog.description"),
        formatter_class=_help_formatter,
    )
    parser.add_argument(
        "-V", "--version",
        action="version",
        version=f"stoke {__version__}",
    )
    subparsers = parser.add_subparsers(dest="command", required=True, metavar="<command>", parser_class=_StokeArgumentParser)

    # stoke build
    build_parser = subparsers.add_parser("build", help=_("build.help"), formatter_class=_help_formatter)
    build_parser.add_argument("target", nargs="?", help=_("build.target"))
    build_parser.add_argument("--force", action="store_true", help=_("build.force"))
    add_debug_release_profile_args(build_parser, "build")

    # stoke install <c|cpp>
    install_parser = subparsers.add_parser("install", help=_("install.help"), formatter_class=_help_formatter)
    install_parser.add_argument("tool", choices=list(SUPPORTED_LANGUAGES), metavar="<tool>", help=_("install.tool"))
    install_parser.add_argument("--version", default="latest", help="Version (default: latest)")
    install_parser.add_argument("--list", action="store_true", help="List available versions")
    install_parser.add_argument("--base-url", help="Override the version metadata base URL (default: STOKE_VERSION_API_BASE env var, or stoke's own endpoint). For mirroring on a locked-down network.")

    # stoke uninstall <c|cpp>
    uninstall_parser = subparsers.add_parser("uninstall", help=_("uninstall.help"), formatter_class=_help_formatter)
    uninstall_parser.add_argument("tool", choices=list(SUPPORTED_LANGUAGES), metavar="<tool>", help=_("uninstall.tool"))
    uninstall_parser.add_argument("--version", help="Version to uninstall (optional)")

    # stoke add <owner>/<repo>[@tag] / remove <name>
    add_parser = subparsers.add_parser("add", help=_("add.help"), formatter_class=_help_formatter)
    add_parser.add_argument("package", help=_("add.package"), metavar="<name>[@tag]")
    add_parser.add_argument("-D", "--option", action="append", default=[], metavar="NAME=VALUE", help=_("add.option"))
    add_parser.add_argument("--target", action="append", default=[], metavar="<target>", help=_("add.target"))
    remove_parser = subparsers.add_parser("remove", help=_("remove.help"), formatter_class=_help_formatter)
    remove_parser.add_argument("package", help=_("remove.package"), metavar="<name>")

    # stoke check [name] / update [name]
    check_parser = subparsers.add_parser("check", help=_("check.help"), formatter_class=_help_formatter)
    check_parser.add_argument("package", nargs="?", help=_("update.package"), metavar="<name>")
    update_parser = subparsers.add_parser("update", help=_("update.help"), formatter_class=_help_formatter)
    update_parser.add_argument("package", nargs="?", help=_("update.package"), metavar="<name>")

    # stoke reload
    subparsers.add_parser("reload", help=_("reload.help"), formatter_class=_help_formatter)

    # stoke clean
    clean_parser = subparsers.add_parser("clean", help=_("clean.help"), formatter_class=_help_formatter)
    clean_parser.add_argument("--all", action="store_true", help=_("clean.all"))

    # stoke init [name] [standard]
    init_parser = subparsers.add_parser("init", help=_("init.help"), formatter_class=_help_formatter)
    init_parser.add_argument("name", nargs="?", help=_("init.name"))
    init_parser.add_argument("standard", nargs="?", help=_("init.standard"))
    init_parser.add_argument("-l", "--language", choices=["c", "cpp"], help="'c' or 'cpp' (default: cpp, or c when the standard is like c17)")
    init_parser.add_argument("--yes", action="store_true", help="Overwrite an existing CMakeLists.txt without prompting")

    init_parser.add_argument("--editor", choices=["vscode", "vim", "none"], help="Editor settings to create (default: none)")
    init_parser.add_argument("--packages", choices=["project", "global"], help=_("init.packages"))

    # stoke change [packages [project|global]]
    change_parser = subparsers.add_parser("change", help=_("change.help"), formatter_class=_help_formatter)
    change_parser.add_argument("key", nargs="?", choices=["packages"], help=_("change.key"))
    change_parser.add_argument("value", nargs="?", choices=["project", "global"], help=_("change.value"))

    # stoke watch
    watch_parser = subparsers.add_parser("watch", help=_("watch.help"), formatter_class=_help_formatter)
    watch_parser.add_argument("target", nargs="?", help=_("watch.target"))
    add_debug_release_profile_args(watch_parser, "watch")

    # stoke run
    run_parser = subparsers.add_parser("run", help=_("run.help"), formatter_class=_help_formatter)
    run_parser.add_argument("target", nargs="?", help=_("run.target"))
    add_debug_release_profile_args(run_parser, "run", include_verbose=False)

    # stoke test
    test_parser = subparsers.add_parser("test", help=_("test.help"), formatter_class=_help_formatter)
    test_parser.add_argument("target", nargs="?", help=_("test.target"))
    add_debug_release_profile_args(test_parser, "test")

    # stoke self-update [--check] [--yes]
    self_update_parser = subparsers.add_parser("self-update", help=_("self-update.help"), formatter_class=_help_formatter)
    self_update_parser.add_argument("--check", action="store_true", help=_("self-update.check"))
    self_update_parser.add_argument("--yes", action="store_true", help=_("self-update.yes"))

    # stoke cmake-deps <source> <out> -- hidden, called by .stoke/stoke.cmake during configure.
    deps_parser = subparsers.add_parser("cmake-deps")
    deps_parser.add_argument("source_dir")
    deps_parser.add_argument("output")
    subparsers._choices_actions = [a for a in subparsers._choices_actions if a.dest != "cmake-deps"]

    return parser

def main():
    parser = _build_parser()

    if sys.argv[1:2] == ["help"]:
        parser.parse_args(sys.argv[2:3] + ["--help"] if sys.argv[2:3] else ["--help"])
        return

    # stoke run [target] -- <program args>: '--' 뒤는 실행할 프로그램에 그대로 넘김
    argv = sys.argv[1:]
    program_args = []
    if argv[:1] == ["run"] and "--" in argv:
        split = argv.index("--")
        argv, program_args = argv[:split], argv[split + 1:]
    args = parser.parse_args(argv)
    args.program_args = program_args

    # CMake configure 중에 불리는 내부 명령: 업데이트 알림 없이 끝냄
    if args.command == "cmake-deps":
        try:
            sync(Path(args.source_dir), Path(args.output))
        except (RuntimeError, ValueError, OSError) as e:
            print(f"Error: {e}", file=sys.stderr)
            sys.exit(1)
        return

    try:
        _dispatch(args)
    except KeyboardInterrupt:
        print("\nAborted.", file=sys.stderr)
        sys.exit(130)

    from stoke.update_check import maybe_notify
    maybe_notify(args.command)

def _dispatch(args):
    if args.command == "build":
        cmd_build(args.target, force=args.force, profile=resolve_profile_from_args(args), verbose=args.verbose)
    elif args.command == "add":
        cmd_add(args.package, args.option, args.target)
    elif args.command == "remove":
        cmd_remove(args.package)
    elif args.command == "reload":
        cmd_reload()
    elif args.command == "clean":
        cmd_clean(delete_lock=args.all)
    elif args.command == "install":
        if args.list:
            cmd_list_language_versions(args.tool, base_url=args.base_url)
        else:
            cmd_install_language(args.tool, args.version, base_url=args.base_url)
    elif args.command == "uninstall":
        cmd_uninstall_language(args.tool, args.version)
    elif args.command == "init":
        if args.name or args.standard or args.language or args.yes or args.editor or args.packages:
            cmd_init_noninteractive(
                language=args.language,
                project_name=args.name,
                standard=args.standard,
                yes=args.yes,
                create_dir=args.name is not None,
                editor=args.editor or "none",
                packages=args.packages or "project",
            )
        else:
            cmd_init()
    elif args.command == "check":
        cmd_check(args.package)
    elif args.command == "update":
        cmd_update(args.package)
    elif args.command == "change":
        cmd_change(args.key, args.value)
    elif args.command == "watch":
        cmd_watch(args.target, profile=resolve_profile_from_args(args), verbose=args.verbose)
    elif args.command == "self-update":
        cmd_self_update(args.check, args.yes)
    elif args.command == "run":
        profile_name = resolve_profile_from_args(args)
        cmd_run(args.target, profile=profile_name, args=args.program_args)
    elif args.command == "test":
        cmd_test(args.target, profile=resolve_profile_from_args(args), verbose=args.verbose)
