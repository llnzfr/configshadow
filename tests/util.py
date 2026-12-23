"""Shared helpers for the configshadow tests."""

from __future__ import annotations

from pathlib import Path
from typing import Iterable

from configshadow.tools import Finding, find_shadows


def write(root: Path, rel: str, text: str = "") -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def labels(finding: Finding) -> tuple[str, ...]:
    return tuple(item.label for item in finding.shadowed)


def only(findings: Iterable[Finding], tool: str) -> Finding:
    matches = [finding for finding in findings if finding.tool == tool]
    assert len(matches) == 1, findings
    return matches[0]


__all__ = ["find_shadows", "labels", "only", "write"]
