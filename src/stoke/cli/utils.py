"""CLI 헬퍼 유틸리티."""
import sys
from pathlib import Path

from stoke import project
from stoke.cli.messages import get_message as _


def fail(message) -> None:
    print(f"Error: {message}", file=sys.stderr)
    sys.exit(1)


def find_root_or_exit() -> Path:
    try:
        return project.find_root()
    except FileNotFoundError as e:
        fail(e)


def resolve_profile_from_args(args) -> str:
    """--debug/--release/--profile 옵션에서 프로파일 이름 결정 (충돌 시 SystemExit)."""
    if args.debug and args.release:
        fail("cannot use both --debug and --release")
    if (args.debug or args.release) and args.profile:
        flag_name = "--debug" if args.debug else "--release"
        fail(f"cannot use {flag_name} with --profile")

    if args.release:
        return "release"
    if args.profile:
        if not args.profile.isalnum():
            fail(f"invalid profile name '{args.profile}'")
        return args.profile
    return "debug"


def add_debug_release_profile_args(subparser, command_name: str, include_verbose: bool = True) -> None:
    """build/watch/run/hot-reload가 공통으로 쓰는 --debug/--release/--profile[/-v] 인자 추가"""
    subparser.add_argument("--debug", action="store_true", help=_(f"{command_name}.debug"))
    subparser.add_argument("--release", action="store_true", help=_(f"{command_name}.release"))
    subparser.add_argument("--profile", default=None, help=_(f"{command_name}.profile"))
    if include_verbose:
        subparser.add_argument("-v", "--verbose", action="store_true", help=_(f"{command_name}.verbose"))
