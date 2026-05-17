from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path


TEXTURE_EXTENSIONS = {".dds", ".tga", ".plt"}
METADATA_EXTENSIONS = {".txi", ".mtr"}
CONTAINER_EXTENSIONS = {".erf", ".hak", ".bif", ".key"}


@dataclass(frozen=True)
class Resource:
    resref: str
    restype: str
    source_id: str
    source_kind: str
    physical_path: str
    relative_path: str
    priority: int
    size_bytes: int
    sha1: str | None
    is_container_member: bool = False
    container_path: str | None = None
    container_index: int | None = None
    resource_index: int | None = None
    resource_id: int | None = None

    @property
    def winner_key(self) -> str:
        return f"{self.resref}.{self.restype}".lower()


def sha1_file(path: Path) -> str:
    digest = hashlib.sha1()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def resref_for(path: Path) -> str:
    return path.stem.lower()


def restype_for(path: Path) -> str:
    return path.suffix.lower().lstrip(".")
