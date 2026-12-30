"""Shared test fixtures for englog."""

import tempfile
from pathlib import Path

import pytest

from tests.helpers import DAY


@pytest.fixture
def temp_englog_dir(monkeypatch):
    """Create a temporary englog directory for testing."""
    with tempfile.TemporaryDirectory() as tmpdir:
        monkeypatch.setenv("ENGLOG_DIR", tmpdir)
        yield Path(tmpdir)


@pytest.fixture
def day_file(temp_englog_dir):
    """Path of DAY's file, per the SPEC'd YYYY-MM-DD.txt convention.

    Tests that write malformed files and assert on raw content need the path
    without parsing, hence this fixture rather than load_day(DAY).path.
    """
    return temp_englog_dir / f"{DAY.isoformat()}.txt"


@pytest.fixture
def mock_editor(monkeypatch):
    """Mock the EDITOR environment variable."""
    monkeypatch.setenv("EDITOR", "cat")  # cat is a no-op for testing
    yield "cat"


@pytest.fixture
def no_editor(monkeypatch):
    """Remove EDITOR environment variable."""
    monkeypatch.delenv("EDITOR", raising=False)
    yield
