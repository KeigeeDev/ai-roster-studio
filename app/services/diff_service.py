"""Byte-level roster comparison."""

from __future__ import annotations

from app.models.diff import ByteDiff, DiffHunk, DiffKind, DiffReport
from app.models.roster_file import RosterFile


class DiffService:
    """Compare two roster binaries and produce a DiffReport."""

    def __init__(self, *, max_hunks: int = 5000, max_sample_diffs: int = 2000) -> None:
        self.max_hunks = max_hunks
        self.max_sample_diffs = max_sample_diffs

    def compare(self, a: RosterFile, b: RosterFile) -> DiffReport:
        da, db = a.data, b.data
        size_a, size_b = len(da), len(db)
        common = min(size_a, size_b)

        hunks: list[DiffHunk] = []
        samples: list[ByteDiff] = []
        changed = 0

        i = 0
        while i < common:
            if da[i] == db[i]:
                i += 1
                continue
            start = i
            while i < common and da[i] != db[i]:
                if len(samples) < self.max_sample_diffs:
                    samples.append(
                        ByteDiff(
                            offset=i,
                            kind=DiffKind.CHANGED,
                            a_value=da[i],
                            b_value=db[i],
                        )
                    )
                i += 1
            length = i - start
            changed += length
            if len(hunks) < self.max_hunks:
                hunks.append(
                    DiffHunk(
                        offset=start,
                        length=length,
                        kind=DiffKind.CHANGED,
                        a_bytes=da[start:i],
                        b_bytes=db[start:i],
                    )
                )

        added = 0
        removed = 0
        if size_b > size_a:
            added = size_b - size_a
            if len(hunks) < self.max_hunks:
                hunks.append(
                    DiffHunk(
                        offset=common,
                        length=added,
                        kind=DiffKind.ADDED,
                        a_bytes=b"",
                        b_bytes=db[common:],
                    )
                )
            for j in range(common, min(size_b, common + self.max_sample_diffs)):
                samples.append(
                    ByteDiff(offset=j, kind=DiffKind.ADDED, a_value=None, b_value=db[j])
                )
        elif size_a > size_b:
            removed = size_a - size_b
            if len(hunks) < self.max_hunks:
                hunks.append(
                    DiffHunk(
                        offset=common,
                        length=removed,
                        kind=DiffKind.REMOVED,
                        a_bytes=da[common:],
                        b_bytes=b"",
                    )
                )
            for j in range(common, min(size_a, common + self.max_sample_diffs)):
                samples.append(
                    ByteDiff(offset=j, kind=DiffKind.REMOVED, a_value=da[j], b_value=None)
                )

        total = max(size_a, size_b, 1)
        identical = changed == 0 and added == 0 and removed == 0
        similarity = 1.0 if identical else max(0.0, 1.0 - (changed + added + removed) / total)

        return DiffReport(
            path_a=a.path,
            path_b=b.path,
            size_a=size_a,
            size_b=size_b,
            identical=identical,
            changed_bytes=changed,
            added_bytes=added,
            removed_bytes=removed,
            hunks=hunks,
            sample_diffs=samples,
            similarity=similarity,
        )
