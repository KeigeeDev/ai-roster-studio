"""Diff / report / annotation service tests."""

from __future__ import annotations

from pathlib import Path

import pytest
from app.models.roster_file import RosterFile
from app.parser.analyzer import RosterAnalyzer
from app.services.annotation_service import AnnotationService
from app.services.diff_service import DiffService
from app.services.report_service import ReportService
from scripts.generate_fixtures import write_samples


@pytest.fixture
def pair(tmp_path: Path) -> tuple[RosterFile, RosterFile]:
    a_path, b_path = write_samples(tmp_path)
    return RosterFile.from_path(a_path), RosterFile.from_path(b_path)


def test_diff_detects_changes(pair: tuple[RosterFile, RosterFile]) -> None:
    a, b = pair
    report = DiffService().compare(a, b)
    assert not report.identical
    assert report.changed_bytes >= 2
    assert report.added_bytes == 2
    assert report.hunks
    assert 0.0 <= report.similarity < 1.0


def test_diff_identical() -> None:
    data = b"ROS" + b"\x00" * 100
    a = RosterFile(path="a.ros", data=data)
    b = RosterFile(path="b.ros", data=data)
    report = DiffService().compare(a, b)
    assert report.identical
    assert report.similarity == 1.0


def test_annotations_roundtrip(tmp_path: Path) -> None:
    svc = AnnotationService()
    svc.add_bookmark(0x100, "header")
    svc.add_note(0x200, "maybe player count")
    svc.add_field_guess(0x204, "u32", confidence=0.8)
    out = tmp_path / "ann.json"
    svc.export_json(out)
    svc2 = AnnotationService()
    count = svc2.import_json(out)
    assert count == 3
    assert len(svc2.bookmarks()) == 1


def test_report_exports(pair: tuple[RosterFile, RosterFile], tmp_path: Path) -> None:
    a, _ = pair
    analysis = RosterAnalyzer().analyze(a.data, path=a.path)
    svc = ReportService()
    md = tmp_path / "r.md"
    js = tmp_path / "r.json"
    csv = tmp_path / "r.csv"
    html = tmp_path / "r.html"
    svc.export(analysis, md, fmt="md")
    svc.export(analysis, js, fmt="json")
    svc.export(analysis, csv, fmt="csv")
    svc.export(analysis, html, fmt="html")
    assert "Roster Analysis Report" in md.read_text(encoding="utf-8")
    assert "file_info" in js.read_text(encoding="utf-8")
    assert "name" in csv.read_text(encoding="utf-8")
    assert "<html>" in html.read_text(encoding="utf-8").lower()
