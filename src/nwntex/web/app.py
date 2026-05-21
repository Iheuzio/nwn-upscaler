from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import click
from flask import Flask, jsonify, render_template, request

from nwntex.config import load_json
from nwntex.web.cache import folder_tree_cache, resource_index_cache


def create_app(config_path: str | Path | None = None) -> Flask:
    app = Flask(__name__, template_folder="templates", static_folder="static")
    app.config["JSON_SORT_KEYS"] = False

    config_file = Path(config_path) if config_path else Path(".codex/config/web.json")
    if config_file.exists():
        web_config = load_json(config_file)
    else:
        web_config = {
            "schema": 1,
            "project": "nwn_texture_overhaul",
            "project_config": "config/project.json",
            "build_dir": "build",
            "work_dir": "work",
            "web_port": 8080,
            "web_host": "127.0.0.1",
        }

    app.config["WEB_CONFIG"] = web_config
    app.config["CACHE"] = {"folder_tree": folder_tree_cache, "resource_index": resource_index_cache}

    register_routes(app)

    @app.context_processor
    def inject_config():
        return {"web_config": app.config["WEB_CONFIG"]}

    return app


def register_routes(app: Flask) -> None:
    from .routes import dashboard_bp, scan_bp, classify_bp, process_bp, gallery_bp, package_bp, settings_bp, viewer_bp

    app.register_blueprint(dashboard_bp)
    app.register_blueprint(scan_bp)
    app.register_blueprint(classify_bp)
    app.register_blueprint(process_bp)
    app.register_blueprint(gallery_bp)
    app.register_blueprint(package_bp)
    app.register_blueprint(settings_bp)
    app.register_blueprint(viewer_bp)

    @app.route("/api/status")
    def api_status():
        config = app.config["WEB_CONFIG"]
        build_dir = Path(config.get("build_dir", "build"))
        status = {
            "scan_complete": (build_dir / "index.json").exists(),
            "classify_complete": (build_dir / "manifest.json").exists(),
            "process_complete": (build_dir / "process-report.json").exists(),
            "pack_plan_complete": (build_dir / "pack-plan.json").exists(),
        }
        return jsonify(status)

    @app.route("/api/tools")
    def api_tools():
        config = app.config["WEB_CONFIG"]
        project_path = Path(config.get("project_config", "config/project.json"))
        if not project_path.exists():
            project_path = Path("config/project.json")
        project = load_json(project_path)

        result = subprocess.run(
            [sys.executable, "-m", "nwntex.cli", "tools"],
            capture_output=True,
            text=True,
        )
        tools = []
        for line in result.stdout.strip().split("\n"):
            if ":" in line:
                name, state = line.rsplit(":", 1)
                tools.append({"name": name.strip(), "state": state.strip()})
        return jsonify(tools)


@click.command()
@click.option("--port", default=8080, help="Port to run the web server on.")
@click.option("--host", default="127.0.0.1", help="Host to bind the web server to.")
@click.option("--config", default=None, help="Path to web config JSON file.")
def main(port: int, host: str, config: str | None) -> None:
    app = create_app(config)
    app.run(host=host, port=port, debug=True)


if __name__ == "__main__":
    main()