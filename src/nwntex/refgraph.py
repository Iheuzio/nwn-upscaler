from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .parsers import (
    get_bitmap_references,
    get_tint_channels,
    get_texture_references,
)


@dataclass
class RefNode:
    resref: str
    restype: str
    physical_path: str
    references: list[dict[str, Any]] = field(default_factory=list)
    referenced_by: list[str] = field(default_factory=list)


@dataclass
class RefGraph:
    nodes: dict[str, RefNode] = field(default_factory=dict)
    edges: list[dict[str, Any]] = field(default_factory=list)

    def add_node(self, node: RefNode) -> None:
        self.nodes[node.resref] = node

    def add_edge(self, source: str, target: str, edge_type: str, data: dict[str, Any] | None = None) -> None:
        self.edges.append({
            "source": source,
            "target": target,
            "type": edge_type,
            "data": data or {},
        })

    def get_references(self, resref: str) -> list[dict[str, Any]]:
        node = self.nodes.get(resref)
        return node.references if node else []

    def get_dependents(self, resref: str) -> list[str]:
        node = self.nodes.get(resref)
        return node.referenced_by if node else []

    def find_upstream(self, resref: str, restype_filter: str | None = None) -> list[str]:
        results: list[str] = []
        visited: set[str] = set()
        stack = [resref]
        while stack:
            current = stack.pop()
            if current in visited:
                continue
            visited.add(current)
            node = self.nodes.get(current)
            if node:
                for ref in node.references:
                    target = ref.get("resref", "")
                    if restype_filter and ref.get("restype") != restype_filter:
                        continue
                    results.append(target)
                    stack.append(target)
        return results

    def to_dict(self) -> dict[str, Any]:
        return {
            "nodes": {k: {"resref": v.resref, "restype": v.restype, "references": v.references} for k, v in self.nodes.items()},
            "edges": self.edges,
        }


def build_ref_graph(resources: list[dict[str, Any]], parse_refs: bool = True) -> RefGraph:
    graph = RefGraph()
    resource_map: dict[str, dict[str, Any]] = {}
    for resource in resources:
        if not resource.get("is_runtime_winner"):
            continue
        resref = resource.get("resref", "")
        restype = resource.get("restype", "")
        physical_path = resource.get("physical_path", "")
        node = RefNode(resref=resref, restype=restype, physical_path=physical_path)
        graph.add_node(node)
        resource_map[resref] = resource
    if parse_refs:
        for resref, resource in resource_map.items():
            physical_path = resource.get("physical_path", "")
            restype = resource.get("restype", "")
            if not Path(physical_path).exists():
                continue
            if restype in {"mdl", "mdlx"}:
                _parse_mdl_refs(Path(physical_path), graph, resref)
            elif restype == "mtr":
                _parse_mtr_refs(Path(physical_path), graph, resref)
            elif restype == "txi":
                _parse_txi_refs(Path(physical_path), graph, resref)
            elif restype == "plt":
                _parse_plt_refs(Path(physical_path), graph, resref)
    return graph


def _parse_mdl_refs(path: Path, graph: RefGraph, resref: str) -> None:
    try:
        content = path.read_bytes()
        refs = get_bitmap_references(content)
        for ref in refs:
            graph.add_edge(resref, ref["resref"], "bitmap", {"slot": ref.get("slot")})
            node = graph.nodes.get(resref)
            if node:
                node.references.append({"resref": ref["resref"], "type": "bitmap", "slot": ref.get("slot")})
    except Exception:
        pass


def _parse_mtr_refs(path: Path, graph: RefGraph, resref: str) -> None:
    try:
        content = path.read_text(encoding="utf-8", errors="ignore")
        refs = get_texture_references(content)
        for ref in refs:
            graph.add_edge(resref, ref["resref"], "texture", {"slot": ref.get("slot")})
            node = graph.nodes.get(resref)
            if node:
                node.references.append({"resref": ref["resref"], "type": "texture", "slot": ref.get("slot")})
    except Exception:
        pass


def _parse_txi_refs(path: Path, graph: RefGraph, resref: str) -> None:
    try:
        content = path.read_text(encoding="utf-8", errors="ignore")
        refs = []
        node = graph.nodes.get(resref)
        if node:
            node.references.extend(refs)
    except Exception:
        pass


def _parse_plt_refs(path: Path, graph: RefGraph, resref: str) -> None:
    try:
        content = path.read_text(encoding="utf-8", errors="ignore")
        refs = get_tint_channels(content)
        node = graph.nodes.get(resref)
        if node:
            for ref in refs:
                node.references.append({"resref": str(ref.get("index")), "type": "tint_layer", "channel": ref.get("channel")})
    except Exception:
        pass


def enrich_resources_with_refs(resources: list[dict[str, Any]], graph: RefGraph) -> list[dict[str, Any]]:
    enriched = []
    for resource in resources:
        if not resource.get("is_runtime_winner"):
            continue
        resref = resource.get("resref", "")
        node = graph.nodes.get(resref)
        if node:
            resource = dict(resource)
            resource["references"] = node.references
            resource["referenced_by"] = graph.get_dependents(resref)
        enriched.append(resource)
    return enriched