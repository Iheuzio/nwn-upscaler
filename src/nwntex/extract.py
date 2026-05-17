from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any

from .backends.bif import extract_index_resource
from .backends.erf import extract_erf_resource_by_index, extract_erf_resource_by_name


def extract_manifest_sources(
    index: dict[str, Any],
    manifest: dict[str, Any],
    *,
    output_root: Path,
    filters: dict[str, Any] | None = None,
) -> dict[str, Any]:
    winners = {
        resource["winner_key"]: resource
        for resource in index.get("resources", [])
        if resource.get("is_runtime_winner") and resource.get("winner_key")
    }
    filters = filters or {}
    artifacts: list[dict[str, Any]] = []
    skipped: list[dict[str, str]] = []
    selected_count = 0
    limit = filters.get("limit")

    for manifest_resource in manifest.get("resources", []):
        if not _matches_filters(manifest_resource, filters):
            continue
        if limit is not None and selected_count >= int(limit):
            break
        selected_count += 1
        winner_key = f"{manifest_resource['resref']}.{manifest_resource['restype']}".lower()
        index_resource = winners.get(winner_key)
        if index_resource is None:
            skipped.append({"winner_key": winner_key, "reason": "missing_index_resource"})
            continue

        # Extract based on source kind
        try:
            if index_resource.get("source_kind") == "key":
                artifact = extract_index_resource(index_resource, output_root=output_root)
            elif index_resource.get("source_kind") == "erf":
                artifact = _extract_erf_resource(index_resource, output_root)
            elif index_resource.get("source_kind") == "loose":
                artifact = _extract_loose_resource(index_resource, output_root)
            else:
                skipped.append({"winner_key": winner_key, "reason": "unsupported_source_kind"})
                continue
            artifacts.append(artifact)
        except Exception as e:
            skipped.append({"winner_key": winner_key, "reason": f"extraction_error: {e}"})

    return {
        "schema": 1,
        "project": manifest.get("project") or index.get("project"),
        "output_root": str(output_root),
        "artifacts": artifacts,
        "skipped": skipped,
        "summary": {
            "selected_count": selected_count,
            "artifact_count": len(artifacts),
            "skipped_count": len(skipped),
        },
    }


def _extract_loose_resource(resource: dict[str, Any], output_root: Path) -> dict[str, Any]:
    """Copy a loose resource to the output directory."""
    source_path = Path(resource.get("physical_path", ""))
    resref = resource.get("resref", "")
    restype = resource.get("restype", "")

    if not source_path.exists():
        raise FileNotFoundError(f"Source file not found: {source_path}")

    output_path = output_root / f"{resref}.{restype}"
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # Copy the file
    import shutil

    shutil.copy2(source_path, output_path)

    import hashlib

    payload = output_path.read_bytes()
    return {
        "resref": resref,
        "restype": restype,
        "winner_key": f"{resref}.{restype}".lower(),
        "source_path": str(source_path),
        "output_path": str(output_path),
        "size_bytes": len(payload),
        "sha1": hashlib.sha1(payload).hexdigest(),
    }


def _extract_erf_resource(resource: dict[str, Any], output_root: Path) -> dict[str, Any]:
    """Extract a resource from an ERF/HAK container."""
    container_path = Path(resource.get("physical_path", ""))
    resref = resource.get("resref", "")
    restype = resource.get("restype", "")

    if not container_path.exists():
        raise FileNotFoundError(f"ERF container not found: {container_path}")

    payload = extract_erf_resource_by_name(container_path, resref, restype)
    if payload is None:
        raise ValueError(f"Resource {resref}.{restype} not found in {container_path}")

    output_path = output_root / f"{resref}.{restype}"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_bytes(payload)

    return {
        "resref": resref,
        "restype": restype,
        "winner_key": f"{resref}.{restype}".lower(),
        "source_path": str(container_path),
        "output_path": str(output_path),
        "size_bytes": len(payload),
        "sha1": hashlib.sha1(payload).hexdigest(),
    }


def _matches_filters(resource: dict[str, Any], filters: dict[str, Any]) -> bool:
    class_names = {item.lower() for item in filters.get("classes", [])}
    routes = {item.lower() for item in filters.get("routes", [])}
    restypes = {item.lower() for item in filters.get("restypes", [])}
    prefixes = [item.lower() for item in filters.get("resref_prefixes", [])]
    contains = [item.lower() for item in filters.get("resref_contains", [])]
    resref = str(resource.get("resref", "")).lower()

    if class_names and str(resource.get("class", "")).lower() not in class_names:
        return False
    if routes and str(resource.get("recipe", {}).get("route", "")).lower() not in routes:
        return False
    if restypes and str(resource.get("restype", "")).lower() not in restypes:
        return False
    if prefixes and not any(resref.startswith(prefix) for prefix in prefixes):
        return False
    if contains and not any(token in resref for token in contains):
        return False
    return True
