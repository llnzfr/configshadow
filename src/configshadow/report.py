"""Render configshadow findings as text, JSON or GitHub Actions annotations."""

from __future__ import annotations

import json
from typing import Sequence

from .tools import TOOL_ORDER, Finding


def _plural(count: int, word: str) -> str:
    return f"{count} {word}" if count == 1 else f"{count} {word}s"


def format_json(findings: Sequence[Finding], root: str, ignored: Sequence[str]) -> str:
    data = {
        "root": root,
        "ignored_tools": list(ignored),
        "findings": [finding.to_dict() for finding in findings],
        "shadowed_files": sum(len(finding.shadowed) for finding in findings),
    }
    return json.dumps(data, indent=2, sort_keys=True)


def format_text(findings: Sequence[Finding], root: str, ignored: Sequence[str]) -> str:
    if not findings:
        checked = [tool for tool in TOOL_ORDER if tool not in ignored]
        return f"configshadow: no shadowed tool configs in {root} (checked: {', '.join(checked)})"
    total = sum(len(finding.shadowed) for finding in findings)
    lines = [f"configshadow: {_plural(total, 'shadowed config file')} in {root}", ""]
    for finding in findings:
        lines.append(f"{finding.tool}: {finding.active.label} is read; these are never read:")
        for item in finding.shadowed:
            lines.append(f"  {item.label}")
    lines.append("")
    lines.append(f"{_plural(len(findings), 'tool')} with shadowed config files")
    return "\n".join(lines)


def format_github(findings: Sequence[Finding], root: str, ignored: Sequence[str]) -> str:
    lines: list[str] = []
    for finding in findings:
        for item in finding.shadowed:
            lines.append(
                f"::warning file={item.file}::{finding.tool} config here is never read because "
                f"{finding.active.file} takes precedence (configshadow)"
            )
    total = sum(len(finding.shadowed) for finding in findings)
    checked = len([tool for tool in TOOL_ORDER if tool not in ignored])
    lines.append(f"configshadow: {_plural(total, 'shadowed config file')} of {checked} tools checked")
    return "\n".join(lines)
