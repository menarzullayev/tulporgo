"""The operator command `python -m tulporgo_core.manage` stays available under its name (compose, deploy, restore).

Old images and scripts call this name; the implementation lives in tulporgo_core.infrastructure.manage.
"""

import os
import subprocess
import sys
from pathlib import Path

CORE_SRC = Path(__file__).resolve().parents[1]


def _manage(*args: str) -> subprocess.CompletedProcess[str]:
    env = dict(os.environ, PYTHONPATH=str(CORE_SRC))
    # fixed argv: this interpreter running the module under test, no untrusted input
    return subprocess.run(  # noqa: S603
        [sys.executable, "-m", "tulporgo_core.manage", *args],
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=120,
    )


def test_help_runs_under_the_operator_name():
    result = _manage("--help")
    assert result.returncode == 0, result.stderr
    assert "usage: tulporgo_core.manage" in result.stdout
    for command in ("migrate", "seed-places", "check"):
        assert command in result.stdout


def test_exit_code_of_a_failed_command_is_passed_through():
    result = _manage("no-such-command")
    assert result.returncode == 2, result.stderr
