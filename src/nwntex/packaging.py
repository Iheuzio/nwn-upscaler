from __future__ import annotations

from typing import Any


def build_pack_plan(manifest: dict[str, Any], project: dict[str, Any]) -> dict[str, Any]:
    order = project.get("packaging", {}).get("hak_order", ["mx_idx.hak", "mx_mtr.hak", "mx_mon_a.hak"])
    packages = [{"name": name, "estimated_size_bytes": 0, "resources": []} for name in order]
    package_by_name = {package["name"]: package for package in packages}

    for resource in manifest.get("resources", []):
        target = _target_package(resource, order)
        package = package_by_name[target]
        package["resources"].append(resource["resref"])

    return {
        "schema": 1,
        "project": manifest.get("project"),
        "hak_load_order_top_to_bottom": order,
        "userpatch_order_low_to_high": list(reversed(order)),
        "packages": packages,
    }


def _target_package(resource: dict[str, Any], order: list[str]) -> str:
    if resource.get("restype") in {"mtr", "txi"} and "mx_mtr.hak" in order:
        return "mx_mtr.hak"
    if resource.get("class") == "plt_tintable" and "mx_qa.hak" in order:
        return "mx_qa.hak"
    for candidate in ("mx_mon_a.hak", "mx_idx.hak", order[0]):
        if candidate in order:
            return candidate
    return order[0]
