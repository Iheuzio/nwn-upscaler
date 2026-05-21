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
    vertices: list[tuple[float, float, float]] = field(default_factory=list)
    faces: list[tuple[int, int, int]] = field(default_factory=list)
    uvs: list[tuple[float, float]] = field(default_factory=list)
    normals: list[tuple[float, float, float]] = field(default_factory=list)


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
            surface = _parse_geometry_node(lines, i, result)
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


def _parse_geometry_node(lines: list[str], start_idx: int, result: MDLParserResult) -> dict[str, Any] | None:
    surface: dict[str, Any] = {"name": "", "properties": {}}
    line = lines[start_idx].strip()
    import re
    match = re.match(r'node\s+(\S+)', line, re.IGNORECASE)
    if match:
        surface["name"] = match.group(1)
    
    brace_depth = 0
    if '{' in line:
        brace_depth += 1
    i = start_idx
    while i < len(lines):
        line = lines[i].strip()
        if '{' in line:
            brace_depth += 1
        if '}' in line:
            brace_depth -= 1
            if brace_depth <= 0:
                break
        lower_line = line.lower()
        if lower_line.startswith('vertices') and '{' in line:
            i = _parse_vertices_block(lines, i, result)
        elif lower_line.startswith('faces') and '{' in line:
            i = _parse_faces_block(lines, i, result)
        elif lower_line.startswith('uv_coords') and '{' in line:
            i = _parse_uvs_block(lines, i, result)
        elif lower_line.startswith('normals') and '{' in line:
            i = _parse_normals_block(lines, i, result)
        i += 1
    return surface


def _parse_vertices_block(lines: list[str], start_idx: int, result: MDLParserResult) -> int:
    i = start_idx
    brace_depth = 0
    while i < len(lines):
        line = lines[i].strip()
        if '{' in line:
            brace_depth += 1
        if '}' in line:
            brace_depth -= 1
            if brace_depth <= 0:
                return i
        if brace_depth > 0:
            parts = line.split()
            if len(parts) >= 3:
                try:
                    x, y, z = float(parts[0]), float(parts[1]), float(parts[2])
                    result.vertices.append((x, y, z))
                except ValueError:
                    pass
        i += 1
    return i


def _parse_faces_block(lines: list[str], start_idx: int, result: MDLParserResult) -> int:
    i = start_idx
    brace_depth = 0
    while i < len(lines):
        line = lines[i].strip()
        if '{' in line:
            brace_depth += 1
        if '}' in line:
            brace_depth -= 1
            if brace_depth <= 0:
                return i
        if brace_depth > 0:
            parts = line.split()
            if len(parts) >= 3:
                try:
                    v1, v2, v3 = int(parts[0]), int(parts[1]), int(parts[2])
                    result.faces.append((v1, v2, v3))
                except ValueError:
                    pass
        i += 1
    return i


def _parse_uvs_block(lines: list[str], start_idx: int, result: MDLParserResult) -> int:
    i = start_idx
    brace_depth = 0
    while i < len(lines):
        line = lines[i].strip()
        if '{' in line:
            brace_depth += 1
        if '}' in line:
            brace_depth -= 1
            if brace_depth <= 0:
                return i
        if brace_depth > 0:
            parts = line.split()
            if len(parts) >= 2:
                try:
                    u, v = float(parts[0]), float(parts[1])
                    result.uvs.append((u, v))
                except ValueError:
                    pass
        i += 1
    return i


def _parse_normals_block(lines: list[str], start_idx: int, result: MDLParserResult) -> int:
    i = start_idx
    brace_depth = 0
    while i < len(lines):
        line = lines[i].strip()
        if '{' in line:
            brace_depth += 1
        if '}' in line:
            brace_depth -= 1
            if brace_depth <= 0:
                return i
        if brace_depth > 0:
            parts = line.split()
            if len(parts) >= 3:
                try:
                    x, y, z = float(parts[0]), float(parts[1]), float(parts[2])
                    result.normals.append((x, y, z))
                except ValueError:
                    pass
        i += 1
    return i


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