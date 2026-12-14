"""stoke CLI 진입점."""
import argparse
import re
import shutil
import sys

from stoke import __version__
from stoke.cli.packages import cmd_add, cmd_remove
from stoke.cli.messages import get_message as _

from stoke.cli.utils import resolve_profile_from_args, add_debug_release_profile_args, load_config_or_exit
from stoke.cli.build import cmd_build, cmd_run, cmd_watch, cmd_hot_reload, cmd_test
from stoke.cli.clean import cmd_clean
from stoke.cli.tools import cmd_c_list, cmd_cpp_list
from stoke.cli.install_lang import (
    cmd_install_language,
    cmd_list_language_versions,
    cmd_uninstall_language,
    SUPPORTED_LANGUAGES,
)
from stoke.cli.ide import cmd_ide_sync
from stoke.cli.exec_cmd import cmd_exec
from stoke.cli.doctor import cmd_doctor
from stoke.cli.self_update import cmd_self_update
from stoke.cli.completions import cmd_completions, cmd_complete_targets
from stoke.cli.git_cmd import cmd_git
from stoke.cli.cache_server import cmd_cache_server
from stoke.cli.new_cmd import cmd_new
from stoke.cli.workspace import run_across_workspace
from stoke.init import cmd_init, cmd_init_noninteractive, cmd_init_workspace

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
    build_parser.add_argument("--all", action="store_true", help=_("build.all"))
    add_debug_release_profile_args(build_parser, "build")

    # stoke c list
    c_parser = subparsers.add_parser("c", help=_("c.help"), formatter_class=_help_formatter)
    c_sub = c_parser.add_subparsers(dest="c_command", required=True)
    c_sub.add_parser("list", help=_("c.list.help"), formatter_class=_help_formatter)

    # stoke cpp list
    cpp_parser = subparsers.add_parser("cpp", help=_("cpp.help"), formatter_class=_help_formatter)
    cpp_sub = cpp_parser.add_subparsers(dest="cpp_command", required=True)
    cpp_sub.add_parser("list", help=_("cpp.list.help"), formatter_class=_help_formatter)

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

    # stoke add <name>[@version] / remove <name>
    add_parser = subparsers.add_parser("add", help=_("add.help"), formatter_class=_help_formatter)
    add_parser.add_argument("package", help=_("add.package"), metavar="<name>[@version]")
    remove_parser = subparsers.add_parser("remove", help=_("remove.help"), formatter_class=_help_formatter)
    remove_parser.add_argument("package", help=_("remove.package"), metavar="<name>")

    # stoke clean
    clean_parser = subparsers.add_parser("clean", help=_("clean.help"), formatter_class=_help_formatter)
    clean_parser.add_argument("--all", action="store_true", help=_("clean.all"))
    clean_parser.add_argument("target", nargs="?", help=_("clean.target"))

    # stoke init [name] [standard]
    init_parser = subparsers.add_parser("init", help=_("init.help"), formatter_class=_help_formatter)
    init_parser.add_argument("name", nargs="?", help=_("init.name"))
    init_parser.add_argument("standard", nargs="?", help=_("init.standard"))
    init_parser.add_argument("-l", "--language", choices=["c", "cpp"], help="'c' or 'cpp' (default: cpp, or c when the standard is like c17)")
    init_parser.add_argument("--lock-mode", choices=["commit", "local"], default="commit", help="Lock file mode (default commit)")
    init_parser.add_argument("--yes", action="store_true", help="Overwrite an existing stoke.toml without prompting")
    init_parser.add_argument("-w", "--workspace", action="store_true", help="Create a workspace root instead of a single project -- no language/target, just a members list for 'stoke new' to add projects to")

    # stoke new <name> [-l c|cpp] [-V <standard>]  (monorepo: add a project as its own subdirectory)
    new_parser = subparsers.add_parser("new", help=_("new.help"), formatter_class=_help_formatter)
    new_parser.add_argument("name", help=_("new.name"))
    new_parser.add_argument("-l", "--language", choices=["c", "cpp"], help=_("new.language"))
    new_parser.add_argument("-V", "--version", help=_("new.version"))
    new_parser.add_argument("--lock-mode", choices=["commit", "local"], default="commit", help=_("new.lock_mode"))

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
    test_parser.add_argument("--all", action="store_true", help=_("test.all"))
    add_debug_release_profile_args(test_parser, "test")

    # stoke exec [--target=X] -- <command...>
    exec_parser = subparsers.add_parser("exec", help=_("exec.help"), formatter_class=_help_formatter)
    exec_parser.add_argument("--target", help=_("exec.target"))
    exec_parser.add_argument("command_args", nargs=argparse.REMAINDER, help=_("exec.command"), metavar="command")

    # stoke env [--shell=X] [--off]
    env_parser = subparsers.add_parser("env", help=_("env.help"), formatter_class=_help_formatter)
    env_parser.add_argument("--shell", choices=["bash", "zsh", "sh", "powershell", "pwsh"], help=_("env.shell"))
    env_parser.add_argument("--off", action="store_true", help=_("env.off"))

    # stoke doctor [--target=X]
    doctor_parser = subparsers.add_parser("doctor", help=_("doctor.help"), formatter_class=_help_formatter)
    doctor_parser.add_argument("--target", help=_("doctor.target"))
    doctor_parser.add_argument("--json", action="store_true", help=_("doctor.json"))

    # stoke self-update [--check] [--yes]
    self_update_parser = subparsers.add_parser("self-update", help=_("self-update.help"), formatter_class=_help_formatter)
    self_update_parser.add_argument("--check", action="store_true", help=_("self-update.check"))
    self_update_parser.add_argument("--yes", action="store_true", help=_("self-update.yes"))

    # stoke completions <bash|zsh|fish>
    completions_parser = subparsers.add_parser("completions", help=_("completions.help"), formatter_class=_help_formatter)
    completions_parser.add_argument("shell", choices=["bash", "zsh", "fish"], help=_("completions.shell"))

    # stoke complete-targets -- hidden, used by the generated shell completion scripts.
    # help=SUPPRESS doesn't actually drop the row from the subcommand listing, so remove
    # its pseudo-action from the listing directly (it stays reachable via .choices for parsing).
    subparsers.add_parser("complete-targets")
    subparsers._choices_actions = [a for a in subparsers._choices_actions if a.dest != "complete-targets"]

    # stoke git -- interactive add/commit/push menu
    subparsers.add_parser("git", help=_("git.help"), formatter_class=_help_formatter)

    # stoke cache-server [--port] [--dir] [--user] [--password]
    cache_server_parser = subparsers.add_parser("cache-server", help=_("cache-server.help"), formatter_class=_help_formatter)
    cache_server_parser.add_argument("--port", type=int, default=8080, help=_("cache-server.port"))
    cache_server_parser.add_argument("--dir", default="./stoke-cache", help=_("cache-server.dir"))
    cache_server_parser.add_argument("--user", help=_("cache-server.user"))
    cache_server_parser.add_argument("--password", help=_("cache-server.password"))
    cache_server_parser.add_argument("--host", default="127.0.0.1", help=_("cache-server.host"))
    cache_server_parser.add_argument("--cert", help=_("cache-server.cert"))
    cache_server_parser.add_argument("--key", help=_("cache-server.key"))
    cache_server_parser.add_argument("--max-upload-mb", type=int, default=200, help=_("cache-server.max_upload_mb"))

    # stoke ide-sync
    subparsers.add_parser("ide-sync", help=_("ide-sync.help"), formatter_class=_help_formatter)

    # stoke hot-reload
    hotreload_parser = subparsers.add_parser("hot-reload", help=_("hot-reload.help"), formatter_class=_help_formatter)
    hotreload_parser.add_argument("target", nargs="?", help=_("hot-reload.target"))
    add_debug_release_profile_args(hotreload_parser, "hot-reload")

    return parser

def main():
    parser = _build_parser()

    if sys.argv[1:2] == ["help"]:
        parser.parse_args(sys.argv[2:3] + ["--help"] if sys.argv[2:3] else ["--help"])
        return

    args = parser.parse_args()

    try:
        _dispatch(args)
    except KeyboardInterrupt:
        print("\nAborted.", file=sys.stderr)
        sys.exit(130)

    from stoke.update_check import maybe_notify
    maybe_notify(args.command)

def _dispatch(args):
    if args.command == "build":
        profile_name = resolve_profile_from_args(args)
        if args.all and args.target:
            print("Error: cannot use --all together with a target name", file=sys.stderr)
            sys.exit(1)
        if args.all:
            config = load_config_or_exit()
            run_across_workspace(config, lambda: cmd_build(None, force=args.force, profile=profile_name, verbose=args.verbose))
        else:
            cmd_build(args.target, force=args.force, profile=profile_name, verbose=args.verbose)
    elif args.command == "add":
        cmd_add(args.package)
    elif args.command == "remove":
        cmd_remove(args.package)
    elif args.command == "clean":
        cmd_clean(target_name=args.target, delete_lock=args.all)
    elif args.command == "c":
        if args.c_command == "list":
            cmd_c_list()
    elif args.command == "cpp":
        if args.cpp_command == "list":
            cmd_cpp_list()
    elif args.command == "install":
        if args.list:
            cmd_list_language_versions(args.tool, base_url=args.base_url)
        else:
            cmd_install_language(args.tool, args.version, base_url=args.base_url)
    elif args.command == "uninstall":
        cmd_uninstall_language(args.tool, args.version)
    elif args.command == "init":
        if args.workspace:
            cmd_init_workspace(project_name=args.name, yes=args.yes)
        elif args.name or args.standard or args.language or args.yes:
            cmd_init_noninteractive(
                language=args.language,
                project_name=args.name,
                standard=args.standard,
                lock_mode=args.lock_mode,
                yes=args.yes,
                create_dir=args.name is not None,
            )
        else:
            cmd_init()
    elif args.command == "new":
        cmd_new(
            name=args.name,
            language=args.language,
            version=args.version,
            lock_mode=args.lock_mode,
        )
    elif args.command == "watch":
        profile_name = resolve_profile_from_args(args)
        cmd_watch(args.target, profile=profile_name, verbose=args.verbose)
    elif args.command == "hot-reload":
        profile_name = resolve_profile_from_args(args)
        cmd_hot_reload(args.target, profile=profile_name, verbose=args.verbose)
    elif args.command == "exec":
        cmd_exec(args.command_args, args.target)
    elif args.command == "env":
        from stoke.cli.env import cmd_env
        cmd_env(args.shell, args.off)
    elif args.command == "doctor":
        cmd_doctor(args.target, args.json)
    elif args.command == "self-update":
        cmd_self_update(args.check, args.yes)
    elif args.command == "completions":
        cmd_completions(args.shell)
    elif args.command == "complete-targets":
        cmd_complete_targets()
    elif args.command == "git":
        cmd_git()
    elif args.command == "cache-server":
        cmd_cache_server(args.port, args.dir, args.user, args.password, args.host, args.cert, args.key, args.max_upload_mb)
    elif args.command == "run":
        profile_name = resolve_profile_from_args(args)
        cmd_run(args.target, profile=profile_name)
    elif args.command == "test":
        profile_name = resolve_profile_from_args(args)
        if args.all and args.target:
            print("Error: cannot use --all together with a target name", file=sys.stderr)
            sys.exit(1)
        if args.all:
            config = load_config_or_exit()
            run_across_workspace(config, lambda: cmd_test(None, profile=profile_name, verbose=args.verbose))
        else:
            cmd_test(args.target, profile=profile_name, verbose=args.verbose)
    elif args.command == "ide-sync":
        cmd_ide_sync()
