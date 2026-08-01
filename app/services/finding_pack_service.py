"""Export / import collaborative finding packs (.rpack.json)."""

from __future__ import annotations

import json
from pathlib import Path

from app.models.annotations import Annotation, AnnotationRelation
from app.models.finding_pack import FindingPack
from app.models.patterns import BytePattern, FieldHint
from app.services.annotation_service import AnnotationService
from app.services.signature_service import SignatureService


class FindingPackService:
    """Build and restore portable RE finding packs."""

    def build_pack(
        self,
        *,
        name: str,
        author: str = "",
        description: str = "",
        notes: str = "",
        target_sha256: str | None = None,
        annotations: list[Annotation] | None = None,
        relations: list[AnnotationRelation] | None = None,
        patterns: list[BytePattern] | None = None,
        field_hints: list[FieldHint] | None = None,
    ) -> FindingPack:
        return FindingPack(
            name=name,
            author=author,
            description=description,
            notes=notes,
            target_sha256=target_sha256,
            annotations=list(annotations or []),
            relations=list(relations or []),
            patterns=list(patterns or []),
            field_hints=list(field_hints or []),
        )

    def export_pack(self, pack: FindingPack, path: str | Path) -> Path:
        out = Path(path)
        # Prefer .rpack.json when no suffix was provided.
        if out.suffix == "":
            out = out.with_suffix(".rpack.json")
        out.write_text(
            json.dumps(pack.model_dump(mode="json"), indent=2),
            encoding="utf-8",
        )
        return out

    def load_pack(self, path: str | Path) -> FindingPack:
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
        return FindingPack.model_validate(raw)

    def import_pack(
        self,
        pack: FindingPack,
        annotation_service: AnnotationService,
        signature_service: SignatureService,
        *,
        merge: bool = True,
    ) -> dict[str, int]:
        """Import pack contents into live services.

        When merge=False, clears annotations first. Patterns always merge by id.
        """
        if not merge:
            annotation_service.clear()

        payload = {
            "annotations": [a.model_dump(mode="json") for a in pack.annotations],
            "relations": [r.model_dump(mode="json") for r in pack.relations],
        }
        ann_count = annotation_service.import_payload(payload)
        signature_service.merge_patterns(pack.patterns, pack.field_hints)
        return {
            "annotations": ann_count,
            "relations": len(pack.relations),
            "patterns": len(pack.patterns),
            "field_hints": len(pack.field_hints),
        }

    def export_from_services(
        self,
        path: str | Path,
        annotation_service: AnnotationService,
        signature_service: SignatureService,
        *,
        name: str,
        author: str = "",
        description: str = "",
        notes: str = "",
        target_sha256: str | None = None,
    ) -> Path:
        pack = self.build_pack(
            name=name,
            author=author,
            description=description,
            notes=notes,
            target_sha256=target_sha256,
            annotations=annotation_service.all(),
            relations=annotation_service.relations(),
            patterns=signature_service.patterns,
            field_hints=signature_service.field_hints,
        )
        return self.export_pack(pack, path)
