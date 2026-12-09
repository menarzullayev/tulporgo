"""Operator command names and the places data folder after the move to infrastructure.

The command names `python -m tulporgo_core.manage` and `python -m tulporgo_core.offsite` are used by deploy scripts and
backup tooling; the data folder stays at tulporgo_core/data and is found from the new module location.
"""

import os
import subprocess
import sys
from pathlib import Path

from tulporgo_core.infrastructure import places

CORE_SRC = Path(__file__).resolve().parents[1]
DATA_FILES = ("regions_districts.csv", "landmarks.csv", "aliases.csv", "corridors.csv")


def test_the_places_data_folder_is_found_and_holds_the_seed_files():
    assert places.DATA == CORE_SRC / "tulporgo_core" / "data"
    for name in DATA_FILES:
        assert (places.DATA / name).is_file(), name


def test_the_offsite_command_keeps_its_name():
    env = dict(os.environ, PYTHONPATH=str(CORE_SRC))
    result = subprocess.run(
        [sys.executable, "-m", "tulporgo_core.offsite", "--help"],
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=120,
    )
    assert result.returncode == 0, result.stderr
    assert "usage: tulporgo_core.offsite" in result.stdout
