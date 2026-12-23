"""Tests for config file precedence per tool."""

import tempfile
import unittest
from pathlib import Path

from util import find_shadows, labels, only, write


class PytestPrecedenceTests(unittest.TestCase):
    def test_all_pytest_files_one_wins(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "pytest.toml", "[pytest]\ntestpaths = ['tests']\n")
            write(root, ".pytest.toml", "")
            write(root, "pytest.ini", "")
            write(root, ".pytest.ini", "")
            write(root, "pyproject.toml", '[tool.pytest.ini_options]\ntestpaths = ["tests"]\n')
            write(root, "tox.ini", "[pytest]\naddopts = -q\n")
            write(root, "setup.cfg", "[tool:pytest]\naddopts = -q\n")
            finding = only(find_shadows(root), "pytest")
        self.assertEqual(finding.active.label, "pytest.toml ([pytest])")
        self.assertEqual(
            labels(finding),
            (
                ".pytest.toml ([pytest])",
                "pytest.ini ([pytest])",
                ".pytest.ini ([pytest])",
                "pyproject.toml ([tool.pytest.ini_options])",
                "tox.ini ([pytest])",
                "setup.cfg ([tool:pytest])",
            ),
        )

    def test_pytest_ini_shadows_pyproject_and_tox(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "pytest.ini", "[pytest]\naddopts = -q\n")
            write(root, "pyproject.toml", '[tool.pytest.ini_options]\ntestpaths = ["tests"]\n')
            write(root, "tox.ini", "[pytest]\naddopts = -x\n")
            finding = only(find_shadows(root), "pytest")
        self.assertEqual(finding.active.file, "pytest.ini")
        self.assertEqual(
            labels(finding),
            ("pyproject.toml ([tool.pytest.ini_options])", "tox.ini ([pytest])"),
        )

    def test_empty_pytest_toml_still_wins(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "pytest.toml", "")
            write(root, "pyproject.toml", '[tool.pytest.ini_options]\ntestpaths = ["tests"]\n')
            finding = only(find_shadows(root), "pytest")
        self.assertEqual(finding.active.label, "pytest.toml ([pytest])")
        self.assertEqual(labels(finding), ("pyproject.toml ([tool.pytest.ini_options])",))

    def test_native_tool_pytest_label(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "pytest.ini", "")
            write(root, "pyproject.toml", '[tool.pytest]\ntestpaths = ["tests"]\n')
            finding = only(find_shadows(root), "pytest")
        self.assertEqual(labels(finding), ("pyproject.toml ([tool.pytest])",))

    def test_pyproject_without_pytest_table_is_not_shadowed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "pytest.ini", "")
            write(root, "pyproject.toml", "[project]\nname = 'x'\n")
            self.assertEqual(find_shadows(root), [])
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "pyproject.toml", "[project]\nname = 'x'\n")
            self.assertEqual(find_shadows(root), [])

    def test_dot_pytest_ini_is_shadowed_by_pytest_ini(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "pytest.ini", "")
            write(root, ".pytest.ini", "")
            finding = only(find_shadows(root), "pytest")
        self.assertEqual(finding.active.file, "pytest.ini")
        self.assertEqual(labels(finding), (".pytest.ini ([pytest])",))


class MypyPrecedenceTests(unittest.TestCase):
    def test_mypy_order(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "mypy.ini", "[mypy]\nstrict = true\n")
            write(root, ".mypy.ini", "[mypy]\nstrict = true\n")
            write(root, "pyproject.toml", "[tool.mypy]\nstrict = true\n")
            write(root, "setup.cfg", "[mypy]\nstrict = true\n")
            finding = only(find_shadows(root), "mypy")
        self.assertEqual(finding.active.label, "mypy.ini")
        self.assertEqual(
            labels(finding),
            (".mypy.ini", "pyproject.toml ([tool.mypy])", "setup.cfg ([mypy])"),
        )

    def test_pyproject_shadows_setup_cfg(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "pyproject.toml", "[tool.mypy]\npython_version = '3.11'\n")
            write(root, "setup.cfg", "[mypy]\npython_version = 3.11\n")
            finding = only(find_shadows(root), "mypy")
        self.assertEqual(finding.active.label, "pyproject.toml ([tool.mypy])")
        self.assertEqual(labels(finding), ("setup.cfg ([mypy])",))

    def test_setup_cfg_per_module_section_counts(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "mypy.ini", "[mypy]\n")
            write(root, "setup.cfg", "[mypy-tests.*]\nignore_missing_imports = true\n")
            finding = only(find_shadows(root), "mypy")
        self.assertEqual(labels(finding), ("setup.cfg ([mypy])",))

    def test_unrelated_setup_cfg_section_does_not_count(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "mypy.ini", "[mypy]\n")
            write(root, "setup.cfg", "[flake8]\nmax-line-length = 100\n")
            self.assertEqual(find_shadows(root), [])


class RuffPrecedenceTests(unittest.TestCase):
    def test_ruff_order(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, ".ruff.toml", "line-length = 100\n")
            write(root, "ruff.toml", "line-length = 100\n")
            write(root, "pyproject.toml", "[tool.ruff]\nline-length = 100\n")
            finding = only(find_shadows(root), "ruff")
        self.assertEqual(finding.active.label, ".ruff.toml")
        self.assertEqual(labels(finding), ("ruff.toml", "pyproject.toml ([tool.ruff])"))

    def test_ruff_subtable_counts_and_setup_cfg_does_not(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "ruff.toml", "line-length = 100\n")
            write(root, "pyproject.toml", '[tool.ruff.lint]\nselect = ["E", "F"]\n')
            write(root, "setup.cfg", "[ruff]\nline-length = 100\n")
            finding = only(find_shadows(root), "ruff")
        self.assertEqual(finding.active.label, "ruff.toml")
        self.assertEqual(labels(finding), ("pyproject.toml ([tool.ruff])",))


class CoveragePrecedenceTests(unittest.TestCase):
    def test_coverage_order(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, ".coveragerc", "[run]\nbranch = true\n")
            write(root, ".coveragerc.toml", "[run]\nbranch = true\n")
            write(root, "setup.cfg", "[coverage:run]\nbranch = true\n")
            write(root, "tox.ini", "[coverage:report]\nshow_missing = true\n")
            write(root, "pyproject.toml", "[tool.coverage.run]\nbranch = true\n")
            finding = only(find_shadows(root), "coverage")
        self.assertEqual(finding.active.label, ".coveragerc")
        self.assertEqual(
            labels(finding),
            (
                ".coveragerc.toml",
                "setup.cfg ([coverage:*])",
                "tox.ini ([coverage:*])",
                "pyproject.toml ([tool.coverage])",
            ),
        )

    def test_coveragerc_toml_shadows_pyproject(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, ".coveragerc.toml", "[run]\nbranch = true\n")
            write(root, "pyproject.toml", "[tool.coverage.run]\nbranch = true\n")
            finding = only(find_shadows(root), "coverage")
        self.assertEqual(finding.active.label, ".coveragerc.toml")
        self.assertEqual(labels(finding), ("pyproject.toml ([tool.coverage])",))

    def test_setup_cfg_without_coverage_section_is_not_a_match(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, ".coveragerc", "[run]\nbranch = true\n")
            write(root, "setup.cfg", "[metadata]\nname = x\n")
            self.assertEqual(find_shadows(root), [])


class GeneralTests(unittest.TestCase):
    def test_no_configs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(find_shadows(Path(tmp)), [])

    def test_one_config_per_tool_is_clean(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "pyproject.toml", "[tool.pytest.ini_options]\n[tool.mypy]\n[tool.ruff]\n[tool.coverage.run]\n")
            self.assertEqual(find_shadows(root), [])

    def test_ignore_tools(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "pytest.ini", "")
            write(root, "pyproject.toml", "[tool.pytest.ini_options]\n[tool.ruff]\n")
            write(root, "ruff.toml", "")
            self.assertEqual([f.tool for f in find_shadows(root)], ["pytest", "ruff"])
            self.assertEqual([f.tool for f in find_shadows(root, ignore=["pytest"])], ["ruff"])
            self.assertEqual(find_shadows(root, ignore=["pytest", "ruff"]), [])

    def test_bad_pyproject_is_skipped(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "pytest.ini", "")
            write(root, "pyproject.toml", "[tool.pytest.ini_options\nbroken")
            self.assertEqual(find_shadows(root), [])

    def test_bom_ini_is_read(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "setup.cfg").write_bytes(b"\xef\xbb\xbf[coverage:run]\nbranch = true\n")
            (root / "pyproject.toml").write_text("[tool.coverage.run]\nbranch = true\n", encoding="utf-8")
            finding = only(find_shadows(root), "coverage")
        self.assertEqual(finding.active.file, "setup.cfg")
        self.assertEqual(labels(finding), ("pyproject.toml ([tool.coverage])",))

    def test_finding_dict(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "pytest.ini", "")
            write(root, "pyproject.toml", "[tool.pytest.ini_options]\n")
            data = find_shadows(root)[0].to_dict()
        self.assertEqual(
            data,
            {
                "tool": "pytest",
                "active": "pytest.ini",
                "active_section": "[pytest]",
                "shadowed": [{"file": "pyproject.toml", "section": "[tool.pytest.ini_options]"}],
            },
        )


if __name__ == "__main__":
    unittest.main()
