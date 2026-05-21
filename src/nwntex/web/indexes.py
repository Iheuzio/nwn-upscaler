from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional

from nwntex.config import load_json


@dataclass
class TrieNode:
    children: dict[str, "TrieNode"] = field(default_factory=dict)
    resources: list[str] = field(default_factory=list)
    is_end: bool = False


class PrefixIndex:
    def __init__(self):
        self._root = TrieNode()
        self._resref_to_resources: dict[str, dict[str, Any]] = {}

    def build(self, resources: list[dict[str, Any]]) -> None:
        self._root = TrieNode()
        self._resref_to_resources = {}
        for r in resources:
            resref = r.get("resref", "")
            if not resref:
                continue
            self._resref_to_resources[resref.lower()] = r
            self._insert(resref.lower())

    def _insert(self, resref: str) -> None:
        node = self._root
        for char in resref:
            if char not in node.children:
                node.children[char] = TrieNode()
            node = node.children[char]
            node.resources.append(resref)
            node.is_end = True

    def search_prefix(self, prefix: str) -> list[str]:
        prefix = prefix.lower()
        node = self._root
        for char in prefix:
            if char not in node.children:
                return []
            node = node.children[char]
        return node.resources

    def get_resource(self, resref: str) -> Optional[dict[str, Any]]:
        return self._resref_to_resources.get(resref.lower())


class InvertedIndex:
    def __init__(self):
        self._index: dict[str, list[str]] = {}
        self._resref_to_resources: dict[str, dict[str, Any]] = {}
        self._prefix_index = PrefixIndex()

    def build(self, resources: list[dict[str, Any]]) -> None:
        self._index = {}
        self._resref_to_resources = {}
        for r in resources:
            resref = r.get("resref", "")
            if not resref:
                continue
            resref_lower = resref.lower()
            self._resref_to_resources[resref_lower] = r
            self._index[resref_lower] = [resref_lower]
            path = r.get("relative_path", "")
            if path:
                path_lower = path.lower()
                self._index[path_lower] = [resref_lower]
            restype = r.get("restype", "")
            if restype:
                restype_lower = restype.lower()
                if restype_lower not in self._index:
                    self._index[restype_lower] = []
                self._index[restype_lower].append(resref_lower)
        self._prefix_index.build(resources)

    def search(self, query: str) -> list[str]:
        query = query.lower()
        if query in self._index:
            return self._index[query]
        return self._prefix_index.search_prefix(query)

    def get_resource(self, resref: str) -> Optional[dict[str, Any]]:
        return self._resref_to_resources.get(resref.lower())

    def prefix_search(self, prefix: str) -> list[dict[str, Any]]:
        resrefs = self._prefix_index.search_prefix(prefix)
        return [self._resref_to_resources[r] for r in resrefs if r in self._resref_to_resources]


class SearchIndex:
    def __init__(self, index_path: Path | None = None):
        self._index_path = index_path
        self._inverted = InvertedIndex()
        self._resource_count = 0

    def build(self, resources: list[dict[str, Any]]) -> None:
        self._inverted.build(resources)
        self._resource_count = len(resources)

    def build_from_file(self, index_path: Path) -> bool:
        try:
            index = load_json(index_path)
            resources = index.get("resources", [])
            self.build(resources)
            return True
        except Exception:
            return False

    def search(self, query: str) -> list[dict[str, Any]]:
        resrefs = self._inverted.search(query)
        return [r for r in (self._inverted.get_resource(r) for r in resrefs) if r]

    def prefix_search(self, prefix: str) -> list[dict[str, Any]]:
        return self._inverted.prefix_search(prefix)

    def get_resource(self, resref: str) -> Optional[dict[str, Any]]:
        return self._inverted.get_resource(resref)

    @property
    def count(self) -> int:
        return self._resource_count