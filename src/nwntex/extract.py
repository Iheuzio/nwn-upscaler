from __future__ import annotations

from pathlib import Path
from typing import Any

from .backends.bif import extract_index_resource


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
        if not index_resource.get("is_container_member"):
            skipped.append({"winner_key": winner_key, "reason": "not_container_member"})
            continue
        if index_resource.get("source_kind") != "key":
            skipped.append({"winner_key": winner_key, "reason": "unsupported_source_kind"})
            continue
        artifacts.append(extract_index_resource(index_resource, output_root=output_root))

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
