# Changelog

## 0.1.0 - 2026-12-23

First release.

- `configshadow [PATH]` checks one folder for tool config files that another
  config file in the same folder silently shadows, and reports the active file
  and the files that are never read.
- Tools and precedence: pytest (`pytest.toml`, `.pytest.toml`, `pytest.ini`,
  `.pytest.ini`, `pyproject.toml` `[tool.pytest]` /
  `[tool.pytest.ini_options]`, `tox.ini` `[pytest]`, `setup.cfg`
  `[tool:pytest]`), mypy (`mypy.ini`, `.mypy.ini`, `pyproject.toml`
  `[tool.mypy]`, `setup.cfg` `[mypy]`), ruff (`.ruff.toml`, `ruff.toml`,
  `pyproject.toml` `[tool.ruff]`), coverage (`.coveragerc`,
  `.coveragerc.toml`, `setup.cfg` `[coverage:*]`, `tox.ini` `[coverage:*]`,
  `pyproject.toml` `[tool.coverage.*]`).
- `--ignore TOOL` (repeatable or comma-separated) to skip a tool.
- Output formats: `text`, `json` and `github` (workflow annotations).
- `--fail-on shadows|none`; exit codes 0 clean, 1 shadowed files, 2 bad
  arguments or unknown tool.
- Zero dependencies, Python 3.11+; 32 tests on Python 3.11 to 3.14.
