"""Readable string extraction (ASCII and UTF-16)."""

from __future__ import annotations

import re

from app.models.analysis import StringEntry

_ASCII_RE = re.compile(rb"[\x20-\x7E]{4,}")


class StringExtractor:
    """Extract printable strings without assuming ROS encoding."""

    def __init__(
        self,
        *,
        min_ascii_length: int = 4,
        min_utf16_length: int = 4,
        max_results: int = 50_000,
    ) -> None:
        self.min_ascii_length = min_ascii_length
        self.min_utf16_length = min_utf16_length
        self.max_results = max_results

    def extract(self, data: bytes) -> list[StringEntry]:
        results: list[StringEntry] = []
        results.extend(self._extract_ascii(data))
        remaining = self.max_results - len(results)
        if remaining > 0:
            results.extend(self._extract_utf16(data, "utf-16-le", limit=remaining))
        remaining = self.max_results - len(results)
        if remaining > 0:
            results.extend(self._extract_utf16(data, "utf-16-be", limit=remaining))
        results.sort(key=lambda s: (s.offset, s.encoding))
        return results[: self.max_results]

    def _extract_ascii(self, data: bytes) -> list[StringEntry]:
        out: list[StringEntry] = []
        for match in _ASCII_RE.finditer(data):
            raw = match.group()
            if len(raw) < self.min_ascii_length:
                continue
            value = raw.decode("ascii", errors="replace")
            printable = sum(1 for c in value if c.isprintable()) / len(value)
            out.append(
                StringEntry(
                    offset=match.start(),
                    length=len(raw),
                    encoding="ascii",
                    value=value,
                    printable_ratio=printable,
                )
            )
            if len(out) >= self.max_results:
                break
        return out

    def _extract_utf16(self, data: bytes, encoding: str, *, limit: int) -> list[StringEntry]:
        """Scan for UTF-16 runs of ASCII-range characters (conservative).

        Restricting to ASCII-range code units avoids flooding results with
        false positives from float/int tables that decode as CJK/private-use.
        """
        out: list[StringEntry] = []
        little = encoding.endswith("le")
        n = len(data)
        i = 0
        while i + 2 <= n and len(out) < limit:
            chars: list[str] = []
            start = i
            j = i
            while j + 2 <= n:
                unit = int.from_bytes(data[j : j + 2], "little" if little else "big")
                if unit == 0:
                    break
                # Conservative: ASCII printable only (typical for 2K name tables).
                if 0x20 <= unit <= 0x7E:
                    chars.append(chr(unit))
                    j += 2
                else:
                    break
            if len(chars) >= self.min_utf16_length:
                # Prefer null-terminated or reasonably long runs.
                terminated = j + 2 <= n and int.from_bytes(
                    data[j : j + 2], "little" if little else "big"
                ) == 0
                if terminated or len(chars) >= 6:
                    value = "".join(chars)
                    out.append(
                        StringEntry(
                            offset=start,
                            length=j - start,
                            encoding=encoding,
                            value=value,
                            printable_ratio=1.0,
                        )
                    )
                    i = j + 2
                    continue
            i += 2
        return out
