from __future__ import annotations

import hashlib
import struct
from pathlib import Path
from typing import Any

from nwntex.model import Resource

ERF_HEADER = struct.Struct("<4s4sIIIIII")
ERF_ENTRY = struct.Struct("<16sHII")

RESTYPE_TO_EXTENSION = {
    0: "res",
    1: "bmp",
    2: "mve",
    3: "tga",
    4: "wav",
    5: "plt",
    6: "ini",
    7: "txt",
    10: "mp3",
    11: "gff",
    12: "bic",
    13: "gui",
    14: "xml",
    15: "plt",
    16: "bik",
    17: "ndb",
    20: "ssf",
    22: "nss",
    23: "ncs",
    24: "mod",
    25: "are",
    26: "set",
    27: "ifo",
    28: "bic",
    30: "wok",
    31: "2da",
    32: "tlk",
    33: "txi",
    34: "git",
    35: "uti",
    36: "utc",
    37: "utd",
    38: "utp",
    39: "uts",
    40: "utt",
    41: "ute",
    42: "utw",
    43: "uts",
    44: "fac",
    45: "pte",
    46: "ptd",
    47: "ptt",
    48: "dds",
    49: "bic",
    50: "pwk",
    51: "wfx",
    52: "fxp",
    53: "wmp",
    54: "lti",
    55: "ltc",
    56: "lts",
    57: "lta",
    58: "ltm",
    59: "lte",
    60: "ltk",
    61: "ltr",
    62: "ltx",
    63: "lty",
    64: "wfc",
    65: "wfd",
    66: "wfx",
    67: "wfg",
    68: "wfp",
    69: "wfr",
    70: "wfw",
    71: "wfx2",
    72: "wfx3",
    73: "wfx4",
    74: "wfx5",
    75: "wfx6",
    76: "wfx7",
    77: "wfx8",
    78: "wfx9",
    79: "wfx10",
    80: "fxp",
    2000: "pwk",
    2001: "mdb",
    2002: "mdl",
    2003: "mdf",
    2005: "wok",
    2006: "pkb",
    2007: "pks",
    2008: "pfx",
    2009: "mdf",
    2010: "dds",
    2011: "dwk",
    2012: "dds",
    2013: "dwk",
    2014: "pkb",
    2015: "pks",
    2016: "mdb",
    2017: "2da",
    2018: "mdb",
    2019: "mdf",
    2020: "mdf",
    2021: "mdb",
    2022: "txi",
    2023: "fxp",
    2024: "fxp",
    2025: "fxp",
    2026: "fxp",
    2027: "mdf",
    2028: "pkb",
    2029: "pks",
    2030: "pkb",
    2031: "pks",
    2032: "pkb",
    2033: "dds",
    2034: "pks",
    2035: "fxp",
    2036: "fxp",
    2037: "mdf",
    2038: "mdb",
    2039: "mdf",
    2040: "mdb",
    2041: "mdf",
    2042: "dds",
    2043: "mdb",
    2044: "plt",
    2045: "fxp",
    2046: "fxp",
    2047: "fxp",
    2060: "spt",
    2061: "ptm",
    2062: "ptm",
    2063: "ptm",
    2064: "ptm",
    2065: "ptm",
    2066: "ptm",
    2067: "ptm",
    2068: "ptm",
    2069: "ptm",
    2070: "ptm",
    2071: "ptm",
    2072: "mtr",
}

EXTENSION_TO_RESTYPE = {ext: restype for restype, ext in RESTYPE_TO_EXTENSION.items()}


def enumerate_erf_resources(erf_path: Path, source: dict[str, Any], *, allowed_extensions: set[str]) -> list[Resource]:
    """Enumerate resources inside an ERF/HAK container."""
    data = erf_path.read_bytes()
    entry_count, entries = _read_erf_entries(data, erf_path)
    resources: list[Resource] = []

    for index, entry in enumerate(entries):
        raw_resref, restype_id, offset, size = entry
        resref = raw_resref.split(b"\x00", 1)[0].decode("ascii", errors="ignore").strip().lower()
        if not resref:
            continue
        extension = RESTYPE_TO_EXTENSION.get(restype_id)
        if extension is None:
            continue
        if allowed_extensions and f".{extension}" not in allowed_extensions:
            continue

        resources.append(
            Resource(
                resref=resref,
                restype=extension,
                source_id=source["id"],
                source_kind="erf",
                physical_path=str(erf_path),
                relative_path=f"{erf_path.name}/{resref}.{extension}",
                priority=int(source.get("priority", 0)),
                size_bytes=size,
                sha1=None,
                is_container_member=True,
                container_path=erf_path.name,
                container_index=index,
                resource_index=index,
                resource_id=restype_id,
            )
        )

    return resources


def extract_erf_resource(erf_path: Path, resource_index: int) -> bytes:
    """Extract a single resource payload from an ERF/HAK by its entry index."""
    data = erf_path.read_bytes()
    _entry_count, entries = _read_erf_entries(data, erf_path)
    if resource_index < 0 or resource_index >= len(entries):
        raise IndexError(f"ERF resource index {resource_index} out of range for {erf_path}")
    _raw_resref, _restype_id, offset, size = entries[resource_index]
    return data[offset : offset + size]


def extract_erf_resource_by_index(erf_path: Path, resref: str, restype: str) -> bytes | None:
    """Extract a single resource by resref and type from an ERF/HAK file by index."""
    data = erf_path.read_bytes()
    entry_count, entries = _read_erf_entries(data, erf_path)

    target_resref = resref.lower()
    target_restype = restype.lower()
    target_restype_id = EXTENSION_TO_RESTYPE.get(target_restype)

    for index, (raw_resref_entry, restype_id, offset, size) in enumerate(entries):
        entry_resref = raw_resref_entry.split(b"\x00", 1)[0].decode("ascii", errors="ignore").strip().lower()
        if entry_resref == target_resref and restype_id == target_restype_id:
            return data[offset : offset + size]

    return None


def _read_erf_entries(data: bytes, erf_path: Path) -> tuple[int, list[tuple[bytes, int, int, int]]]:
    if len(data) < ERF_HEADER.size:
        raise ValueError(f"ERF file is too small: {erf_path}")

    signature, version, lang_count, localized_size, entry_count, entry_offset, key_count, _reserved = (
        ERF_HEADER.unpack_from(data, 0)
    )

    if signature not in {b"ERF ", b"HAK "}:
        raise ValueError(f"invalid ERF signature in {erf_path}: {signature!r}")
    if version not in {b"V1.0", b"V1.1", b"V2.0", b"V2.2"}:
        raise ValueError(f"unsupported ERF version in {erf_path}: {version!r}")

    # Skip past the localized string table
    description_offset = ERF_HEADER.size
    description_end = description_offset + localized_size

    entries: list[tuple[bytes, int, int, int]] = []

    # V1.0/V1.1: entries are 30 bytes (16 resref + 2 restype + 4 id + 4 offset + 4 size)
    # V2.0+: entries are 26 bytes (16 resref + 2 restype + 4 offset + 4 size)
    if version in {b"V1.0", b"V1.1"}:
        entry_struct = struct.Struct("<16sHIII")  # 30 bytes, 5 fields
        entry_size = 30
    else:
        entry_struct = struct.Struct("<16sHII")  # 26 bytes, 4 fields
        entry_size = 26

    for index in range(entry_count):
        offset = description_end + index * entry_size
        if version in {b"V1.0", b"V1.1"}:
            # V1 format: resref(16), restype(2), resource_id(4), offset(4), size(4)
            raw_resref, raw_restype, _resource_id, actual_offset, actual_size = entry_struct.unpack_from(data, offset)
        else:
            # V2 format: resref(16), restype(2), offset(4), size(4)
            raw_resref, raw_restype, actual_offset, actual_size = entry_struct.unpack_from(data, offset)

        entries.append((raw_resref, raw_restype, actual_offset, actual_size))

    return entry_count, entries


def extract_erf_resource_by_name(erf_path: Path, resref: str, restype: str) -> bytes | None:
    """Extract a single resource by resref and type from an ERF/HAK file."""
    data = erf_path.read_bytes()
    _entry_count, entries = _read_erf_entries(data, erf_path)

    target_resref = resref.lower()
    target_restype = restype.lower()
    extension_to_restype = EXTENSION_TO_RESTYPE
    target_restype_id = None
    for ext, rid in extension_to_restype.items():
        if ext == target_restype:
            target_restype_id = rid
            break

    for index, (raw_resref_entry, restype_id, offset, size) in enumerate(entries):
        entry_resref = raw_resref_entry.split(b"\x00", 1)[0].decode("ascii", errors="ignore").strip().lower()
        if entry_resref == target_resref and (target_restype_id is None or restype_id == target_restype_id):
            return data[offset : offset + size]

    return None


def write_erf(output_path: Path, resources: list[tuple[str, str, bytes]], *, erf_type: str = "HAK ") -> None:
    """Write an ERF/HAK container from a list of (resref, restype, payload) tuples.

    Uses V1.1 format: entries are 30 bytes (16 resref + 2 restype + 4 id + 4 offset + 4 size).
    """
    entry_count = len(resources)
    description_size = 0  # no localized description
    header_size = ERF_HEADER.size
    entry_struct = struct.Struct("<16sHIII")  # 30 bytes for V1.1
    entry_size = entry_struct.size

    # Build entries and payloads
    entry_bytes = bytearray()
    payload_bytes = bytearray()
    current_offset = header_size + description_size + entry_count * entry_size

    for resref, restype, payload in resources:
        restype_id = EXTENSION_TO_RESTYPE.get(restype, 0)
        padded_resref = resref.lower().encode("ascii")[:16].ljust(16, b"\x00")
        entry_bytes.extend(struct.pack("<16sHIII", padded_resref, restype_id, 0, current_offset, len(payload)))
        payload_bytes.extend(payload)
        current_offset += len(payload)

    header = struct.pack(
        "<4s4sIIIIII",
        erf_type.encode("ascii"),
        b"V1.1",
        0,  # lang_count
        0,  # localized_size
        entry_count,
        header_size,  # entry_offset
        0,  # key_count
        0,  # reserved
    )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_bytes(bytes(header) + bytes(entry_bytes) + bytes(payload_bytes))