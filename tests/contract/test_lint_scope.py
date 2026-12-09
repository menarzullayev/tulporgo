"""Every .py file under apps/, packages/ and src/ (except the mini app) must be seen by ruff.

A bare exclude name such as "bot" matches apps/bot at any depth and silently drops 46 files from lint, format
and deptry (found 2026-12-10). This test fails on any such exclude.
"""

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _ruff_files() -> set[str]:
    out = subprocess.run(
        [sys.executable, "-m", "ruff", "check", "--show-files", "."],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    files = set()
    for line in out.splitlines():
        rel = Path(line.strip()).resolve().relative_to(ROOT).as_posix()
        if rel.startswith(("apps/", "packages/", "src/")) and not rel.startswith("apps/miniapp/"):
            files.add(rel)
    return files


def _disk_files() -> set[str]:
    files = set()
    for base in ("apps", "packages", "src"):
        for dirpath, dirnames, filenames in os.walk(ROOT / base):
            rel_dir = Path(dirpath).resolve().relative_to(ROOT).as_posix()
            if rel_dir.startswith("apps/miniapp") or ".venv" in rel_dir:
                dirnames[:] = []
                continue
            files.update(f"{rel_dir}/{f}" for f in filenames if f.endswith(".py"))
    return files


def test_ruff_checks_every_python_file_under_apps_packages_and_src():
    disk, ruff = _disk_files(), _ruff_files()
    assert disk, "no python files found: the walk is wrong"
    assert disk - ruff == set(), "ruff excludes these files (check [tool.ruff] extend-exclude)"
