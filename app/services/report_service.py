"""Export analysis / RE findings to Markdown, JSON, CSV, HTML."""

from __future__ import annotations

import csv
import json
from io import StringIO
from pathlib import Path

from app.models.analysis import AnalysisReport
from app.models.annotations import Annotation
from app.models.diff import DiffReport
from app.models.player_parse import PlayerParseResult


class ReportService:
    """Generate portable analysis reports."""

    def export(
        self,
        report: AnalysisReport,
        path: str | Path,
        *,
        annotations: list[Annotation] | None = None,
        fmt: str | None = None,
    ) -> Path:
        out = Path(path)
        fmt = (fmt or out.suffix.lstrip(".")).lower()
        if fmt == "json":
            self._write_json(report, out, annotations=annotations or [])
        elif fmt == "md" or fmt == "markdown":
            out.write_text(
                self.to_markdown(report, annotations=annotations or []),
                encoding="utf-8",
            )
        elif fmt == "csv":
            self._write_structures_csv(report, out)
        elif fmt == "html":
            out.write_text(self.to_html(report, annotations=annotations or []), encoding="utf-8")
        else:
            raise ValueError(f"Unsupported report format: {fmt}")
        return out

    def export_players(self, result: PlayerParseResult, path: str | Path) -> Path:
        """Export a player parse result as JSON (read-only dump)."""
        out = Path(path)
        out.write_text(
            json.dumps(result.model_dump(mode="json"), indent=2),
            encoding="utf-8",
        )
        return out

    def export_diff(self, diff: DiffReport, path: str | Path) -> Path:
        out = Path(path)
        payload = diff.model_dump(mode="json")
        # bytes are not JSON-serializable via model_dump with mode json for hunks —
        # DiffHunk uses bytes; convert manually.
        serializable = {
            **{k: v for k, v in payload.items() if k not in ("hunks", "sample_diffs")},
            "hunks": [
                {
                    "offset": h.offset,
                    "length": h.length,
                    "kind": h.kind.value,
                    "a_hex": h.a_bytes.hex(),
                    "b_hex": h.b_bytes.hex(),
                }
                for h in diff.hunks[:500]
            ],
            "sample_diffs": [d.model_dump(mode="json") for d in diff.sample_diffs[:500]],
        }
        out.write_text(json.dumps(serializable, indent=2), encoding="utf-8")
        return out

    def to_markdown(
        self, report: AnalysisReport, *, annotations: list[Annotation] | None = None
    ) -> str:
        fi = report.file_info
        lines = [
            "# Roster Analysis Report",
            "",
            f"**File:** `{fi.path}`  ",
            f"**Size:** {fi.size} bytes  ",
            f"**SHA-256:** `{fi.sha256}`  ",
            f"**Magic:** `{fi.magic_hex}`  ",
            f"**Endian:** {fi.endianness.value}  ",
            f"**Possible version:** {fi.possible_version or 'unknown'}",
            "",
            "## Statistics",
            "",
        ]
        for k, v in report.statistics.items():
            lines.append(f"- **{k}:** {v}")
        lines += ["", "## Detected Structures", ""]
        lines.append("| Name | Offset | Length | RecSize | Count | Confidence |")
        lines.append("|---|---:|---:|---:|---:|---:|")
        for s in report.structure_summary():
            lines.append(
                f"| {s['name']} | 0x{s['offset']:X} | {s['length']} | "
                f"{s['record_size']} | {s['record_count']} | {s['confidence']}% |"
            )
        lines += ["", "## Strings (first 50)", ""]
        for s in report.strings[:50]:
            lines.append(f"- `0x{s.offset:08X}` [{s.encoding}] ({s.length}) `{s.value}`")
        lines += ["", "## Unknown Regions", ""]
        for u in report.unknown_regions[:40]:
            lines.append(f"- `0x{u.offset:08X}` len={u.length}")
        if annotations:
            lines += ["", "## Annotations", ""]
            for a in annotations:
                lines.append(
                    f"- [{a.kind.value}] `0x{a.offset:08X}` **{a.title}** — {a.body}"
                )
        lines += ["", "## Notes", ""]
        for n in report.notes:
            lines.append(f"- {n}")
        lines.append("")
        return "\n".join(lines)

    def to_html(
        self, report: AnalysisReport, *, annotations: list[Annotation] | None = None
    ) -> str:
        mdish = self.to_markdown(report, annotations=annotations)
        # Lightweight HTML wrap without requiring markdown lib.
        escaped = (
            mdish.replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
        )
        body = "<br>\n".join(escaped.splitlines())
        return (
            "<!DOCTYPE html><html><head><meta charset='utf-8'>"
            "<title>Roster Analysis</title>"
            "<style>body{font-family:ui-monospace,Consolas,monospace;background:#121212;"
            "color:#e0e0e0;padding:24px;line-height:1.45} "
            "code{color:#80cbc4}</style></head><body>"
            f"{body}</body></html>"
        )

    def _write_json(
        self,
        report: AnalysisReport,
        path: Path,
        *,
        annotations: list[Annotation],
    ) -> None:
        payload = report.model_dump(mode="json")
        # header_preview is bytes — ensure hex
        payload["header_preview_hex"] = report.header_preview.hex()
        payload.pop("header_preview", None)
        payload["file_info"]["magic_bytes"] = report.file_info.magic_bytes.hex()
        payload["annotations"] = [a.model_dump(mode="json") for a in annotations]
        path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def _write_structures_csv(self, report: AnalysisReport, path: Path) -> None:
        buf = StringIO()
        writer = csv.DictWriter(
            buf,
            fieldnames=["name", "offset", "length", "record_size", "record_count", "confidence"],
        )
        writer.writeheader()
        for row in report.structure_summary():
            writer.writerow(row)
        path.write_text(buf.getvalue(), encoding="utf-8")
