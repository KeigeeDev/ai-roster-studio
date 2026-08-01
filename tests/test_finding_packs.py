"""Finding pack export/import tests."""

from __future__ import annotations

from pathlib import Path

from app.models.annotations import RelationKind
from app.models.patterns import BytePattern, FieldHint
from app.services.annotation_service import AnnotationService
from app.services.finding_pack_service import FindingPackService
from app.services.signature_service import SignatureService


def test_finding_pack_roundtrip(tmp_path: Path) -> None:
    anns = AnnotationService()
    a = anns.add_bookmark(0x00, "magic")
    b = anns.add_field_guess(0x04, "u32", confidence=0.6, title="version")
    anns.set_parent(b.id, a.id)
    anns.add_relation(a.id, b.id, RelationKind.CONTAINS)

    sigs = SignatureService()
    # Replace with a tiny custom set for determinism.
    from app.models.patterns import PatternSet

    sigs.set_pattern_set(
        PatternSet(
            id="custom",
            name="Custom",
            patterns=[BytePattern(id="magic_ros", hex="52 4F 53 00", name="magic")],
            field_hints=[
                FieldHint(
                    pattern_id="magic_ros",
                    offset=4,
                    guessed_type="u32",
                    name="version",
                    confidence=0.5,
                )
            ],
        )
    )

    packs = FindingPackService()
    out = tmp_path / "findings.rpack.json"
    packs.export_from_services(
        out,
        anns,
        sigs,
        name="Test Pack",
        author="tester",
        description="roundtrip",
        target_sha256="abc",
    )

    anns2 = AnnotationService()
    sigs2 = SignatureService()
    sigs2.set_pattern_set(PatternSet(id="empty", name="Empty"))
    pack = packs.load_pack(out)
    assert pack.name == "Test Pack"
    assert pack.target_sha256 == "abc"
    stats = packs.import_pack(pack, anns2, sigs2, merge=False)
    assert stats["annotations"] == 2
    assert len(anns2.relations()) == 1
    assert any(p.id == "magic_ros" for p in sigs2.patterns)
    assert any(h.name == "version" for h in sigs2.field_hints)
    child = next(x for x in anns2.all() if x.title == "version")
    assert child.parent_id is not None
