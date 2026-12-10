"""Every router and job that main.py loads by string must resolve to a real attribute.

main.start_optional_jobs and build_dispatcher treat ModuleNotFoundError as "not available yet" and only log
an info line, so a wrong path after a move would start the bot without that job or router. These tests
resolve each entry without any such fallback and fail on a wrong path.
"""

import importlib
import logging
from typing import Any

import pytest
from tulporgo_bot import main


def _unresolved(entries: list[tuple[str, str]]) -> list[str]:
    """Return the entries whose module does not import or whose attribute is missing (no fallback)."""
    missing = []
    for mod_name, attr in entries:
        try:
            module = importlib.import_module(mod_name)
        except ImportError:
            missing.append(f"{mod_name}:{attr}")
            continue
        if not hasattr(module, attr):
            missing.append(f"{mod_name}:{attr}")
    return missing


def _router_entries() -> list[tuple[str, str]]:
    pairs: list[tuple[str, str]] = []
    for entry in main.OPTIONAL_ROUTERS:
        mod, _, attr = entry.partition(":")
        pairs.append((mod, attr))
    return pairs


def test_every_optional_router_resolves():
    assert _unresolved(_router_entries()) == []


def test_every_optional_job_resolves():
    assert _unresolved(list(main.OPTIONAL_JOBS)) == []


@pytest.mark.parametrize(
    "entries",
    [
        [("tulporgo_bot.presentation.handlers", "routr")],  # misspelled attribute
        [("tulporgo_bot.presentation.handler", "router")],  # module path one level off
        [("tulporgo_payments.job", "setup_jobs")],  # module path from before a rename
    ],
)
def test_wrong_path_is_reported(entries):
    assert _unresolved(entries) == [f"{m}:{a}" for m, a in entries]


def test_wrong_path_in_real_jobs_list_would_be_silent(monkeypatch, caplog):
    """Shows the trap: with a wrong path, start_optional_jobs only logs an info line and starts nothing."""
    caplog.set_level(logging.INFO, logger="tulporgo_bot.main")
    monkeypatch.setattr(main, "OPTIONAL_JOBS", [("tulporgo_payments.job", "setup_jobs")])
    none: Any = None
    handles = main.start_optional_jobs(none, none, none, none)
    assert handles == []
    assert "not available" in caplog.text
