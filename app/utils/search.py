"""Binary search helpers for the hex viewer."""

from __future__ import annotations

import re
import struct
from dataclasses import dataclass
from enum import StrEnum


class SearchMode(StrEnum):
    HEX = "hex"
    INTEGER = "integer"
    FLOAT = "float"
    STRING = "string"
    SEQUENCE = "sequence"


@dataclass
class BinarySearchQuery:
    mode: SearchMode
    query: str
    little_endian: bool = True
    width: int = 4  # for integer


class BinarySearcher:
    def find_all(self, data: bytes, query: BinarySearchQuery, *, limit: int = 10_000) -> list[int]:
        needle = self._to_bytes(query)
        if not needle:
            return []
        hits: list[int] = []
        start = 0
        while True:
            idx = data.find(needle, start)
            if idx < 0:
                break
            hits.append(idx)
            if len(hits) >= limit:
                break
            start = idx + 1
        return hits

    def _to_bytes(self, query: BinarySearchQuery) -> bytes:
        q = query.query.strip()
        if not q:
            return b""
        if query.mode == SearchMode.HEX:
            cleaned = re.sub(r"[\s,]", "", q)
            if cleaned.startswith("0x") or cleaned.startswith("0X"):
                cleaned = cleaned[2:]
            if len(cleaned) % 2:
                cleaned = "0" + cleaned
            return bytes.fromhex(cleaned)
        if query.mode == SearchMode.STRING:
            return q.encode("utf-8")
        if query.mode == SearchMode.SEQUENCE:
            # Comma/space separated hex bytes
            parts = re.split(r"[\s,]+", q)
            return bytes(int(p, 16) for p in parts if p)
        endian = "<" if query.little_endian else ">"
        if query.mode == SearchMode.INTEGER:
            value = int(q, 0)
            if query.width == 1:
                return struct.pack(f"{endian}B", value & 0xFF)
            if query.width == 2:
                return struct.pack(f"{endian}H", value & 0xFFFF)
            if query.width == 8:
                return struct.pack(f"{endian}Q", value & 0xFFFFFFFFFFFFFFFF)
            return struct.pack(f"{endian}I", value & 0xFFFFFFFF)
        if query.mode == SearchMode.FLOAT:
            return struct.pack(f"{endian}f", float(q))
        return b""
