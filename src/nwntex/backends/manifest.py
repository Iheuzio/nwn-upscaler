from __future__ import annotations

from pathlib import Path
from typing import Any

from nwntex.config import load_json
from nwntex.model import Resource


def load_backend_resources(
    manifest_paths: list[Path],
    *,
    source_records: list[dict[str, Any]],
    allowed_extensions: set[str],
) -> list[Resource]:
    resources: list[Resource] = []
    source_lookup = {str(source["id"]): source for source in source_records if source.get("id") is not None}

    for manifest_path in manifest_paths:
        manifest = load_json(manifest_path)
        resources.extend(
            _resources_from_manifest(
                manifest,
                source_lookup=source_lookup,
                allowed_extensions=allowed_extensions,
            )
        )

    return resources


def _resources_from_manifest(
    manifest: dict[str, Any],
    *,
    source_lookup: dict[str, dict[str, Any]],
    allowed_extensions: set[str],
) -> list[Resource]:
    resources: list[Resource] = []

    for record in manifest.get("resources", []):
        resource = _resource_from_record(record, source_lookup)
        if allowed_extensions and f".{resource.restype}" not in allowed_extensions:
            continue
        resources.append(resource)

    return resources


def _resource_from_record(
    record: dict[str, Any],
    source_lookup: dict[str, dict[str, Any]],
) -> Resource:
    source_id = str(record["source_id"])
    source_record = source_lookup.get(source_id)
    if source_record is None:
        raise ValueError(f"backend resource references unknown source_id: {source_id}")

    resref = str(record.get("resref") or Path(str(record["name"])).stem).lower()
    restype = str(record.get("restype") or Path(str(record["name"])).suffix.lstrip(".")).lower()
    if not resref or not restype:
        raise ValueError(f"backend resource must provide resref/restype or name: {record}")

    return Resource(
        resref=resref,
        restype=restype,
        source_id=source_id,
        source_kind=str(record.get("source_kind") or source_record.get("kind") or "container").lower(),
        physical_path=str(record.get("container_path") or source_record.get("path") or ""),
        relative_path=str(record.get("relative_path") or record.get("name") or f"{resref}.{restype}"),
        priority=int(record.get("priority", source_record.get("priority", 0))),
        size_bytes=int(record.get("size_bytes", 0)),
        sha1=record.get("sha1"),
        is_container_member=True,
        container_path=record.get("container_path"),
        container_index=record.get("container_index"),
        resource_index=record.get("resource_index"),
        resource_id=record.get("resource_id"),
    )
