from __future__ import annotations

import time
from collections import OrderedDict
from pathlib import Path
from typing import Any, Optional

from nwntex.config import load_json


class LRUCache:
    def __init__(self, max_size: int = 1000):
        self.max_size = max_size
        self._cache: OrderedDict[str, tuple[Any, float]] = OrderedDict()

    def get(self, key: str, ttl: float = 300) -> Optional[Any]:
        if key not in self._cache:
            return None
        value, timestamp = self._cache[key]
        if time.time() - timestamp > ttl:
            del self._cache[key]
            return None
        self._cache.move_to_end(key)
        return value

    def set(self, key: str, value: Any) -> None:
        self._cache[key] = (value, time.time())
        self._cache.move_to_end(key)
        while len(self._cache) > self.max_size:
            self._cache.popitem(last=False)

    def clear(self) -> None:
        self._cache.clear()

    def __contains__(self, key: str) -> bool:
        return key in self._cache


class FolderTreeCache:
    def __init__(self, ttl: float = 300, max_size: int = 100):
        self._cache = LRUCache(max_size=max_size)
        self._ttl = ttl

    def get(self, index_path: Path, page: int = 1, page_size: int = 100) -> Optional[dict[str, Any]]:
        key = f"folder_tree:{index_path}:{page}:{page_size}"
        return self._cache.get(key, ttl=self._ttl)

    def set(self, index_path: Path, page: int, page_size: int, data: dict[str, Any]) -> None:
        key = f"folder_tree:{index_path}:{page}:{page_size}"
        self._cache.set(key, data)

    def invalidate(self, index_path: Path) -> None:
        keys_to_remove = [k for k in self._cache._cache if k.startswith(f"folder_tree:{index_path}")]
        for k in keys_to_remove:
            del self._cache._cache[k]


class ResourceIndexCache:
    def __init__(self, ttl: float = 300, max_size: int = 50):
        self._cache = LRUCache(max_size=max_size)
        self._ttl = ttl

    def get(self, index_path: Path) -> Optional[dict[str, Any]]:
        return self._cache.get(str(index_path), ttl=self._ttl)

    def set(self, index_path: Path, data: dict[str, Any]) -> None:
        self._cache.set(str(index_path), data)


folder_tree_cache = FolderTreeCache()
resource_index_cache = ResourceIndexCache()


def build_folder_tree_cached(index_path: Path, page: int = 1, page_size: int = 100) -> dict[str, Any]:
    cached = folder_tree_cache.get(index_path, page, page_size)
    if cached is not None:
        return cached

    try:
        index = load_json(index_path)
    except Exception:
        return {"folders": [], "resources": [], "pagination": {"page": 1, "page_size": page_size, "total": 0}}

    resources = index.get("resources", [])
    folders = set()
    for r in resources:
        path = r.get("relative_path", r.get("resref", ""))
        parts = path.split("/")
        for i in range(1, len(parts)):
            folders.add("/".join(parts[:i]))

    start = (page - 1) * page_size
    end = start + page_size
    paginated_resources = resources[start:end]
    paginated_folders = sorted(folders)[start:end]

    result = {
        "folders": sorted(folders),
        "resources": paginated_resources,
        "pagination": {
            "page": page,
            "page_size": page_size,
            "total": len(resources),
            "total_pages": (len(resources) + page_size - 1) // page_size,
        },
    }

    folder_tree_cache.set(index_path, page, page_size, result)
    return result


def build_resource_index_cached(index_path: Path) -> dict[str, Any]:
    cached = resource_index_cache.get(index_path)
    if cached is not None:
        return cached

    try:
        index = load_json(index_path)
    except Exception:
        return {"resources": [], "by_resref": {}, "by_folder": {}}

    resources = index.get("resources", [])
    by_resref = {r.get("resref", "").lower(): r for r in resources}
    by_folder: dict[str, list[str]] = {}
    for r in resources:
        path = r.get("relative_path", r.get("resref", ""))
        folder = "/".join(path.split("/")[:-1]) if "/" in path else ""
        if folder not in by_folder:
            by_folder[folder] = []
        by_folder[folder].append(r.get("resref", ""))

    result = {
        "resources": resources,
        "by_resref": by_resref,
        "by_folder": by_folder,
    }

    resource_index_cache.set(index_path, result)
    return result