from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .classify import classify_index
from .config import load_json, write_json
from .extract import extract_manifest_sources
from .packaging import build_pack_plan
from .scan import scan_project
from .tools import tool_report
from .validate import validate_manifest, validate_pack_plan


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="nwntex")
    subparsers = parser.add_subparsers(dest="command", required=True)
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--config", default="config/project.json", help="Project config JSON.")

    scan_parser = subparsers.add_parser("scan", parents=[common], help="Build a deterministic resource index.")
    scan_parser.add_argument("--out", default="build/index.json")
    scan_parser.add_argument(
        "--backend-manifest",
        action="append",
        default=[],
        help="JSON manifest emitted by a container enumeration backend. Can be repeated.",
    )

    classify_parser = subparsers.add_parser(
        "classify", parents=[common], help="Generate a processing manifest from an index."
    )
    classify_parser.add_argument("--index", default="build/index.json")
    classify_parser.add_argument("--taxonomy", default="config/monster_taxonomy.json")
    classify_parser.add_argument("--out", default="build/manifest.json")

    validate_parser = subparsers.add_parser("validate", parents=[common], help="Validate a manifest.")
    validate_parser.add_argument("--manifest", default="build/manifest.json")

    tools_parser = subparsers.add_parser("tools", parents=[common], help="Report external tool availability.")
    tools_parser.add_argument("--out")

    pack_parser = subparsers.add_parser("pack-plan", parents=[common], help="Write package and load-order plan.")
    pack_parser.add_argument("--manifest", default="build/manifest.json")
    pack_parser.add_argument("--out", default="build/pack-plan.json")

    extract_parser = subparsers.add_parser("extract", parents=[common], help="Extract manifest sources into a work folder.")
    extract_parser.add_argument("--index", default="build/index.json")
    extract_parser.add_argument("--manifest", default="build/manifest.json")
    extract_parser.add_argument("--output-root", default="work/source")
    extract_parser.add_argument("--out", default="build/extract-report.json")
    extract_parser.add_argument("--class", dest="classes", action="append", default=[], help="Manifest class to extract.")
    extract_parser.add_argument("--route", action="append", default=[], help="Recipe route to extract.")
    extract_parser.add_argument("--restype", action="append", default=[], help="Resource type to extract.")
    extract_parser.add_argument("--resref-prefix", action="append", default=[], help="Resref prefix filter.")
    extract_parser.add_argument("--resref-contains", action="append", default=[], help="Resref substring filter.")
    extract_parser.add_argument("--limit", type=int, help="Maximum selected manifest resources to attempt.")

    args = parser.parse_args(argv)
    project = load_json(Path(args.config))

    if args.command == "scan":
        index = scan_project(project, backend_manifest_paths=[Path(path) for path in args.backend_manifest])
        write_json(Path(args.out), index)
        print(f"indexed {index['summary']['resource_count']} resources; {index['summary']['winner_count']} winners")
        return 0

    if args.command == "classify":
        index = load_json(Path(args.index))
        taxonomy = load_json(Path(args.taxonomy))
        manifest = classify_index(index, taxonomy)
        write_json(Path(args.out), manifest)
        print(f"classified {len(manifest['resources'])} resources")
        return 0

    if args.command == "validate":
        manifest = load_json(Path(args.manifest))
        limit = int(project.get("packaging", {}).get("nwsync_file_limit_bytes", 15 * 1024 * 1024))
        issues = validate_manifest(manifest, nwsync_file_limit_bytes=limit)
        _print_issues(issues)
        return 1 if any(issue["level"] == "error" for issue in issues) else 0

    if args.command == "tools":
        report = tool_report(project)
        if args.out:
            write_json(Path(args.out), report)
        for item in report:
            state = "found" if item["available"] else "missing"
            print(f"{item['name']}: {state} {item['resolved_path']}")
        return 0

    if args.command == "pack-plan":
        manifest = load_json(Path(args.manifest))
        plan = build_pack_plan(manifest, project)
        issues = validate_pack_plan(plan, int(project.get("packaging", {}).get("hak_size_limit_bytes", 2_147_483_648)))
        write_json(Path(args.out), plan)
        _print_issues(issues)
        print(f"wrote package plan with {len(plan['packages'])} packages")
        return 1 if any(issue["level"] == "error" for issue in issues) else 0

    if args.command == "extract":
        index = load_json(Path(args.index))
        manifest = load_json(Path(args.manifest))
        filters = {
            "classes": args.classes,
            "routes": args.route,
            "restypes": args.restype,
            "resref_prefixes": args.resref_prefix,
            "resref_contains": args.resref_contains,
            "limit": args.limit,
        }
        report = extract_manifest_sources(index, manifest, output_root=Path(args.output_root), filters=filters)
        write_json(Path(args.out), report)
        print(
            f"selected {report['summary']['selected_count']}; "
            f"extracted {report['summary']['artifact_count']} resources; "
            f"skipped {report['summary']['skipped_count']}"
        )
        return 0

    return 2


def _print_issues(issues: list[dict[str, str]]) -> None:
    if not issues:
        print("no issues")
        return
    for issue in issues:
        print(f"{issue['level']}: {issue['subject']}: {issue['message']}")


if __name__ == "__main__":
    sys.exit(main())
