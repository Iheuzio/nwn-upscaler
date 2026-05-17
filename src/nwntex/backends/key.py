from __future__ import annotations

import struct
from pathlib import Path
from typing import Any

from nwntex.model import Resource


RESTYPE_TO_EXTENSION = {
    3: "tga",
    6: "plt",
    2002: "mdl",
    2017: "2da",
    2022: "txi",
    2033: "dds",
    2072: "mtr",
}

KEY_HEADER = struct.Struct("<4s4sIIIIII32s")
KEY_FILE_ENTRY = struct.Struct("<IIHH")
KEY_RESOURCE_ENTRY = struct.Struct("<16sHI")


def enumerate_key_resources(
    key_path: Path,
    source: dict[str, Any],
    *,
    allowed_extensions: set[str],
) -> list[Resource]:
    data = key_path.read_bytes()
    file_count, key_count, file_table_offset, key_table_offset = _read_header(data, key_path)
    bif_names = _read_bif_names(data, file_count, file_table_offset)
    resources: list[Resource] = []

    for index in range(key_count):
        offset = key_table_offset + index * KEY_RESOURCE_ENTRY.size
        raw_resref, raw_restype, resource_id = KEY_RESOURCE_ENTRY.unpack_from(data, offset)
        extension = RESTYPE_TO_EXTENSION.get(raw_restype)
        if extension is None:
            continue
        if allowed_extensions and f".{extension}" not in allowed_extensions:
            continue

        resref = raw_resref.split(b"\x00", 1)[0].decode("ascii", errors="ignore").strip().lower()
        if not resref:
            continue
        bif_index = (resource_id >> 20) & 0xFFF
        resource_index = resource_id & 0xFFFFF
        bif_name = bif_names[bif_index] if bif_index < len(bif_names) else f"bif_{bif_index}"
        resources.append(
            Resource(
                resref=resref,
                restype=extension,
                source_id=source["id"],
                source_kind=source["kind"],
                physical_path=str(key_path),
                relative_path=f"{bif_name}/{resref}.{extension}",
                priority=int(source.get("priority", 0)),
                size_bytes=0,
                sha1=None,
                is_container_member=True,
                container_path=bif_name,
                container_index=bif_index,
                resource_index=resource_index,
                resource_id=resource_id,
            )
        )

    return resources


def _read_header(data: bytes, key_path: Path) -> tuple[int, int, int, int]:
    if len(data) < KEY_HEADER.size:
        raise ValueError(f"KEY file is too small: {key_path}")
    signature, version, file_count, key_count, file_table_offset, key_table_offset, _year, _day, _padding = (
        KEY_HEADER.unpack_from(data, 0)
    )
    if signature != b"KEY ":
        raise ValueError(f"invalid KEY signature in {key_path}: {signature!r}")
    if version not in {b"V1  ", b"V1.1"}:
        raise ValueError(f"unsupported KEY version in {key_path}: {version!r}")
    return file_count, key_count, file_table_offset, key_table_offset


def _read_bif_names(data: bytes, file_count: int, file_table_offset: int) -> list[str]:
    names: list[str] = []
    for index in range(file_count):
        offset = file_table_offset + index * KEY_FILE_ENTRY.size
        _size, name_offset, name_size, _drives = KEY_FILE_ENTRY.unpack_from(data, offset)
        raw_name = data[name_offset : name_offset + name_size]
        name = raw_name.split(b"\x00", 1)[0].decode("utf-8", errors="replace").replace("\\", "/")
        names.append(name)
    return names
