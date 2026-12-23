# configshadow

Find the Python tool config file you think you are using, and the one that is
actually being read.

pytest, mypy, ruff and coverage each look for their configuration in several
files, and none of them merges two files: the first one found wins. So a
`pytest.ini` added months ago silently overrides the `[tool.pytest.ini_options]`
you keep editing in `pyproject.toml`. A `ruff.toml` left over from a migration
makes `[tool.ruff]` dead. `coverage` reads `.coveragerc` and never looks at
`setup.cfg`. The symptom is always the same: "my setting is ignored".

`configshadow` checks one folder for those files, compares them using each
tool's documented precedence, and names the winner and the files it hides.

## Install

No dependencies; Python 3.11 or newer.

```sh
pipx install git+https://github.com/llnzfr/configshadow
# or
pip install git+https://github.com/llnzfr/configshadow
```

Run it from a checkout without installing:

```sh
PYTHONPATH=src python -m configshadow path/to/project
```

## Quick start

```sh
cd your-project
configshadow
```

The example in [`example/`](example) produces:

```text
configshadow: 2 shadowed config files in example

pytest: pytest.ini ([pytest]) is read; these are never read:
  pyproject.toml ([tool.pytest.ini_options])
ruff: ruff.toml is read; these are never read:
  pyproject.toml ([tool.ruff])

2 tools with shadowed config files
```

It exits with code 1 when something is shadowed, so it works as a CI gate out
of the box. The fix is to keep one source per tool: move the settings into the
winning file and delete the dead ones, or delete the file that wins by mistake.

## What is checked

Only files in the folder you point it at (default `.`) are compared. The first
matching file in each list is the one the tool reads; every later match is
reported as shadowed.

### pytest

| Order | File | Counts when |
| --- | --- | --- |
| 1 | `pytest.toml` | the file exists, even when empty (`[pytest]` table) |
| 2 | `.pytest.toml` | the file exists, even when empty (`[pytest]` table) |
| 3 | `pytest.ini` | the file exists, even when empty (`[pytest]` section) |
| 4 | `.pytest.ini` | the file exists, even when empty (`[pytest]` section) |
| 5 | `pyproject.toml` | it has `[tool.pytest]` or `[tool.pytest.ini_options]` |
| 6 | `tox.ini` | it has a `[pytest]` section |
| 7 | `setup.cfg` | it has a `[tool:pytest]` section |

A `pyproject.toml` without a pytest table is pytest's fallback config file
when nothing else matches. It holds no pytest settings, so it is not reported
as shadowed. Sources: [pytest configuration docs](https://docs.pytest.org/en/stable/reference/customize.html).

### mypy

| Order | File | Counts when |
| --- | --- | --- |
| 1 | `mypy.ini` | the file exists |
| 2 | `.mypy.ini` | the file exists |
| 3 | `pyproject.toml` | it has a `[tool.mypy]` table |
| 4 | `setup.cfg` | it has a `[mypy]` or `[mypy-*]` section |

Sources: [mypy configuration file docs](https://mypy.readthedocs.io/en/stable/config_file.html).

### ruff

| Order | File | Counts when |
| --- | --- | --- |
| 1 | `.ruff.toml` | the file exists |
| 2 | `ruff.toml` | the file exists |
| 3 | `pyproject.toml` | it has `[tool.ruff]` or a subtable such as `[tool.ruff.lint]` |

Sources: [ruff configuration docs](https://docs.astral.sh/ruff/configuration/).

### coverage

| Order | File | Counts when |
| --- | --- | --- |
| 1 | `.coveragerc` | the file exists |
| 2 | `.coveragerc.toml` | the file exists (coverage 7.13+) |
| 3 | `setup.cfg` | it has a `[coverage:*]` section |
| 4 | `tox.ini` | it has a `[coverage:*]` section |
| 5 | `pyproject.toml` | it has a `[tool.coverage.*]` table |

Sources: [coverage.py configuration docs](https://coverage.readthedocs.io/en/latest/config.html).

## Commands

### `configshadow [PATH]`

`PATH` defaults to `.`.

| Option | Meaning |
| --- | --- |
| `--format text\|json\|github` | Output format. Default `text`. `github` prints workflow annotations and a summary line. |
| `--ignore TOOL` | Skip a tool; repeatable or comma-separated. Tools: `pytest`, `mypy`, `ruff`, `coverage`. |
| `--fail-on shadows\|none` | When to exit 1. Default `shadows`. |
| `--version` | Print the version and exit. |

Exit codes: `0` no shadowed configs or `--fail-on none`; `1` shadowed config
files found; `2` bad arguments (path is not a directory, unknown tool name).

## Use in CI and pre-commit

```yaml
- name: Check that no tool config is silently shadowed
  run: pipx run git+https://github.com/llnzfr/configshadow configshadow --format github
```

With [pre-commit](https://pre-commit.com):

```yaml
repos:
  - repo: https://github.com/llnzfr/configshadow
    rev: v0.1.0
    hooks:
      - id: configshadow
```

## Limits worth knowing

- **One folder per run.** Tools also walk parent directories for their config,
  and monorepos put different configs in subpackages, so run `configshadow`
  once per folder that has its own config (`configshadow packages/api`).
- **Files, not command-line flags or environment variables.** `mypy
  --config-file other.ini`, `pytest -c`, `COVERAGE_RCFILE` and `ruff
  --config` override discovery; configshadow does not see them.
- **Table or section presence, not content.** A `pyproject.toml` with an empty
  `[tool.ruff]` table counts as a ruff config, just as ruff treats it.
- A file with a broken TOML syntax in `pyproject.toml` is ignored for table
  detection (the tool itself would fail on it too).
- Only the four tools above are checked. There is no pyright, flake8 or isort
  support.

## License

MIT. See [LICENSE](LICENSE).
