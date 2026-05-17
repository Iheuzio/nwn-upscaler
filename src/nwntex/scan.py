from __future__ import annotations

from pathlib import Path
from typing import Any

from .backends.erf import enumerate_erf_resources
from .backends.key import enumerate_key_resources
from .backends.manifest import load_backend_resources
from .config import source_root
from .model import CONTAINER_EXTENSIONS, Resource, resref_for, restype_for, sha1_file
from .refgraph import build_ref_graph, enrich_resources_with_refs


def scan_project(project: dict[str, Any], *, backend_manifest_paths: list[Path] | None = None, parse_refs: bool = False) -> dict[str, Any]:
    resources: list[Resource] = []
    source_records: list[dict[str, Any]] = []
    allowed = {ext.lower() for ext in project.get("resource_extensions", [])}

    for source in project.get("sources", []):
        root = source_root(project, source)
        source_records.append(_source_record(source, root))
        if _has_glob(root):
            resources.extend(_scan_glob(root, source, allowed))
            continue
        if not root.exists():
            continue
        if source.get("kind") == "loose":
            resources.extend(_scan_loose(root, source, allowed))
        elif root.is_file() and root.suffix.lower() in CONTAINER_EXTENSIONS:
            resources.append(_container_placeholder(root, source))
            if source.get("kind") == "key" and project.get("native_key_scan", False):
                resources.extend(enumerate_key_resources(root, source, allowed_extensions=allowed))
            elif source.get("kind") == "erf" or root.suffix.lower() in {".erf", ".hak"}:
                resources.extend(enumerate_erf_resources(root, source, allowed_extensions=allowed))

    manifests = [Path(path) for path in project.get("backend_manifests", [])]
    manifests.extend(backend_manifest_paths or [])
    existing_manifests = _dedupe_existing_paths(manifests)
    resources.extend(
        load_backend_resources(
            existing_manifests,
            source_records=source_records,
            allowed_extensions=allowed,
        )
    )

    winners = resolve_winners(resources)
    winner_list = [_resource_record(resource, winners) for resource in resources if winners.get(resource.winner_key) == resource]
    
    ref_graph = build_ref_graph(winner_list, parse_refs=parse_refs) if parse_refs else None
    if ref_graph:
        winner_list = enrich_resources_with_refs(winner_list, ref_graph)
    
    return {
        "schema": 1,
        "project": project.get("project", "nwn_texture_overhaul"),
        "sources": source_records,
        "resources": winner_list,
        "reference_graph": ref_graph.to_dict() if ref_graph else {},
        "summary": _summary(resources, winners, backend_manifest_count=len(existing_manifests)),
    }


def resolve_winners(resources: list[Resource]) -> dict[str, Resource]:
    winners: dict[str, Resource] = {}
    for resource in sorted(resources, key=lambda item: (item.priority, item.source_id, item.relative_path)):
        current = winners.get(resource.winner_key)
        if current is None or resource.priority >= current.priority:
            winners[resource.winner_key] = resource
    return winners


def _scan_loose(root: Path, source: dict[str, Any], allowed: set[str]) -> list[Resource]:
    resources: list[Resource] = []
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        if allowed and path.suffix.lower() not in allowed:
            continue
        resources.append(
            Resource(
                resref=resref_for(path),
                restype=restype_for(path),
                source_id=source["id"],
                source_kind=source["kind"],
                physical_path=str(path),
                relative_path=path.relative_to(root).as_posix(),
                priority=int(source.get("priority", 0)),
                size_bytes=path.stat().st_size,
                sha1=sha1_file(path),
            )
        )
    return resources


def _scan_glob(pattern: Path, source: dict[str, Any], allowed: set[str]) -> list[Resource]:
    parent = pattern.parent
    if not parent.exists():
        return []
    resources: list[Resource] = []
    for path in sorted(parent.glob(pattern.name)):
        if not path.is_file():
            continue
        if allowed and path.suffix.lower() not in allowed:
            continue
        resources.append(_container_placeholder(path, source))
    return resources


def _container_placeholder(path: Path, source: dict[str, Any]) -> Resource:
    return Resource(
        resref=resref_for(path),
        restype=restype_for(path),
        source_id=source["id"],
        source_kind=source["kind"],
        physical_path=str(path),
        relative_path=path.name,
        priority=int(source.get("priority", 0)),
        size_bytes=path.stat().st_size,
        sha1=sha1_file(path),
        is_container_member=False,
    )


def _has_glob(path: Path) -> bool:
    return any(token in str(path) for token in ("*", "?", "["))


def _dedupe_existing_paths(paths: list[Path]) -> list[Path]:
    seen: set[Path] = set()
    existing: list[Path] = []
    for path in paths:
        if not path.exists():
            continue
        resolved = path.resolve()
        if resolved in seen:
            continue
        seen.add(resolved)
        existing.append(path)
    return existing


def _source_record(source: dict[str, Any], root: Path) -> dict[str, Any]:
    exists = root.exists()
    if _has_glob(root):
        exists = root.parent.exists() and any(root.parent.glob(root.name))
    return {
        "id": source["id"],
        "kind": source["kind"],
        "path": str(root),
        "priority": int(source.get("priority", 0)),
        "exists": exists,
    }


def _resource_record(resource: Resource, winners: dict[str, Resource]) -> dict[str, Any]:
    winner = winners.get(resource.winner_key)
    record = {
        "resref": resource.resref,
        "restype": resource.restype,
        "source_id": resource.source_id,
        "source_kind": resource.source_kind,
        "physical_path": resource.physical_path,
        "relative_path": resource.relative_path,
        "priority": resource.priority,
        "size_bytes": resource.size_bytes,
        "sha1": resource.sha1,
        "winner_key": resource.winner_key,
        "is_runtime_winner": winner == resource,
        "is_container_member": resource.is_container_member,
    }
    if resource.container_path is not None:
        record["container_path"] = resource.container_path
    if resource.container_index is not None:
        record["container_index"] = resource.container_index
    if resource.resource_index is not None:
        record["resource_index"] = resource.resource_index
    if resource.resource_id is not None:
        record["resource_id"] = resource.resource_id
    return record


def _summary(resources: list[Resource], winners: dict[str, Resource], *, backend_manifest_count: int = 0) -> dict[str, Any]:
    collisions: dict[str, int] = {}
    for resource in resources:
        collisions[resource.winner_key] = collisions.get(resource.winner_key, 0) + 1
    return {
        "resource_count": len(resources),
        "winner_count": len(winners),
        "collision_count": sum(1 for count in collisions.values() if count > 1),
        "container_count": sum(1 for item in resources if item.restype in {"erf", "hak", "bif", "key"}),
        "container_member_count": sum(1 for item in resources if item.is_container_member),
        "backend_manifest_count": backend_manifest_count,
        "native_key_member_count": sum(1 for item in resources if item.is_container_member and item.source_kind == "key"),
    }
