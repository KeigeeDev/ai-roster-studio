"""Headless roster analysis CLI (no GUI) — useful for CI and scripting."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from rich.console import Console
from rich.table import Table

from app.parser.analyzer import RosterAnalyzer
from app.services.report_service import ReportService


def main() -> int:
    parser = argparse.ArgumentParser(description="Analyze an NBA 2K14 .ROS file")
    parser.add_argument("path", type=Path, help="Path to .ROS file")
    parser.add_argument("--export", type=Path, help="Optional export path (.md/.json/.csv/.html)")
    parser.add_argument("--json", action="store_true", help="Print structure summary as JSON")
    args = parser.parse_args()

    data = args.path.read_bytes()
    report = RosterAnalyzer().analyze(data, path=str(args.path))
    console = Console()

    console.print(f"[bold]{args.path}[/bold] — {report.file_info.size} bytes")
    console.print(f"SHA-256: {report.file_info.sha256}")
    console.print(f"Magic: {report.file_info.magic_hex}")
    console.print(f"Endian: {report.file_info.endianness.value}")

    table = Table(title="Detected Structures")
    table.add_column("Name")
    table.add_column("Offset")
    table.add_column("RecSize", justify="right")
    table.add_column("Count", justify="right")
    table.add_column("Conf", justify="right")
    for row in report.structure_summary()[:20]:
        table.add_row(
            row["name"],
            f"0x{row['offset']:X}",
            str(row["record_size"]),
            str(row["record_count"]),
            f"{row['confidence']}%",
        )
    console.print(table)
    console.print(
        f"Strings: {len(report.strings)} | Null regions: {len(report.null_regions)} | "
        f"Pointers: {len(report.pointers)}"
    )

    if args.json:
        console.print_json(json.dumps(report.structure_summary()[:50]))
    if args.export:
        ReportService().export(report, args.export)
        console.print(f"[green]Exported[/green] {args.export}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
