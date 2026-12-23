"""Which config files each tool reads, in the order the tool reads them.

Only files in one directory are compared, because that is where a tool picks
its first match: none of these tools merge settings from a second file.
"""

from __future__ import annotations

import re
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Sequence

TOOL_ORDER = ("pytest", "mypy", "ruff", "coverage")

_SECTION = re.compile(r"^\s*\[([^\[\]]+)\]\s*(?:[#;].*)?$")


@dataclass(frozen=True)
class Match:
    """A file that configures a tool, and where in it the settings live."""

    file: str
    section: str = ""

    @property
    def label(self) -> str:
        return f"{self.file} ({self.section})" if self.section else self.file


@dataclass(frozen=True)
class Finding:
    """The winning config file for a tool, and the matching files it hides."""

    tool: str
    active: Match
    shadowed: tuple[Match, ...]

    def to_dict(self) -> dict:
        return {
            "tool": self.tool,
            "active": self.active.file,
            "active_section": self.active.section,
            "shadowed": [{"file": item.file, "section": item.section} for item in self.shadowed],
        }


def _read_toml(path: Path) -> dict:
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def _read_sections(path: Path) -> set[str]:
    try:
        text = path.read_text(encoding="utf-8-sig", errors="replace")
    except OSError:
        return set()
    sections: set[str] = set()
    for line in text.splitlines():
        match = _SECTION.match(line)
        if match:
            sections.add(match.group(1).strip())
    return sections


def _exists(name: str, section: str = "") -> Callable[[Path], Match | None]:
    def check(root: Path) -> Match | None:
        return Match(name, section) if (root / name).is_file() else None

    return check


def _ini_when(
    name: str, wanted: Callable[[str], bool], shown: str
) -> Callable[[Path], Match | None]:
    def check(root: Path) -> Match | None:
        path = root / name
        if not path.is_file():
            return None
        if any(wanted(section) for section in _read_sections(path)):
            return Match(name, shown)
        return None

    return check


def _pyproject_table(*keys: str) -> Callable[[Path], Match | None]:
    def check(root: Path) -> Match | None:
        path = root / "pyproject.toml"
        if not path.is_file():
            return None
        table: object = _read_toml(path)
        for key in ("tool", *keys):
            if not isinstance(table, dict) or key not in table:
                return None
            table = table[key]
        if not isinstance(table, dict):
            return None
        return Match("pyproject.toml", "[" + ".".join(("tool", *keys)) + "]")

    return check


def _pytest_pyproject(root: Path) -> Match | None:
    path = root / "pyproject.toml"
    if not path.is_file():
        return None
    tool = _read_toml(path).get("tool")
    table = tool.get("pytest") if isinstance(tool, dict) else None
    if not isinstance(table, dict):
        return None
    section = "[tool.pytest.ini_options]" if isinstance(table.get("ini_options"), dict) else "[tool.pytest]"
    return Match("pyproject.toml", section)


def _coverage_section(section: str) -> bool:
    return section.lower().startswith("coverage:")


def _mypy_section(section: str) -> bool:
    return section == "mypy" or section.startswith("mypy-")


SOURCES: dict[str, list[Callable[[Path], Match | None]]] = {
    "pytest": [
        _exists("pytest.toml", "[pytest]"),
        _exists(".pytest.toml", "[pytest]"),
        _exists("pytest.ini", "[pytest]"),
        _exists(".pytest.ini", "[pytest]"),
        _pytest_pyproject,
        _ini_when("tox.ini", lambda section: section == "pytest", "[pytest]"),
        _ini_when("setup.cfg", lambda section: section == "tool:pytest", "[tool:pytest]"),
    ],
    "mypy": [
        _exists("mypy.ini"),
        _exists(".mypy.ini"),
        _pyproject_table("mypy"),
        _ini_when("setup.cfg", _mypy_section, "[mypy]"),
    ],
    "ruff": [
        _exists(".ruff.toml"),
        _exists("ruff.toml"),
        _pyproject_table("ruff"),
    ],
    "coverage": [
        _exists(".coveragerc"),
        _exists(".coveragerc.toml"),
        _ini_when("setup.cfg", _coverage_section, "[coverage:*]"),
        _ini_when("tox.ini", _coverage_section, "[coverage:*]"),
        _pyproject_table("coverage"),
    ],
}


def find_shadows(root: Path, ignore: Sequence[str] = ()) -> list[Finding]:
    """Every tool that has more than one matching config file in root."""
    ignored = set(ignore)
    findings: list[Finding] = []
    for tool in TOOL_ORDER:
        if tool in ignored:
            continue
        matches: list[Match] = []
        for source in SOURCES[tool]:
            match = source(root)
            if match is not None:
                matches.append(match)
        if len(matches) > 1:
            findings.append(Finding(tool=tool, active=matches[0], shadowed=tuple(matches[1:])))
    return findings
