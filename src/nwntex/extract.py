from __future__ import annotations

from pathlib import Path
from typing import Any

from .backends.bif import extract_index_resource


def extract_manifest_sources(index: dict[str, Any], manifest: dict[str, Any], *, output_root: Path) -> dict[str, Any]:
    winners = {
        resource["winner_key"]: resource
        for resource in index.get("resources", [])
        if resource.get("is_runtime_winner") and resource.get("winner_key")
    }
    artifacts: list[dict[str, Any]] = []
    skipped: list[dict[str, str]] = []

    for manifest_resource in manifest.get("resources", []):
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
            "artifact_count": len(artifacts),
            "skipped_count": len(skipped),
        },
    }
