"""Validation gallery module for QA review.

Generates HTML galleries comparing source textures with processed outputs
for manual review and approval.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any


def build_gallery(
    manifest: dict[str, Any],
    index: dict[str, Any],
    source_root: Path,
    processed_root: Path,
    output_path: Path,
    *,
    include_diff: bool = False,
    max_width: int = 1024,
) -> dict[str, Any]:
    """Build a validation gallery for manual review.

    Args:
        manifest: Processing manifest with resources
        index: Source index with artifact paths
        source_root: Root directory for source files
        processed_root: Root directory for processed files
        output_path: Output HTML file path
        include_diff: Whether to generate difference images
        max_width: Maximum image width for display

    Returns:
        Gallery metadata dict
    """
    resources = manifest.get("resources", [])
    gallery_items: list[dict[str, Any]] = []

    for resource in resources:
        item = _build_gallery_item(resource, source_root, processed_root, max_width)
        if item:
            gallery_items.append(item)

    html_content = _render_gallery_html(gallery_items, include_diff)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(html_content, encoding="utf-8")

    return {
        "output_path": str(output_path),
        "item_count": len(gallery_items),
        "generated_at": _timestamp(),
    }


def _build_gallery_item(
    resource: dict[str, Any],
    source_root: Path,
    processed_root: Path,
    max_width: int,
) -> dict[str, Any] | None:
    """Build a gallery item for a single resource."""
    resref = resource.get("resref", "")
    restype = resource.get("restype", "")
    class_name = resource.get("class", "")
    qa_state = resource.get("qa", {})

    source_path = source_root / f"{resref}.{restype}"
    diffuse_path = processed_root / f"{resref}_refined.png"

    if not source_path.exists() and not diffuse_path.exists():
        return None

    item_id = hashlib.md5(f"{resref}_{restype}".encode()).hexdigest()[:8]

    return {
        "id": item_id,
        "resref": resref,
        "restype": restype,
        "class": class_name,
        "qa_state": qa_state.get("state", "pending"),
        "source_exists": source_path.exists(),
        "diffuse_exists": diffuse_path.exists(),
        "source_path": str(source_path) if source_path.exists() else None,
        "diffuse_path": str(diffuse_path) if diffuse_path.exists() else None,
        "outputs": resource.get("outputs", {}),
    }


def _render_gallery_html(items: list[dict[str, Any]], include_diff: bool) -> str:
    """Render gallery as HTML."""
    rows = []
    for item in items:
        row = _render_gallery_row(item, include_diff)
        rows.append(row)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>NWN Texture Overhaul - Validation Gallery</title>
    <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; margin: 0; padding: 20px; background: #1a1a1a; color: #e0e0e0; }}
        h1 {{ color: #4a90d9; border-bottom: 1px solid #4a90d9; padding-bottom: 10px; }}
        .item {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 20px; margin-bottom: 30px; padding: 15px; background: #252525; border-radius: 8px; }}
        .image-container {{ text-align: center; }}
        .image-container img {{ max-width: 100%; height: auto; border: 1px solid #444; border-radius: 4px; }}
        .label {{ font-size: 12px; color: #888; margin-bottom: 5px; text-transform: uppercase; }}
        .metadata {{ font-size: 13px; color: #666; }}
        .resref {{ font-weight: bold; color: #4a90d9; }}
        .state-pending {{ color: #ffa500; }}
        .state-approved {{ color: #00ff00; }}
        .state-rejected {{ color: #ff0000; }}
    </style>
</head>
<body>
    <h1>Validation Gallery</h1>
    {''.join(rows)}
</body>
</html>"""


def _render_gallery_row(item: dict[str, Any], include_diff: bool) -> str:
    """Render a single gallery row."""
    resref = item["resref"]
    state_class = f"state-{item['qa_state']}"

    images = ""
    if item["source_exists"] and item["diffuse_exists"]:
        images = f"""
            <div class="image-container">
                <div class="label">Source</div>
                <img src="{item['source_path']}" alt="Source {resref}">
            </div>
            <div class="image-container">
                <div class="label">Processed (Diffuse)</div>
                <img src="{item['diffuse_path']}" alt="Processed {resref}">
            </div>
        """
    elif item["source_exists"]:
        images = f"""
            <div class="image-container">
                <div class="label">Source</div>
                <img src="{item['source_path']}" alt="Source {resref}">
            </div>
        """
    elif item["diffuse_exists"]:
        images = f"""
            <div class="image-container">
                <div class="label">Processed (Diffuse)</div>
                <img src="{item['diffuse_path']}" alt="Processed {resref}">
            </div>
        """

    return f"""
        <div class="item">
            <div>
                <div class="resref">{resref}</div>
                <div class="metadata">Type: {item['restype']} | Class: {item['class']}</div>
                <div class="metadata {state_class}">State: {item['qa_state']}</div>
            </div>
            {images}
        </div>
    """


def _timestamp() -> str:
    """Return ISO timestamp."""
    from datetime import datetime, timezone

    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def update_qa_state(
    manifest: dict[str, Any],
    resref: str,
    state: str,
    *,
    reviewer: str | None = None,
    notes: str | None = None,
) -> dict[str, Any]:
    """Update QA state for a resource in the manifest."""
    for resource in manifest.get("resources", []):
        if resource.get("resref", "").lower() == resref.lower():
            resource["qa"]["state"] = state
            if reviewer:
                resource["qa"]["reviewer"] = reviewer
            if notes:
                resource["qa"]["notes"] = notes
            return resource
    return {}