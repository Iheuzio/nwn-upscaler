from __future__ import annotations

from typing import Any

CONTAINER_SOURCE_KINDS = {"bif", "erf", "hak", "key"}

READY = "ready"
NEEDS_CONTAINER_BACKEND = "needs_container_backend"
MISSING_INDEX_ENTRY = "missing_index_entry"
MISSING_SOURCE = "missing_source"


def build_stage_plan(
    index: dict[str, Any],
    manifest: dict[str, Any],
    *,
    staging_root: str = "work/source",
) -> dict[str, Any]:
    source_lookup = {
        str(source["id"]): source
        for source in index.get("sources", [])
        if source.get("id") is not None
    }
    winner_lookup = {
        resource["winner_key"]: resource
        for resource in index.get("resources", [])
        if resource.get("is_runtime_winner") and resource.get("winner_key")
    }

    resources: list[dict[str, Any]] = []
    source_buckets: dict[str, dict[str, Any]] = {}
    source_order: list[str] = []
    state_counts = {READY: 0, NEEDS_CONTAINER_BACKEND: 0, MISSING_INDEX_ENTRY: 0, MISSING_SOURCE: 0}

    for manifest_index, manifest_resource in enumerate(manifest.get("resources", [])):
        staged = _stage_resource(manifest_resource, manifest_index, winner_lookup, source_lookup)
        resources.append(staged)
        state_counts[staged["stage_state"]] += 1

        bucket_key = staged["source_id"] or "__unresolved__"
        bucket = source_buckets.get(bucket_key)
        if bucket is None:
            bucket = _new_source_bucket(bucket_key, staged, source_lookup.get(bucket_key))
            source_buckets[bucket_key] = bucket
            source_order.append(bucket_key)
        bucket["resources"].append(staged)
        bucket["enumeration_state"] = _merge_state(bucket["enumeration_state"], staged["stage_state"])

    sources = [source_buckets[key] for key in source_order]
    project = manifest.get("project") or index.get("project") or "nwn_texture_overhaul"
    return {
        "schema": 1,
        "project": project,
        "staging_root": staging_root,
        "resources": resources,
        "sources": sources,
        "summary": {
            "resource_count": len(resources),
            "source_count": len(sources),
            "ready_count": state_counts[READY],
            "pending_backend_count": state_counts[NEEDS_CONTAINER_BACKEND],
            "missing_index_count": state_counts[MISSING_INDEX_ENTRY],
            "missing_source_count": state_counts[MISSING_SOURCE],
        },
    }


def _stage_resource(
    manifest_resource: dict[str, Any],
    manifest_index: int,
    winner_lookup: dict[str, dict[str, Any]],
    source_lookup: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    resref = str(manifest_resource.get("resref", "")).lower()
    restype = str(manifest_resource.get("restype", "")).lower()
    winner_key = f"{resref}.{restype}" if resref and restype else ""
    index_resource = winner_lookup.get(winner_key)
    if index_resource is None:
        return {
            "manifest_index": manifest_index,
            "resref": resref,
            "restype": restype,
            "winner_key": winner_key,
            "class": manifest_resource.get("class"),
            "recipe_route": manifest_resource.get("recipe", {}).get("route"),
            "source_id": None,
            "source_kind": None,
            "source_path": None,
            "physical_path": None,
            "relative_path": None,
            "priority": None,
            "is_container_member": False,
            "backend_family": "unknown",
            "stage_state": MISSING_INDEX_ENTRY,
        }

    source_id = index_resource.get("source_id")
    source_record = source_lookup.get(source_id) if source_id is not None else None
    source_kind = str(source_record.get("kind") if source_record else index_resource.get("source_kind") or "").lower()
    source_path = source_record.get("path") if source_record else None

    if source_record is None or not source_record.get("exists", True):
        stage_state = MISSING_SOURCE
    elif index_resource.get("is_container_member") or source_kind in CONTAINER_SOURCE_KINDS:
        stage_state = NEEDS_CONTAINER_BACKEND
    else:
        stage_state = READY

    return {
        "manifest_index": manifest_index,
        "resref": resref,
        "restype": restype,
        "winner_key": winner_key,
        "class": manifest_resource.get("class"),
        "recipe_route": manifest_resource.get("recipe", {}).get("route"),
        "source_id": source_id,
        "source_kind": source_kind or None,
        "source_path": source_path,
        "physical_path": index_resource.get("physical_path"),
        "relative_path": index_resource.get("relative_path"),
        "priority": index_resource.get("priority"),
        "is_container_member": bool(index_resource.get("is_container_member", False)),
        "backend_family": _backend_family(source_kind),
        "stage_state": stage_state,
    }


def _new_source_bucket(
    bucket_key: str,
    staged: dict[str, Any],
    source_record: dict[str, Any] | None,
) -> dict[str, Any]:
    if source_record is not None:
        backend_family = _backend_family(str(source_record.get("kind", "")).lower())
        source_id = source_record.get("id")
        source_kind = str(source_record.get("kind", "")).lower() or None
        source_path = source_record.get("path")
        source_exists = bool(source_record.get("exists", False))
        priority = source_record.get("priority")
    else:
        backend_family = staged["backend_family"]
        source_id = staged["source_id"]
        source_kind = staged["source_kind"]
        source_path = staged["source_path"]
        source_exists = False
        priority = staged["priority"]

    return {
        "bucket_key": bucket_key,
        "source_id": source_id,
        "source_kind": source_kind,
        "source_path": source_path,
        "priority": priority,
        "source_exists": source_exists,
        "backend_family": backend_family,
        "enumeration_state": staged["stage_state"],
        "resources": [],
    }


def _merge_state(current: str, new: str) -> str:
    priority = {
        MISSING_INDEX_ENTRY: 3,
        MISSING_SOURCE: 2,
        NEEDS_CONTAINER_BACKEND: 1,
        READY: 0,
    }
    return current if priority[current] >= priority[new] else new


def _backend_family(source_kind: str) -> str:
    if source_kind in CONTAINER_SOURCE_KINDS:
        return "container"
    if source_kind == "loose":
        return "filesystem"
    if source_kind:
        return "unknown"
    return "unknown"
