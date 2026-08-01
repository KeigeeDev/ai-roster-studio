"""Annotation graph: parents, relations, export schema."""

from __future__ import annotations

from pathlib import Path

import pytest
from app.models.annotations import RelationKind
from app.services.annotation_service import AnnotationService


def test_parent_hierarchy() -> None:
    svc = AnnotationService()
    parent = svc.add_label(0x100, "player_table", length=64)
    child = svc.add_field_guess(0x104, "u32", confidence=0.8, title="overall")
    svc.set_parent(child.id, parent.id)
    assert svc.get(child.id) is not None
    assert svc.get(child.id).parent_id == parent.id  # type: ignore[union-attr]
    kids = svc.children_of(parent.id)
    assert len(kids) == 1
    assert kids[0].id == child.id


def test_parent_cycle_rejected() -> None:
    svc = AnnotationService()
    a = svc.add_bookmark(0x10, "A")
    b = svc.add_bookmark(0x20, "B")
    svc.set_parent(b.id, a.id)
    with pytest.raises(ValueError, match="cycle"):
        svc.set_parent(a.id, b.id)


def test_relations() -> None:
    svc = AnnotationService()
    a = svc.add_bookmark(0x10, "header")
    b = svc.add_note(0x20, "points into table")
    rel = svc.add_relation(a.id, b.id, RelationKind.POINTS_TO, note="hypothesis")
    assert rel.kind == RelationKind.POINTS_TO
    assert len(svc.relations_for(a.id)) == 1
    summary = svc.relation_summary(a.id)
    assert "points_to" in summary


def test_export_schema_roundtrip(tmp_path: Path) -> None:
    svc = AnnotationService()
    a = svc.add_bookmark(0x100, "header")
    b = svc.add_label(0x200, "table")
    svc.set_parent(b.id, a.id)
    svc.add_relation(a.id, b.id, "contains")
    out = tmp_path / "graph.json"
    svc.export_json(out)

    svc2 = AnnotationService()
    count = svc2.import_json(out)
    assert count == 2
    assert len(svc2.relations()) == 1
    child = next(x for x in svc2.all() if x.title == "table")
    assert child.parent_id is not None


def test_legacy_list_import(tmp_path: Path) -> None:
    """Phase 1 bare-list annotation JSON still imports."""
    import json

    path = tmp_path / "legacy.json"
    path.write_text(
        json.dumps(
            [
                {
                    "kind": "bookmark",
                    "offset": 16,
                    "length": 1,
                    "title": "legacy",
                }
            ]
        ),
        encoding="utf-8",
    )
    svc = AnnotationService()
    assert svc.import_json(path) == 1
    assert svc.bookmarks()[0].title == "legacy"
