from __future__ import annotations

import hashlib
import struct
from pathlib import Path
from typing import Any


BIF_HEADER = struct.Struct("<4s4sIII")
BIF_VARIABLE_ENTRY = struct.Struct("<IIIHH")


def read_bif_table(bif_path: Path) -> list[dict[str, int]]:
    data = bif_path.read_bytes()
    variable_count, _fixed_count, variable_table_offset = _read_header(data, bif_path)
    entries: list[dict[str, int]] = []
    for index in range(variable_count):
        offset = variable_table_offset + index * BIF_VARIABLE_ENTRY.size
        resource_id, data_offset, size_bytes, restype, _unused = BIF_VARIABLE_ENTRY.unpack_from(data, offset)
        entries.append(
            {
                "resource_index": index,
                "resource_id": resource_id,
                "data_offset": data_offset,
                "size_bytes": size_bytes,
                "restype_id": restype,
            }
        )
    return entries


def read_bif_payload(bif_path: Path, resource_index: int) -> bytes:
    data = bif_path.read_bytes()
    table = read_bif_table_from_bytes(data, bif_path)
    if resource_index < 0 or resource_index >= len(table):
        raise IndexError(f"BIF resource index {resource_index} out of range for {bif_path}")
    entry = table[resource_index]
    start = entry["data_offset"]
    end = start + entry["size_bytes"]
    return data[start:end]


def read_bif_table_from_bytes(data: bytes, bif_path: Path) -> list[dict[str, int]]:
    variable_count, _fixed_count, variable_table_offset = _read_header(data, bif_path)
    entries: list[dict[str, int]] = []
    for index in range(variable_count):
        offset = variable_table_offset + index * BIF_VARIABLE_ENTRY.size
        resource_id, data_offset, size_bytes, restype, _unused = BIF_VARIABLE_ENTRY.unpack_from(data, offset)
        entries.append(
            {
                "resource_index": index,
                "resource_id": resource_id,
                "data_offset": data_offset,
                "size_bytes": size_bytes,
                "restype_id": restype,
            }
        )
    return entries


def extract_index_resource(resource: dict[str, Any], *, output_root: Path) -> dict[str, Any]:
    bif_path = resolve_bif_path(resource)
    resource_index = resource.get("resource_index")
    if resource_index is None:
        raise ValueError(f"resource is missing resource_index: {resource.get('winner_key')}")
    payload = read_bif_payload(bif_path, int(resource_index))
    output_path = output_root / str(resource["winner_key"]).lower()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_bytes(payload)
    return {
        "resref": resource["resref"],
        "restype": resource["restype"],
        "winner_key": resource["winner_key"],
        "source_path": str(bif_path),
        "output_path": str(output_path),
        "size_bytes": len(payload),
        "sha1": hashlib.sha1(payload).hexdigest(),
    }


def resolve_bif_path(resource: dict[str, Any]) -> Path:
    container_path = resource.get("container_path")
    if not container_path:
        relative_path = str(resource.get("relative_path", ""))
        container_path = relative_path.rsplit("/", 1)[0]
    key_path = Path(str(resource["physical_path"]))
    candidates = [
        key_path.parent / str(container_path),
        key_path.parent.parent / str(container_path),
        Path(str(container_path)),
    ]
    for candidate in candidates:
        if candidate.exists():
            return candidate
    raise FileNotFoundError(f"could not resolve BIF path {container_path!r} for {resource.get('winner_key')}")


def _read_header(data: bytes, bif_path: Path) -> tuple[int, int, int]:
    if len(data) < BIF_HEADER.size:
        raise ValueError(f"BIF file is too small: {bif_path}")
    signature, version, variable_count, fixed_count, variable_table_offset = BIF_HEADER.unpack_from(data, 0)
    if signature != b"BIFF":
        raise ValueError(f"invalid BIF signature in {bif_path}: {signature!r}")
    if version not in {b"V1  ", b"V1.1"}:
        raise ValueError(f"unsupported BIF version in {bif_path}: {version!r}")
    return variable_count, fixed_count, variable_table_offset
