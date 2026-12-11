"""Layer contracts (import-linter) run inside pytest, so CI enforces them through the existing pytest job.

The contracts come from the real [tool.importlinter] table in pyproject.toml. The check runs the import-linter of the
project environment (dev group): a missing tool is a failure, never a skip.
Each negative test writes that same table into a temporary project, plants one bad import, and requires the named
real contract to be reported BROKEN.
"""

import json
import os
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
_PYPROJECT = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
REAL = _PYPROJECT["tool"]["importlinter"]
CONTRACTS = {c["name"]: c for c in REAL["contracts"]}
NAME_SHARED = next(n for n in CONTRACTS if n.startswith("shared imports"))
NAME_INFRA = next(n for n in CONTRACTS if n.startswith("infrastructure imports"))
NAME_DOMAIN = next(n for n in CONTRACTS if n.startswith("domain imports"))
NAME_BOT_INFRA = next(n for n in CONTRACTS if n.startswith("bot infrastructure imports"))
NAME_BOT_PRES = next(n for n in CONTRACTS if n.startswith("bot presentation imports"))
NAME_BOT_SHARED = next(n for n in CONTRACTS if n.startswith("bot shared imports"))
NAME_PAY_APP = next(n for n in CONTRACTS if n.startswith("payments application imports"))
NAME_PAY_INFRA = next(n for n in CONTRACTS if n.startswith("payments infrastructure imports"))
NAME_UB_DOMAIN = next(n for n in CONTRACTS if n.startswith("userbot domain imports"))
NAME_UB_INFRA = next(n for n in CONTRACTS if n.startswith("userbot infrastructure imports"))
NAME_UB_APP = next(n for n in CONTRACTS if n.startswith("userbot application imports"))
NAME_API_INFRA = next(n for n in CONTRACTS if n.startswith("api infrastructure imports"))
NAME_API_PRES = next(n for n in CONTRACTS if n.startswith("api presentation imports"))
NAME_API_OTHER_APP = next(n for n in CONTRACTS if n.startswith("api imports no other app"))


def _source_roots() -> str:
    mypy_path = _PYPROJECT["tool"]["mypy"]["mypy_path"]
    return os.pathsep.join(str((ROOT / p).resolve()) for p in mypy_path.split(","))


def _run(cwd: Path, pythonpath: str) -> subprocess.CompletedProcess[str]:
    # The import-linter command of this environment. If the package is missing, the import fails and the test fails.
    env = dict(os.environ, PYTHONPATH=pythonpath)
    return subprocess.run(
        [
            sys.executable,
            "-c",
            "from importlinter.cli import lint_imports_command as c; c()",
            "--no-cache",
        ],
        cwd=cwd,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=300,
    )


def test_repository_layer_contracts_hold():
    result = _run(ROOT, _source_roots())
    assert result.returncode == 0, result.stdout + result.stderr
    assert "0 broken" in result.stdout, result.stdout


def _toml_importlinter_table() -> str:
    """The real [tool.importlinter] table, serialized (JSON strings, arrays and booleans are valid TOML)."""
    lines = [
        "[tool.importlinter]",
        f"root_packages = {json.dumps(REAL['root_packages'])}",
        f"include_external_packages = {json.dumps(REAL['include_external_packages'])}",
    ]
    for contract in REAL["contracts"]:
        lines.append("")
        lines.append("[[tool.importlinter.contracts]]")
        for key, value in contract.items():
            lines.append(f"{key} = {json.dumps(value)}")
    return "\n".join(lines) + "\n"


def _project_modules() -> set[str]:
    names: set[str] = set(REAL["root_packages"])
    for contract in REAL["contracts"]:
        names.update(contract.get("source_modules", []))
        names.update(contract.get("forbidden_modules", []))
        # import-linter fails on an ignored import whose modules do not exist, so they must exist here too
        for ignored in contract.get("ignore_imports", []):
            names.update(part.strip() for part in ignored.split("->"))
    return {n for n in names if n.startswith("tulporgo")}


# (contract name from the real table, module that receives the bad import, the bad import line)
NEGATIVE_CASES = [
    (NAME_SHARED, "tulporgo_core/shared/bad.py", "from tulporgo_core.infrastructure import db\n"),
    (NAME_SHARED, "tulporgo_core/shared/bad.py", "import tulporgo_userbot\n"),
    (NAME_SHARED, "tulporgo_core/shared/bad.py", "import tulporgo_api\n"),
    (
        NAME_INFRA,
        "tulporgo_core/infrastructure/bad.py",
        "import tulporgo_api\n",
    ),
    (NAME_INFRA, "tulporgo_core/infrastructure/bad.py", "import tulporgo_bot\n"),
    (
        NAME_DOMAIN,
        "tulporgo_core/domain/bad.py",
        "from tulporgo_core.infrastructure import db\n",
    ),
    (NAME_BOT_INFRA, "tulporgo_bot/infrastructure/bad.py", "import tulporgo_bot.presentation\n"),
    (NAME_BOT_INFRA, "tulporgo_bot/infrastructure/bad.py", "import tulporgo_bot.main\n"),
    (NAME_BOT_PRES, "tulporgo_bot/presentation/bad.py", "import tulporgo_bot.main\n"),
    (NAME_BOT_SHARED, "tulporgo_bot/shared/bad.py", "import tulporgo_bot.infrastructure\n"),
    (
        NAME_PAY_APP,
        "tulporgo_payments/application/bad.py",
        "import tulporgo_payments.infrastructure\n",
    ),
    (
        NAME_PAY_APP,
        "tulporgo_payments/application/bad.py",
        "import tulporgo_payments.presentation\n",
    ),
    (
        NAME_PAY_INFRA,
        "tulporgo_payments/infrastructure/bad.py",
        "import tulporgo_payments.presentation\n",
    ),
    (NAME_UB_DOMAIN, "tulporgo_userbot/domain/bad.py", "import tulporgo_userbot.infrastructure\n"),
    (
        NAME_UB_INFRA,
        "tulporgo_userbot/infrastructure/bad.py",
        "import tulporgo_userbot.presentation\n",
    ),
    (
        NAME_UB_APP,
        "tulporgo_userbot/application/bad.py",
        "import tulporgo_userbot.infrastructure\n",
    ),
    (
        NAME_API_INFRA,
        "tulporgo_api/infrastructure/bad.py",
        "import tulporgo_api.presentation\n",
    ),
    (
        NAME_API_PRES,
        "tulporgo_api/presentation/bad.py",
        "import tulporgo_api.main\n",
    ),
    (
        NAME_API_OTHER_APP,
        "tulporgo_api/bad.py",
        "import tulporgo_bot\n",
    ),
]


def test_every_repository_contract_has_a_planted_violation():
    # a contract added to pyproject must get a planted-violation case here, or this fails
    assert {case[0] for case in NEGATIVE_CASES} == set(CONTRACTS)


@pytest.mark.parametrize(("contract", "module", "bad_import"), NEGATIVE_CASES)
def test_each_real_contract_breaks_on_a_bad_import(
    tmp_path: Path, contract: str, module: str, bad_import: str
):
    # the packages the real table names, empty, plus the planted bad import
    # an ignored import only counts when the import exists, so each named pair is written as a real import
    ignored_pairs = {}
    for entry in REAL["contracts"]:
        for pair in entry.get("ignore_imports", []):
            importer, imported = (part.strip() for part in pair.split("->"))
            ignored_pairs.setdefault(importer, []).append(imported)
    for dotted in _project_modules():
        parts = dotted.split(".")
        # every ancestor is a package too: import-linter does not see a module below a namespace folder
        for depth in range(1, len(parts) + 1):
            package = tmp_path.joinpath(*parts[:depth])
            package.mkdir(parents=True, exist_ok=True)
            body = (
                "".join(f"import {imported}\n" for imported in ignored_pairs.get(dotted, []))
                if depth == len(parts)
                else ""
            )
            (package / "__init__.py").write_text(body, encoding="utf-8")
    (tmp_path / module).write_text(bad_import, encoding="utf-8")
    (tmp_path / "pyproject.toml").write_text(_toml_importlinter_table(), encoding="utf-8")

    result = _run(tmp_path, str(tmp_path))
    assert result.returncode != 0, result.stdout + result.stderr
    broken = [line for line in result.stdout.splitlines() if "BROKEN" in line]
    assert any(contract in line for line in broken), result.stdout
