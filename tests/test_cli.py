"""Tests for the configshadow command line interface and output formats."""

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from configshadow.cli import main
from util import write


def run_cli(*args: str) -> tuple[int, str]:
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = main(list(args))
    return code, out.getvalue()


class CliTests(unittest.TestCase):
    def test_clean_directory(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            code, output = run_cli(tmp)
        self.assertEqual(code, 0)
        self.assertIn("configshadow: no shadowed tool configs", output)
        self.assertIn("checked: pytest, mypy, ruff, coverage", output)

    def test_text_output_and_exit_1(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "pytest.ini", "[pytest]\naddopts = -q\n")
            write(root, "pyproject.toml", '[tool.pytest.ini_options]\ntestpaths = ["tests"]\n')
            code, output = run_cli(str(root))
        self.assertEqual(code, 1)
        self.assertIn("configshadow: 1 shadowed config file in", output)
        self.assertIn("pytest: pytest.ini ([pytest]) is read; these are never read:", output)
        self.assertIn("  pyproject.toml ([tool.pytest.ini_options])", output)
        self.assertTrue(output.rstrip().endswith("1 tool with shadowed config files"))

    def test_multiple_tools(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "pytest.ini", "")
            write(root, "ruff.toml", "line-length = 100\n")
            write(root, "setup.cfg", "[tool:pytest]\n[coverage:run]\nbranch = true\n")
            write(root, "pyproject.toml", "[tool.pytest.ini_options]\n[tool.ruff]\n[tool.coverage.run]\n")
            code, output = run_cli(str(root))
        self.assertEqual(code, 1)
        self.assertIn("configshadow: 4 shadowed config files in", output)
        self.assertIn("pytest: pytest.ini ([pytest]) is read", output)
        self.assertIn("coverage: setup.cfg ([coverage:*]) is read", output)
        self.assertTrue(output.rstrip().endswith("3 tools with shadowed config files"))

    def test_json_output(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "ruff.toml", "")
            write(root, "pyproject.toml", "[tool.ruff]\n")
            code, output = run_cli(str(root), "--format", "json")
        self.assertEqual(code, 1)
        data = json.loads(output)
        self.assertEqual(data["shadowed_files"], 1)
        self.assertEqual(data["ignored_tools"], [])
        self.assertEqual(
            data["findings"][0]["shadowed"],
            [{"file": "pyproject.toml", "section": "[tool.ruff]"}],
        )

    def test_json_clean(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            code, output = run_cli(tmp, "--format", "json")
        self.assertEqual(code, 0)
        data = json.loads(output)
        self.assertEqual(data["findings"], [])
        self.assertEqual(data["shadowed_files"], 0)

    def test_github_output(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "mypy.ini", "")
            write(root, "setup.cfg", "[mypy]\n")
            code, output = run_cli(str(root), "--format", "github")
        self.assertEqual(code, 1)
        self.assertIn(
            "::warning file=setup.cfg::mypy config here is never read because mypy.ini takes precedence (configshadow)",
            output,
        )
        self.assertIn("configshadow: 1 shadowed config file of 4 tools checked", output)

    def test_fail_on_none(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "pytest.ini", "")
            write(root, "pyproject.toml", "[tool.pytest.ini_options]\n")
            code, _ = run_cli(str(root), "--fail-on", "none")
        self.assertEqual(code, 0)

    def test_ignore_tools(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "pytest.ini", "")
            write(root, "pyproject.toml", "[tool.pytest.ini_options]\n[tool.ruff]\n")
            write(root, "ruff.toml", "")
            code, output = run_cli(str(root), "--ignore", "pytest,ruff")
            self.assertEqual(code, 0)
            self.assertIn("checked: mypy, coverage", output)
            code, output = run_cli(str(root), "--ignore", "pytest")
            self.assertEqual(code, 1)
            self.assertNotIn("pytest:", output)
            self.assertIn("ruff: ruff.toml is read", output)

    def test_unknown_ignore_tool_exits_2(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                with self.assertRaises(SystemExit) as ctx:
                    main([tmp, "--ignore", "flake8"])
        self.assertEqual(ctx.exception.code, 2)
        self.assertIn("unknown tool: flake8", err.getvalue())

    def test_bad_path_exits_2(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            missing = str(Path(tmp) / "nope")
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                with self.assertRaises(SystemExit) as ctx:
                    main([missing])
        self.assertEqual(ctx.exception.code, 2)
        self.assertIn("is not a directory", err.getvalue())

    def test_version(self) -> None:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            with self.assertRaises(SystemExit) as ctx:
                main(["--version"])
        self.assertEqual(ctx.exception.code, 0)
        self.assertIn("configshadow 0.1.0", out.getvalue())


if __name__ == "__main__":
    unittest.main()
