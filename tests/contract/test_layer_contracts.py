"""Layer contracts (import-linter) run inside pytest, so CI enforces them without a caller change.

The repository's contracts are checked with the same command the CI step would use (`lint-imports --no-cache`),
with the source roots from `[tool.mypy] mypy_path` on PYTHONPATH (the packages are not installed).
Each contract also has a negative test: a temporary project with one bad import must make it BROKEN.
"""

import os
import shutil
import subprocess
import textwrap
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
LINTER = ["uv", "run", "--no-sync", "--with", "import-linter==2.17", "lint-imports", "--no-cache"]

needs_uv = pytest.mark.skipif(
    shutil.which("uv") is None, reason="uv is required to run import-linter"
)


def _source_roots() -> str:
    mypy_path = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["tool"][
        "mypy"
    ]["mypy_path"]
    return os.pathsep.join(str((ROOT / p).resolve()) for p in mypy_path.split(","))


def _lint(
    cwd: Path, pythonpath: str, config: str | None = None
) -> subprocess.CompletedProcess[str]:
    env = dict(os.environ, PYTHONPATH=pythonpath)
    args = LINTER + ([config] if config else [])
    # fixed argv built here, no untrusted input
    return subprocess.run(  # noqa: S603
        args, cwd=cwd, env=env, capture_output=True, text=True, encoding="utf-8", timeout=300
    )


@needs_uv
def test_repository_layer_contracts_hold():
    result = _lint(ROOT, _source_roots())
    assert result.returncode == 0, result.stdout + result.stderr
    assert "0 broken" in result.stdout


# Each negative case: (module that gets the bad import, the bad import line, contract name it must break).
NEGATIVE_CASES = [
    (
        "tulporgo_core/shared/bad.py",
        "from tulporgo_core.infrastructure import db\n",
        "shared imports no infrastructure, no services, no app or payments package",
    ),
    (
        "tulporgo_core/shared/bad.py",
        "from tulporgo_core.services import users\n",
        "shared imports no infrastructure, no services, no app or payments package",
    ),
    (
        "tulporgo_core/shared/bad.py",
        "import tulporgo_api\n",
        "shared imports no infrastructure, no services, no app or payments package",
    ),
    (
        "tulporgo_core/infrastructure/bad.py",
        "from tulporgo_core.services import users\n",
        "infrastructure imports no services and no app package",
    ),
    (
        "tulporgo_core/infrastructure/bad.py",
        "import tulporgo_bot\n",
        "infrastructure imports no services and no app package",
    ),
]


@needs_uv
@pytest.mark.parametrize(("module", "bad_import", "contract"), NEGATIVE_CASES)
def test_each_contract_breaks_on_a_bad_import(
    tmp_path: Path, module: str, bad_import: str, contract: str
):
    # A minimal project: real package names and the real contracts, plus one planted bad import.
    for pkg in (
        "tulporgo_core",
        "tulporgo_core/shared",
        "tulporgo_core/infrastructure",
        "tulporgo_core/services",
        "tulporgo_api",
        "tulporgo_bot",
        "tulporgo_payments",
        "tulporgo_userbot",
    ):
        (tmp_path / pkg).mkdir(parents=True)
        (tmp_path / pkg / "__init__.py").write_text("", encoding="utf-8")
    (tmp_path / module).write_text(bad_import, encoding="utf-8")
    config = tmp_path / ".importlinter"
    config.write_text(
        textwrap.dedent(
            """\
            [importlinter]
            root_packages =
                tulporgo_core
                tulporgo_payments
                tulporgo_api
                tulporgo_bot
                tulporgo_userbot

            [importlinter:contract:shared]
            name = shared imports no infrastructure, no services, no app or payments package
            type = forbidden
            source_modules = tulporgo_core.shared
            forbidden_modules =
                tulporgo_core.infrastructure
                tulporgo_core.services
                tulporgo_payments
                tulporgo_api
                tulporgo_bot
                tulporgo_userbot

            [importlinter:contract:infra]
            name = infrastructure imports no services and no app package
            type = forbidden
            source_modules = tulporgo_core.infrastructure
            forbidden_modules =
                tulporgo_core.services
                tulporgo_api
                tulporgo_bot
                tulporgo_userbot
            """
        ),
        encoding="utf-8",
    )
    result = _lint(tmp_path, str(tmp_path), config=str(config))
    assert result.returncode != 0, result.stdout
    broken = [line for line in result.stdout.splitlines() if "BROKEN" in line]
    assert any(contract in line for line in broken), result.stdout
