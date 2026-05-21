from __future__ import annotations

from pathlib import Path

from flask import Blueprint, jsonify, render_template, request

from nwntex.config import load_json, write_json

from .viewer import viewer_bp

dashboard_bp = Blueprint("dashboard", __name__, url_prefix="/")


@dashboard_bp.route("/")
def dashboard():
    return render_template("dashboard.html")


@dashboard_bp.route("/health")
def health():
    return {"status": "ok"}


scan_bp = Blueprint("scan", __name__, url_prefix="/scan")


@scan_bp.route("/")
def scan_page():
    return render_template("scan.html")


@scan_bp.route("/run", methods=["POST"])
def run_scan():
    from nwntex.scan import scan_project

    config = request.get_json() or {}
    project = load_json(Path(config.get("project_config", "config/project.json")))
    result = scan_project(project)
    write_json(Path("build/index.json"), result)
    return jsonify(
        {"status": "completed", "resource_count": result["summary"]["resource_count"]}
    )


@scan_bp.route("/report")
def scan_report():
    try:
        index = load_json(Path("build/index.json"))
        return jsonify(index.get("summary", {}))
    except Exception:
        return jsonify({"error": "Index not found"}, 404)


classify_bp = Blueprint("classify", __name__, url_prefix="/classify")

TAXONOMY_PRESETS = {
    "default": {
        "classes": {
            "fixed_opaque": {"extensions": [".dds"], "name_contains": ["c_", "mon_", "creature"]},
            "fixed_alpha_cutout": {"extensions": [".dds"], "name_contains": ["wing", "tail", "hair"]},
            "plt_tintable": {"extensions": [".plt"]},
        },
        "default_class": "review_unknown",
        "map_policy": {
            "fixed_opaque": {"normal": "auto", "roughness": "auto", "specular": "conservative"}
        },
    }
}


@classify_bp.route("/")
def classify_page():
    return render_template("classify.html")


@classify_bp.route("/run", methods=["POST"])
def run_classify():
    config = request.get_json() or {}
    taxonomy_name = config.get("taxonomy", "default")
    taxonomy = TAXONOMY_PRESETS.get(taxonomy_name, TAXONOMY_PRESETS["default"])

    if config.get("custom_taxonomy"):
        taxonomy.update(config["custom_taxonomy"])

    index = load_json(Path(config.get("index", "build/index.json")))
    from nwntex.classify import classify_index
    manifest = classify_index(index, taxonomy)
    write_json(Path("build/manifest.json"), manifest)
    return jsonify(
        {"status": "completed", "resource_count": len(manifest.get("resources", []))}
    )


@classify_bp.route("/taxonomy", methods=["GET", "POST"])
def manage_taxonomy():
    if request.method == "GET":
        return jsonify(TAXONOMY_PRESETS.get("default"))
    TAXONOMY_PRESETS["default"] = request.get_json()
    return jsonify({"status": "saved"})


@classify_bp.route("/review")
def review_page():
    return render_template("classify_review.html")


process_bp = Blueprint("process", __name__, url_prefix="/process")


@process_bp.route("/")
def process_page():
    return render_template("process.html")


@process_bp.route("/queue", methods=["POST"])
def queue_process():
    config = request.get_json() or {}
    manifest = load_json(Path(config.get("manifest", "build/manifest.json")))
    target_class = config.get("class", "fixed_opaque")

    queue = []
    for resource in manifest.get("resources", []):
        if resource.get("class", "").lower() == target_class.lower():
            queue.append(resource)

    write_json(Path("build/process_queue.json"), {"queue": queue, "status": "queued"})
    return jsonify({"status": "queued", "count": len(queue)})


@process_bp.route("/run", methods=["POST"])
def run_process():
    config = request.get_json() or {}
    manifest = load_json(Path(config.get("manifest", "build/manifest.json")))
    source_root = config.get("source_root", "work/source")
    output_root = config.get("output_root", "work/processed")
    target_size = config.get("target_size", 1024)
    engine = config.get("engine", "flux2_klein_base")
    target_class = config.get("class", "fixed_opaque")
    selected_classes = [c.lower() for c in [target_class]] if target_class else None

    from nwntex.process import process_resource

    results = []
    for resource in manifest.get("resources", []):
        if selected_classes and resource.get("class", "").lower() not in selected_classes:
            continue
        resref = resource.get("resref", "")
        source_path = Path(source_root) / f"{resref}_refined.png"
        if not source_path.exists():
            source_path = Path(source_root) / f"{resref}.dds"
        if not source_path.exists():
            continue
        result = process_resource(resource, source_path, Path(output_root), target_size=target_size, engine=engine)
        results.append(result)

    write_json(Path("build/process-report.json"), {"results": results, "count": len(results)})
    return jsonify({"status": "completed", "processed": len(results)})


@process_bp.route("/status")
def process_status():
    try:
        report = load_json(Path("build/process-report.json"))
        return jsonify(report)
    except Exception:
        queue = load_json(Path("build/process_queue.json"))
        return jsonify(queue)


@process_bp.route("/progress")
def process_progress():
    try:
        report = load_json(Path("build/process-report.json"))
        results = report.get("results", [])
        total = len(results)
        completed = sum(1 for r in results if r.get("status") == "processed")
        return jsonify({"total": total, "completed": completed, "progress": completed / total if total else 0})
    except FileNotFoundError:
        return jsonify({"total": 0, "completed": 0, "progress": 0})


gallery_bp = Blueprint("gallery", __name__, url_prefix="/gallery")


@gallery_bp.route("/")
def gallery_page():
    return render_template("gallery.html")


@gallery_bp.route("/run", methods=["POST"])
def run_gallery():
    config = request.get_json() or {}
    index = load_json(Path(config.get("index", "build/index.json")))
    manifest = load_json(Path(config.get("manifest", "build/manifest.json")))
    source_root = config.get("source_root", "work/source")
    processed_root = config.get("processed_root", "work/processed")
    output_path = config.get("output", "build/gallery/index.html")
    include_diff = config.get("diff", False)

    from nwntex.gallery import build_gallery

    result = build_gallery(
        manifest,
        index,
        source_root=source_root,
        processed_root=processed_root,
        output_path=output_path,
        include_diff=include_diff,
    )
    return jsonify(result)


@gallery_bp.route("/diff/<resref>")
def diff_view(resref: str):
    return render_template("diff_view.html", resref=resref)


package_bp = Blueprint("package", __name__, url_prefix="/package")


@package_bp.route("/")
def package_page():
    return render_template("package.html")


@package_bp.route("/plan", methods=["POST"])
def plan_package():
    config = request.get_json() or {}
    manifest = load_json(Path(config.get("manifest", "build/manifest.json")))
    project = load_json(Path(config.get("project_config", "config/project.json")))

    from nwntex.packaging import build_pack_plan as _build_plan
    plan = _build_plan(manifest, project)
    write_json(Path("build/pack-plan.json"), plan)
    return jsonify(plan)


@package_bp.route("/build", methods=["POST"])
def build_package():
    config = request.get_json() or {}
    plan = load_json(Path("build/pack-plan.json"))
    source_dir = config.get("source_dir", "work/processed")
    output_dir = config.get("output_dir", "dist")

    import os
    os.makedirs(output_dir, exist_ok=True)

    results = []
    for pkg in plan.get("packages", []):
        hak_path = f"{output_dir}/{pkg['name']}"
        from nwntex.pack_hak import package_hak as _package
        result = _package(Path(hak_path), Path(source_dir))
        results.append({"name": pkg["name"], "result": result})

    return jsonify({"status": "completed", "packages": results})


@package_bp.route("/status")
def package_status():
    try:
        plan = load_json(Path("build/pack-plan.json"))
        return jsonify(plan)
    except Exception:
        return jsonify({"error": "Plan not found"}, 404)


settings_bp = Blueprint("settings", __name__, url_prefix="/settings")


@settings_bp.route("/")
def settings_page():
    return render_template("settings.html")


@settings_bp.route("/config", methods=["GET", "POST"])
def manage_config():
    config_path = ".codex/config/web.json"

    if request.method == "GET":
        try:
            config = load_json(config_path)
        except Exception:
            config = {
                "schema": 1,
                "project": "nwn_texture_overhaul",
                "project_config": "config/project.json",
                "build_dir": "build",
                "work_dir": "work",
                "web_port": 8080,
                "web_host": "127.0.0.1",
            }
        return jsonify(config)

    config = request.get_json()
    write_json(config_path, config)
    return jsonify({"status": "saved"})


@settings_bp.route("/project", methods=["GET", "POST"])
def manage_project():
    config_path = "config/project.json"

    if request.method == "GET":
        try:
            project = load_json(config_path)
        except Exception:
            project = {}
        return jsonify(project)

    project = request.get_json()
    write_json(config_path, project)
    return jsonify({"status": "saved"})