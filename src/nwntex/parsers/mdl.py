from __future__ import annotations

import struct
from dataclasses import dataclass, field
from typing import Any


@dataclass
class BitmapRef:
    slot: str
    resref: str
    mapping: str = ""
    flags: int = 0


@dataclass
class MDLParserResult:
    resref: str = ""
    bitmaps: list[BitmapRef] = field(default_factory=list)
    surfaces: list[dict[str, Any]] = field(default_factory=list)
    raw_text: str = ""


def parse_mdl(content: bytes | str) -> MDLParserResult:
    if isinstance(content, bytes):
        return _parse_mdl_binary(content)
    return _parse_mdl_ascii(content)


def _parse_mdl_ascii(content: str) -> MDLParserResult:
    result = MDLParserResult()
    lines = content.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        if line.lower().startswith("node ") and " bitmap " in line.lower():
            bitmap_match = _extract_bitmap_node(line)
            if bitmap_match:
                result.bitmaps.append(bitmap_match)
        elif line.lower().startswith("node "):
            surface = _parse_surface_node(lines, i)
            if surface:
                result.surfaces.append(surface)
        i += 1
    result.raw_text = content
    return result


def _extract_bitmap_node(line: str) -> BitmapRef | None:
    import re
    match = re.match(r'node\s+(\S+)\s+bitmap\s+(\S+)', line, re.IGNORECASE)
    if match:
        slot = match.group(1)
        resref = match.group(2).split('.')[0]
        return BitmapRef(slot=slot, resref=resref)
    return None


def _parse_surface_node(lines: list[str], start_idx: int) -> dict[str, Any] | None:
    surface: dict[str, Any] = {"name": "", "properties": {}}
    line = lines[start_idx].strip()
    import re
    match = re.match(r'node\s+(\S+)', line, re.IGNORECASE)
    if match:
        surface["name"] = match.group(1)
    return surface


def _parse_mdl_binary(content: bytes) -> MDLParserResult:
    result = MDLParserResult()
    try:
        if len(content) < 4:
            return result
        if content[:4] == b"MDLE":
            return _parse_mdl_compiled(content)
        return result
    except Exception:
        return result


def _parse_mdl_compiled(content: bytes) -> MDLParserResult:
    result = MDLParserResult()
    try:
        offset = 4
        while offset < len(content):
            if offset + 4 > len(content):
                break
            chunk_id = struct.unpack_from("<I", content, offset)[0]
            offset += 4
            if offset + 4 > len(content):
                break
            chunk_size = struct.unpack_from("<I", content, offset)[0]
            offset += 4
            if chunk_id == 0x4249544D:
                _parse_bitmap_chunk(content, offset, chunk_size, result)
            offset += chunk_size
    except Exception:
        pass
    return result


def _parse_bitmap_chunk(content: bytes, offset: int, size: int, result: MDLParserResult) -> None:
    try:
        end = offset + size
        data = content[offset:end]
        text = data.decode("utf-8", errors="ignore")
        for line in text.splitlines():
            bitmap = _extract_bitmap_node(line)
            if bitmap:
                result.bitmaps.append(bitmap)
    except Exception:
        pass


def get_bitmap_references(mdl_content: bytes | str) -> list[dict[str, str]]:
    parsed = parse_mdl(mdl_content)
    refs: list[dict[str, str]] = []
    for bitmap in parsed.bitmaps:
        refs.append({
            "slot": bitmap.slot,
            "resref": bitmap.resref,
            "mapping": bitmap.mapping,
            "flags": str(bitmap.flags),
        })
    return refs