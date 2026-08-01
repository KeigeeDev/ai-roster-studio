"""Parser / analyzer tests against synthetic fixtures."""

from __future__ import annotations

from pathlib import Path

import pytest
from app.models.roster_file import RosterFile
from app.parser.analyzer import RosterAnalyzer
from app.parser.strings import StringExtractor
from app.parser.structures import StructureDetector
from scripts.generate_fixtures import build_synthetic_roster, write_samples


@pytest.fixture(scope="module")
def fixtures_dir(tmp_path_factory: pytest.TempPathFactory) -> Path:
    d = tmp_path_factory.mktemp("ros_fixtures")
    write_samples(d)
    return d


@pytest.fixture
def sample_bytes() -> bytes:
    return build_synthetic_roster(seed=14)


def test_string_extractor_finds_names(sample_bytes: bytes) -> None:
    strings = StringExtractor().extract(sample_bytes)
    values = {s.value for s in strings}
    assert "LeBron James" in values
    assert "Stephen Curry" in values
    assert any(s.encoding.startswith("utf-16") and s.value == "Cyberface" for s in strings)


def test_structure_detector_finds_64byte_table(sample_bytes: bytes) -> None:
    structures = StructureDetector(min_confidence=0.3).detect(sample_bytes)
    assert structures
    assert any(s.record_size == 64 for s in structures)


def test_analyzer_report(sample_bytes: bytes) -> None:
    report = RosterAnalyzer().analyze(sample_bytes, path="sample.ros")
    assert report.file_info.size == len(sample_bytes)
    assert report.file_info.sha256
    assert report.statistics["string_count"] > 0
    assert report.structures
    assert report.null_regions


def test_roster_file_read_only(fixtures_dir: Path) -> None:
    path = fixtures_dir / "sample_a.ros"
    roster = RosterFile.from_path(path)
    assert roster.read_only
    assert roster.size > 0
    assert roster.u8(0) == ord("R")
    from app.models.edits import EditError, EditErrorCode

    with pytest.raises(EditError) as exc:
        roster.write_bytes(0, b"X")
    assert exc.value.code == EditErrorCode.READ_ONLY

    roster.enable_editing()
    previous = roster.write_bytes(0, b"TEST")
    assert previous == b"ROS\x00"
    assert roster.data[0:4] == b"TEST"
    assert roster.dirty


def test_analyze_service_attaches_report(fixtures_dir: Path) -> None:
    from app.services.analysis_service import AnalysisService

    roster = RosterFile.from_path(fixtures_dir / "sample_a.ros")
    report = AnalysisService().analyze(roster)
    assert roster.analysis is report
    assert report.file_info.path.endswith("sample_a.ros")
