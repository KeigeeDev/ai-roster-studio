"""Signature scanner tests against synthetic fixtures."""

from __future__ import annotations

from app.models.patterns import BytePattern
from app.parser.signatures import SignatureScanner
from app.services.annotation_service import AnnotationService
from app.services.signature_service import SignatureService
from scripts.generate_fixtures import build_synthetic_roster


def test_scan_magic_on_synthetic() -> None:
    data = build_synthetic_roster(seed=14)
    scanner = SignatureScanner()
    patterns = [
        BytePattern(id="magic_ros", name="ROS Magic", hex="52 4F 53 00"),
        BytePattern(
            id="magic_ver",
            name="ROS+ver",
            hex="52 4F 53 00 ?? ?? ?? ??",
        ),
        BytePattern(id="marker_2k14", hex="32 4B 31 34", name="2K14"),
    ]
    matches = scanner.scan(data, patterns)
    assert any(m.pattern_id == "magic_ros" and m.offset == 0 for m in matches)
    assert any(m.pattern_id == "magic_ver" and m.offset == 0 for m in matches)
    assert any(m.pattern_id == "marker_2k14" for m in matches)


def test_signature_service_builtin_and_hints() -> None:
    data = build_synthetic_roster(seed=14)
    svc = SignatureService()
    matches = svc.scan(data)
    assert matches
    assert any(m.offset == 0 for m in matches)

    anns = AnnotationService()
    created = svc.apply_hints_as_guesses(anns)
    assert created > 0
    assert anns.all()
