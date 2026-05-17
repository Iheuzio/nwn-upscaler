from __future__ import annotations

import hashlib
from datetime import datetime, timezone
from typing import Any

TEXTURE_RESTYPES = {"dds", "tga", "plt"}
METADATA_RESTYPES = {"mtr", "txi"}
MODEL_RESTYPES = {"mdl", "mdlx"}


def classify_index(index: dict[str, Any], taxonomy: dict[str, Any]) -> dict[str, Any]:
    resources: list[dict[str, Any]] = []
    ref_graph = index.get("reference_graph", {})
    for resource in index.get("resources", []):
        if not resource.get("is_runtime_winner"):
            continue
        if resource.get("restype") not in TEXTURE_RESTYPES | METADATA_RESTYPES | MODEL_RESTYPES:
            continue
        if not _is_valid_manifest_resref(str(resource.get("resref", ""))):
            continue
        class_name, class_rule = classify_resource(resource, taxonomy, ref_graph)
        resources.append(_manifest_resource(resource, class_name, class_rule))

    return {
        "schema": 1,
        "project": index.get("project", "nwn_texture_overhaul"),
        "build_id": datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"),
        "defaults": {
            "target_res_default": 1024,
            "target_res_hero": 2048,
            "diffuse_format": "dds",
            "mipmaps": True,
            "review_threshold": 0.82,
        },
        "resources": resources,
    }


def classify_resource(resource: dict[str, Any], taxonomy: dict[str, Any], ref_graph: dict[str, Any] | None = None) -> tuple[str, dict[str, Any]]:
    restype = f".{resource['restype'].lower()}"
    resref = resource["resref"].lower()
    for name, rule in taxonomy.get("classes", {}).items():
        extensions = {item.lower() for item in rule.get("extensions", [])}
        if extensions and restype not in extensions:
            continue
        if not _matches_name_rule(resref, rule):
            continue
        return name, rule

    if ref_graph and resource.get("restype") in MODEL_RESTYPES:
        refs = ref_graph.get("nodes", {}).get(resref, {}).get("references", [])
        for ref in refs:
            if ref.get("type") == "texture":
                return "model_texture_reference", {"automation": "review"}
    
    default_name = taxonomy.get("default_class", "review_unknown")
    return default_name, {"automation": "review", "map_policy": {}}


def _matches_name_rule(resref: str, rule: dict[str, Any]) -> bool:
    contains = [item.lower() for item in rule.get("name_contains", [])]
    prefixes = [item.lower() for item in rule.get("name_prefixes", [])]
    suffixes = [item.lower() for item in rule.get("name_suffixes", [])]
    checks: list[bool] = []

    if contains:
        checks.append(any(token in resref for token in contains))
    if prefixes:
        checks.append(any(resref.startswith(token) for token in prefixes))
    if suffixes:
        checks.append(any(resref.endswith(token) for token in suffixes))
    if not checks:
        return True
    if rule.get("match") == "any":
        return any(checks)
    return all(checks)


def _manifest_resource(resource: dict[str, Any], class_name: str, class_rule: dict[str, Any]) -> dict[str, Any]:
    route = class_rule.get("automation", "review")
    restype = resource["restype"].lower()
    resref = resource["resref"].lower()
    outputs = _outputs_for(resref, restype, class_name, class_rule)
    return {
        "resref": resref,
        "restype": restype,
        "source": {
            "winner_from": resource["source_id"],
            "physical_path": resource["physical_path"],
            "sha1": resource.get("sha1"),
        },
        "class": class_name,
        "recipe": {
            "route": route,
            "upscale_engine": "flux2_klein_base" if route == "auto" else "manual_or_review",
            "prompt_profile": "nwn_creature_texture",
            "alpha_policy": "preserve_external",
            "map_policy": class_rule.get("map_policy", {}),
            "compression": _compression_for(class_name),
        },
        "outputs": outputs,
        "qa": {
            "state": "pending" if route != "manual_special" else "manual_special",
            "gallery_scene": None,
            "reviewer": None,
        },
    }


def _outputs_for(resref: str, restype: str, class_name: str, class_rule: dict[str, Any]) -> dict[str, str]:
    if restype not in TEXTURE_RESTYPES:
        return {}
    if class_name == "plt_tintable":
        return {}
    outputs = {"diffuse": f"{resref}.dds"}
    map_policy = class_rule.get("map_policy", {})
    suffixes = {"normal": "_n", "roughness": "_r", "specular": "_s", "height": "_h", "illumination": "_i"}
    for map_name, policy in map_policy.items():
        if policy in {"auto", "conservative"}:
            outputs[map_name] = f"{_aux_resref(resref, suffixes[map_name])}.dds"
    return outputs


def _aux_resref(resref: str, suffix: str) -> str:
    digest = hashlib.sha1(resref.encode("utf-8")).hexdigest()[:10]
    prefix_len = 16 - len(suffix) - len(digest)
    return f"{resref[:prefix_len]}{digest}{suffix}"


def _is_valid_manifest_resref(resref: str) -> bool:
    if not resref or len(resref) > 16:
        return False
    return not any(char in resref for char in {" ", "\\", "/", ":"})


def _compression_for(class_name: str) -> dict[str, str]:
    if class_name == "fixed_alpha_cutout":
        return {"diffuse": "bc3"}
    if class_name in {"fixed_translucent", "vfx_or_procedural", "material_metadata", "existing_material_stack"}:
        return {"diffuse": "bc3"}
    if class_name == "eye_emissive":
        return {"diffuse": "bc1", "illumination": "bc3"}
    return {
        "diffuse": "bc1",
        "normal": "bc5",
        "roughness": "bc4",
        "specular": "bc4",
        "height": "bc4",
        "illumination": "bc3",
    }
