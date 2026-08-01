"""Shared pytest fixtures."""

from __future__ import annotations

from pathlib import Path

import pytest
from scripts.generate_fixtures import build_synthetic_roster, write_samples


@pytest.fixture
def synthetic_ros() -> bytes:
    return build_synthetic_roster(seed=14)


@pytest.fixture
def ros_pair(tmp_path: Path) -> tuple[Path, Path]:
    return write_samples(tmp_path)
