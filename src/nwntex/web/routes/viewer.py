from __future__ import annotations

import base64
import io
import math
from pathlib import Path
from typing import Any, Optional

from flask import Blueprint, jsonify, render_template, request, send_file

from nwntex.config import load_json
from nwntex.web.cache import folder_tree_cache, resource_index_cache
from nwntex.web.indexes import SearchIndex

viewer_bp = Blueprint("viewer", __name__, url_prefix="/viewer")

search_index = SearchIndex()
_index_cache: dict[str, Any] = {}

RESOURCE_TYPE_MAP = {
    "model": ["mdl", "mdb", "mdx"],
    "texture": ["dds", "tga", "bmp", "png", "plt", "pls"],
    "audio": ["wav", "ogg", "mp3"],
    "palette": ["plt", "pls"],
    "tileset": ["set", "txi"],
    "script": ["nss", "ncs"],
}

TYPE_ICONS = {
    "model": "📐",
    "texture": "🖼️",
    "audio": "🔊",
    "palette": "🎨",
    "tileset": "🧱",
    "script": "📜",
    "unknown": "❓",
}


@viewer_bp.route("/")
def viewer_page():
    return render_template("viewer/viewer.html")


@viewer_bp.route("/explorer")
def explorer_page():
    return render_template("viewer/explorer.html")


@viewer_bp.route("/resource/<resref>")
def resource_view(resref: str):
    return render_template("viewer/resource_view.html", resref=resref)


@viewer_bp.route("/api/sources", methods=["GET", "POST"])
def api_sources():
    config = request.get_json(silent=True) or {}
    if not config:
        config = request.args.to_dict()
    index_path = Path(config.get("index", "build/index.json"))
    source_root = Path(config.get("source_root", "work/source"))
    processed_root = Path(config.get("processed_root", "work/processed"))

    try:
        index = load_json(index_path)
    except Exception:
        return jsonify({"sources": [], "error": "Index not found"}), 404

    resources = index.get("resources", [])
    sources: dict[str, dict[str, Any]] = {}

    for r in resources:
        source_id = r.get("source_id", "unknown")
        if source_id not in sources:
            sources[source_id] = {
                "id": source_id,
                "name": _format_source_name(r),
                "kind": r.get("source_kind", "unknown"),
                "path": r.get("physical_path", ""),
                "count": 0,
                "types": {},
            }
        sources[source_id]["count"] += 1
        restype = r.get("restype", "unknown").lower()
        sources[source_id]["types"][restype] = sources[source_id]["types"].get(restype, 0) + 1

    return jsonify({"sources": list(sources.values())})


def _format_source_name(resource: dict[str, Any]) -> str:
    source_id = resource.get("source_id", "unknown")
    source_kind = resource.get("source_kind", "unknown")
    physical_path = resource.get("physical_path", "")
    path = Path(physical_path)

    if source_kind == "key":
        return source_id.replace("_key", "").upper()
    elif source_kind == "bif":
        return path.name.upper()
    elif source_kind in ("erf", "hak"):
        return path.stem.upper()
    elif source_kind == "override":
        return "Override"
    elif source_kind == "loose":
        return "Loose Files"
    return source_id


@viewer_bp.route("/api/source/<source_id>/browse", methods=["GET", "POST"])
def api_source_browse(source_id: str):
    config = request.get_json(silent=True) or {}
    if not config:
        config = request.args.to_dict()
    index_path = Path(config.get("index", "build/index.json"))
    page = int(request.args.get("page", 1))
    page_size = int(request.args.get("page_size", 100))
    restype = request.args.get("type", "").lower()

    try:
        index = load_json(index_path)
    except Exception:
        return jsonify({"resources": [], "pagination": {"page": 1, "page_size": page_size, "total": 0}})

    resources = index.get("resources", [])
    filtered = [r for r in resources if r.get("source_id") == source_id]
    if restype:
        filtered = [r for r in filtered if r.get("restype", "").lower() == restype]

    total = len(filtered)
    start = (page - 1) * page_size
    end = start + page_size
    paginated = filtered[start:end]

    return jsonify({
        "resources": paginated,
        "pagination": {
            "page": page,
            "page_size": page_size,
            "total": total,
            "total_pages": math.ceil(total / page_size) if total > 0 else 0,
        },
    })


@viewer_bp.route("/api/source/<source_id>/tree", methods=["GET", "POST"])
def api_source_tree(source_id: str):
    config = request.get_json(silent=True) or {}
    if not config:
        config = request.args.to_dict()
    index_path = Path(config.get("index", "build/index.json"))

    try:
        index = load_json(index_path)
    except Exception:
        return jsonify({"tree": {}})

    resources = index.get("resources", [])
    source_resources = [r for r in resources if r.get("source_id") == source_id]

    tree: dict[str, Any] = {}
    for r in source_resources:
        name = r.get("resref", "unknown")
        restype = r.get("restype", "unknown").lower()
        tree[name] = {
            "resref": name,
            "restype": restype,
            "size_bytes": r.get("size_bytes", 0),
        }

    return jsonify({"tree": tree})


@viewer_bp.route("/api/image/<resref>.<ext>", methods=["GET", "POST"])
def api_image(resref: str, ext: str):
    config = request.get_json(silent=True) or {}
    if not config:
        config = request.args.to_dict()
    source_root = Path(config.get("source_root", "work/source"))
    processed_root = Path(config.get("processed_root", "work/processed"))

    ext = ext.lower()
    if ext not in ("dds", "tga"):
        return jsonify({"error": "Unsupported image format"}), 400

    for path in [processed_root / f"{resref}.{ext}", source_root / f"{resref}.{ext}"]:
        if path.exists():
            data = path.read_bytes()
            if ext == "tga":
                return send_file(io.BytesIO(data), mimetype="image/tga")
            elif ext == "dds":
                png_data = _convert_dds_to_png(data)
                if png_data:
                    return send_file(io.BytesIO(png_data), mimetype="image/png")
                return jsonify({"error": "Failed to convert DDS"}), 500
    return jsonify({"error": "Image not found"}), 404


def _convert_dds_to_png(data: bytes) -> Optional[bytes]:
    try:
        from PIL import Image
        from nwntex.parsers.dds import parse_dds_header, DDSPixelFormat

        header = parse_dds_header(data)
        if not header:
            return None

        pf = header.pixel_format
        four_cc = pf.four_cc

        if four_cc in ("DXT1", "DXT3", "DXT5"):
            import dds_convert
            img = dds_convert.decompress_bc(data)
            buffer = io.BytesIO()
            img.save(buffer, format="PNG")
            return buffer.getvalue()
        elif four_cc in ("RGBA", "RGB "):
            offset = 128
            if four_cc == "RGBA":
                mode = "RGBA"
            else:
                mode = "RGB"
            expected_size = header.width * header.height * (4 if mode == "RGBA" else 3)
            if offset + expected_size <= len(data):
                img = Image.frombytes(mode, (header.width, header.height), data[offset:offset + expected_size])
                buffer = io.BytesIO()
                img.save(buffer, format="PNG")
                return buffer.getvalue()
    except Exception:
        pass
    return None


@viewer_bp.route("/api/audio/<resref>.<ext>", methods=["GET", "POST"])
def api_audio(resref: str, ext: str):
    config = request.get_json(silent=True) or {}
    if not config:
        config = request.args.to_dict()
    source_root = Path(config.get("source_root", "work/source"))
    processed_root = Path(config.get("processed_root", "work/processed"))

    ext = ext.lower()
    if ext not in ("wav", "ogg", "mp3"):
        return jsonify({"error": "Unsupported audio format"}), 400

    for path in [processed_root / f"{resref}.{ext}", source_root / f"{resref}.{ext}"]:
        if path.exists():
            return send_file(path, mimetype=f"audio/{ext}")
    return jsonify({"error": "Audio file not found"}), 404


@viewer_bp.route("/api/mdl/<resref>.mdl", methods=["GET", "POST"])
def api_mdl(resref: str):
    config = request.get_json(silent=True) or {}
    if not config:
        config = request.args.to_dict()
    source_root = Path(config.get("source_root", "work/source"))
    processed_root = Path(config.get("processed_root", "work/processed"))

    for path in [processed_root / f"{resref}.mdl", source_root / f"{resref}.mdl"]:
        if path.exists():
            data = path.read_bytes()
            from nwntex.parsers.mdl import parse_mdl
            parsed = parse_mdl(data)
            return jsonify({
                "resref": resref,
                "bitmaps": [{"slot": b.slot, "resref": b.resref, "mapping": b.mapping, "flags": b.flags} for b in parsed.bitmaps],
                "surfaces": parsed.surfaces,
                "vertices": parsed.vertices,
                "faces": [list(f) for f in parsed.faces],
                "uvs": parsed.uvs,
                "normals": parsed.normals,
                "raw_bytes": base64.b64encode(data).decode("ascii"),
            })
    return jsonify({"error": "MDL file not found"}), 404


@viewer_bp.route("/api/search", methods=["GET", "POST"])
def api_search():
    query = request.args.get("q", "")
    prefix = request.args.get("prefix", "")
    source_id = request.args.get("source", "")
    restype = request.args.get("type", "")
    limit = int(request.args.get("limit", 100))
    config = request.get_json(silent=True) or {}
    index_path = Path(config.get("index", "build/index.json"))

    if not query and not prefix:
        return jsonify({"results": [], "total": 0})

    try:
        if str(index_path) not in _index_cache:
            _index_cache[str(index_path)] = build_resource_index_cached(index_path)
        cached = _index_cache[str(index_path)]

        index = load_json(index_path)
        resources = index.get("resources", [])

        if not search_index._resource_count or search_index._index_path != index_path:
            search_index.build(resources)
            search_index._index_path = index_path

        if prefix:
            results = search_index.prefix_search(prefix)[:limit]
        else:
            results = search_index.search(query)[:limit]

        if source_id:
            results = [r for r in results if r.get("source_id") == source_id]
        if restype:
            results = [r for r in results if r.get("restype", "").lower() == restype]

        return jsonify({"results": results, "total": len(results)})
    except Exception as e:
        return jsonify({"results": [], "total": 0, "error": str(e)})


@viewer_bp.route("/api/resource/<resref>", methods=["GET", "POST"])
def api_resource(resref: str):
    config = request.get_json(silent=True) or {}
    index_path = Path(config.get("index", "build/index.json"))
    manifest_path = Path(config.get("manifest", "build/manifest.json"))
    source_root = Path(config.get("source_root", "work/source"))
    processed_root = Path(config.get("processed_root", "work/processed"))

    try:
        index = load_json(index_path)
    except Exception:
        return jsonify({"error": "Index not found"}), 404

    resources = {r.get("resref", "").lower(): r for r in index.get("resources", [])}
    resource = resources.get(resref.lower())
    if not resource:
        return jsonify({"error": "Resource not found"}), 404

    restype = resource.get("restype", "").lower()
    result: dict[str, Any] = {"resref": resref, "restype": restype, "data": {}}

    if restype == "dds":
        result["data"] = _get_dds_info(source_root, processed_root, resref)
    elif restype == "tga":
        result["data"] = _get_tga_info(source_root, processed_root, resref)
    elif restype == "mdl":
        result["data"] = _get_mdl_info(source_root, processed_root, resref)
    elif restype in ("wav", "ogg", "mp3"):
        result["data"] = {"audio_type": restype, "url": f"/viewer/api/audio/{resref}.{restype}"}
    elif restype == "plt":
        result["data"] = _get_plt_info(source_root, resref)

    if resource.get("references"):
        result["references"] = resource.get("references")
    else:
        result["references"] = _get_references(resource)

    return jsonify(result)


def _get_dds_info(source_root: Path, processed_root: Path, resref: str) -> dict[str, Any]:
    for path in [processed_root / f"{resref}.dds", source_root / f"{resref}.dds"]:
        if path.exists():
            data = path.read_bytes()
            from nwntex.parsers.dds import get_dds_info
            info = get_dds_info(data)
            if info:
                return {"format": info.format, "width": info.width, "height": info.height, "has_alpha": info.has_alpha}
    return {"error": "DDS file not found"}


def _get_tga_info(source_root: Path, processed_root: Path, resref: str) -> dict[str, Any]:
    for path in [processed_root / f"{resref}.tga", source_root / f"{resref}.tga"]:
        if path.exists():
            data = path.read_bytes()
            info = _parse_tga_header(data)
            if info:
                return info
    return {"error": "TGA file not found"}


def _parse_tga_header(data: bytes) -> dict[str, Any] | None:
    if len(data) < 18:
        return None
    pixel_depth = data[16]
    width = int.from_bytes(data[12:14], "little")
    height = int.from_bytes(data[14:16], "little")
    has_alpha = pixel_depth in (32, 8)
    fmt = "RGBA" if pixel_depth == 32 else "RGB" if pixel_depth == 24 else "UNKNOWN"
    return {"format": fmt, "width": width, "height": height, "has_alpha": has_alpha}


def _get_mdl_info(source_root: Path, processed_root: Path, resref: str) -> dict[str, Any]:
    for path in [source_root / f"{resref}.mdl", processed_root / f"{resref}.mdl"]:
        if path.exists():
            data = path.read_bytes()
            from nwntex.parsers.mdl import parse_mdl
            parsed = parse_mdl(data)
            return {
                "bitmaps": [{"slot": b.slot, "resref": b.resref} for b in parsed.bitmaps],
                "reference_count": len(parsed.bitmaps),
                "vertices": parsed.vertices,
                "faces": [list(f) for f in parsed.faces],
                "uvs": parsed.uvs,
                "normals": parsed.normals,
            }
    return {"error": "MDL file not found"}


def _get_plt_info(source_root: Path, resref: str) -> dict[str, Any]:
    path = source_root / f"{resref}.plt"
    if path.exists():
        content = path.read_text(errors="ignore")
        from nwntex.parsers.plt import get_tint_channels
        channels = get_tint_channels(content)
        return {"channels": channels, "channel_count": len(channels)}
    return {"error": "PLT file not found"}


def _get_references(resource: dict[str, Any]) -> list[dict[str, Any]]:
    refs = []
    restype = resource.get("restype", "").lower()
    if restype == "mdl":
        from nwntex.parsers.mdl import get_bitmap_references
        resref = resource.get("resref", "")
        source_root = Path("work/source")
        for path in [source_root / f"{resref}.mdl"]:
            if path.exists():
                refs = get_bitmap_references(path.read_bytes())
    return refs


@viewer_bp.route("/api/references/<resref>", methods=["GET", "POST"])
def api_references(resref: str):
    config = request.get_json(silent=True) or {}
    source_root = Path(config.get("source_root", "work/source"))
    manifest_path = Path(config.get("manifest", "build/manifest.json"))
    restype = request.args.get("type", "").lower()
    if restype == "mdl":
        path = source_root / f"{resref}.mdl"
        if path.exists():
            data = path.read_bytes()
            from nwntex.parsers.mdl import get_bitmap_references
            refs = get_bitmap_references(data)
            return jsonify({"references": refs})
    return jsonify({"references": []})


@viewer_bp.route("/api/index", methods=["GET", "POST"])
def api_index():
    config = request.get_json(silent=True) or {}
    index_path = Path(config.get("index", "build/index.json"))
    try:
        index = load_json(index_path)
        return jsonify(index)
    except Exception:
        return jsonify({"error": "Index not found", "resources": []}), 404


@viewer_bp.route("/api/folders", methods=["GET", "POST"])
def api_folders():
    config = request.get_json(silent=True) or {}
    if not config:
        config = request.args.to_dict()
    index_path = Path(config.get("index", "build/index.json"))
    page = int(request.args.get("page", 1))
    page_size = int(request.args.get("page_size", 100))
    try:
        from nwntex.web.cache import build_folder_tree_cached
        result = build_folder_tree_cached(index_path, page, page_size)
        return jsonify(result)
    except Exception:
        return jsonify({"folders": [], "resources": [], "pagination": {"page": 1, "page_size": page_size, "total": 0}})


@viewer_bp.route("/api/folders/tree", methods=["GET", "POST"])
def api_folder_tree():
    config = request.get_json(silent=True) or {}
    if not config:
        config = request.args.to_dict()
    index_path = Path(config.get("index", "build/index.json"))
    try:
        index = load_json(index_path)
        resources = index.get("resources", [])
        tree = _build_folder_tree(resources)
        return jsonify({"tree": tree})
    except Exception:
        return jsonify({"tree": {}})


def _build_folder_tree(resources: list[dict[str, Any]]) -> dict[str, Any]:
    tree: dict[str, Any] = {}
    for r in resources:
        path = r.get("relative_path", r.get("resref", ""))
        parts = path.split("/")
        current = tree
        for part in parts:
            if part not in current:
                current[part] = {"__files": [], "__folders": {}}
            current[part]["__files"].append(r)
            current = current[part]
    return tree