"""Command line interface: configshadow [PATH]."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import List, Sequence

from . import __version__
from .report import format_github, format_json, format_text
from .tools import TOOL_ORDER, find_shadows


class _Parser(argparse.ArgumentParser):
    def error(self, message: str) -> None:  # type: ignore[override]
        self.print_usage(sys.stderr)
        self.exit(2, f"{self.prog}: error: {message}\n")


def build_parser() -> argparse.ArgumentParser:
    parser = _Parser(
        prog="configshadow",
        description="Find tool config files that another config file in the same folder silently shadows.",
    )
    parser.add_argument("path", nargs="?", default=".", help="folder with the config files (default: .)")
    parser.add_argument(
        "--format",
        choices=("text", "json", "github"),
        default="text",
        help="output format (default: text)",
    )
    parser.add_argument(
        "--ignore",
        action="append",
        default=[],
        metavar="TOOL",
        help=f"skip a tool; repeatable or comma-separated (choose from {', '.join(TOOL_ORDER)})",
    )
    parser.add_argument(
        "--fail-on",
        choices=("shadows", "none"),
        default="shadows",
        help="when to exit 1 (default: shadows)",
    )
    parser.add_argument("--version", action="version", version=f"configshadow {__version__}")
    return parser


def _split_values(values: Sequence[str]) -> List[str]:
    tools: List[str] = []
    for value in values:
        for part in value.split(","):
            part = part.strip().lower()
            if part:
                tools.append(part)
    return tools


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    root = Path(args.path).expanduser()
    if not root.is_dir():
        parser.error(f"{args.path} is not a directory")
    ignored = _split_values(args.ignore)
    unknown = sorted(set(ignored) - set(TOOL_ORDER))
    if unknown:
        parser.error(f"unknown tool: {', '.join(unknown)} (choose from {', '.join(TOOL_ORDER)})")
    root = root.resolve()
    findings = find_shadows(root, ignore=ignored)
    try:
        display = root.relative_to(Path.cwd().resolve()).as_posix() or "."
    except ValueError:
        display = root.as_posix()
    if args.format == "json":
        output = format_json(findings, display, ignored)
    elif args.format == "github":
        output = format_github(findings, display, ignored)
    else:
        output = format_text(findings, display, ignored)
    print(output)
    if args.fail_on == "none":
        return 0
    return 1 if findings else 0
