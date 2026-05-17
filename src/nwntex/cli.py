from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .classify import classify_index
from .config import load_json, write_json
from .dds_compress import compress_dds
from .extract import extract_manifest_sources
from .gallery import build_gallery, update_qa_state
from .packaging import build_pack_plan
from .pack_hak import package_hak, validate_hak
from .process import process_resource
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
    scan_parser.add_argument("--parse-refs", action="store_true", help="Parse resource references (MDL, MTR, TXI, PLT).")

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

    pack_plan_parser = subparsers.add_parser("pack-plan", parents=[common], help="Write package and load-order plan.")
    pack_plan_parser.add_argument("--manifest", default="build/manifest.json")
    pack_plan_parser.add_argument("--out", default="build/pack-plan.json")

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

    process_parser = subparsers.add_parser("process", parents=[common], help="Process extracted textures through AI upscale and derive maps.")
    process_parser.add_argument("--manifest", default="build/manifest.json")
    process_parser.add_argument("--source-root", default="work/source")
    process_parser.add_argument("--output-root", default="work/processed")
    process_parser.add_argument("--out", default="build/process-report.json")
    process_parser.add_argument("--target-size", type=int, default=1024, help="Target texture size.")
    process_parser.add_argument("--engine", default="flux2_klein_base", help="AI engine to use.")
    process_parser.add_argument("--class", dest="classes", action="append", default=[], help="Manifest class to process.")
    process_parser.add_argument("--limit", type=int, help="Maximum resources to process.")

    compress_parser = subparsers.add_parser("compress", parents=[common], help="Compress images to DDS format.")
    compress_parser.add_argument("--input", help="Input image path.")
    compress_parser.add_argument("--output", help="Output DDS path.")
    compress_parser.add_argument("--compression", default="bc1", help="Compression format: bc1, bc3, bc4, bc5.")
    compress_parser.add_argument("--width", type=int, help="Image width (for raw input).")
    compress_parser.add_argument("--height", type=int, help="Image height (for raw input).")
    compress_parser.add_argument("--has-alpha", action="store_true", help="Input has alpha channel.")

    pack_hak_parser = subparsers.add_parser("pack-hak", parents=[common], help="Package a HAK file from processed outputs.")
    pack_hak_parser.add_argument("--source", required=True, help="Source directory containing processed files.")
    pack_hak_parser.add_argument("--output", required=True, help="Output HAK file path.")
    pack_hak_parser.add_argument("--tool", help="Path to nwn_erf executable (optional).")

    gallery_parser = subparsers.add_parser("gallery", parents=[common], help="Build a validation gallery for QA review.")
    gallery_parser.add_argument("--index", default="build/index.json")
    gallery_parser.add_argument("--manifest", default="build/manifest.json")
    gallery_parser.add_argument("--source-root", default="work/source")
    gallery_parser.add_argument("--processed-root", default="work/processed")
    gallery_parser.add_argument("--output", default="build/gallery/index.html")
    gallery_parser.add_argument("--diff", action="store_true", help="Include diff images.")

    args = parser.parse_args(argv)
    project = load_json(Path(args.config))

    if args.command == "scan":
        index = scan_project(project, backend_manifest_paths=[Path(path) for path in args.backend_manifest], parse_refs=args.parse_refs)
        write_json(Path(args.out), index)
        print(f"indexed {index['summary']['resource_count']} resources; {index['summary']['winner_count']} winners")
        if args.parse_refs:
            print(f"reference graph: {len(index.get('reference_graph', {}).get('nodes', {}))} nodes, {len(index.get('reference_graph', {}).get('edges', []))} edges")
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

    if args.command == "process":
        manifest = load_json(Path(args.manifest))
        source_root = Path(args.source_root)
        output_root = Path(args.output_root)
        selected_classes = [c.lower() for c in args.classes] if args.classes else None

        results: list[dict[str, Any]] = []
        for resource in manifest.get("resources", []):
            if selected_classes and resource.get("class", "").lower() not in selected_classes:
                continue
            resref = resource.get("resref", "")
            source_path = source_root / f"{resref}_refined.png"
            if not source_path.exists():
                source_path = source_root / f"{resref}.dds"
            if not source_path.exists():
                continue
            result = process_resource(
                resource,
                source_path,
                output_root,
                target_size=args.target_size,
                engine=args.engine,
            )
            results.append(result)

        write_json(Path(args.out), {"results": results, "count": len(results)})
        print(f"processed {len(results)} resources")
        return 0

    if args.command == "compress":
        if not args.input:
            print("Error: --input required")
            return 1
        output_path = Path(args.output) if args.output else Path(args.input).with_suffix(".dds")
        width = args.width or 0
        height = args.height or 0
        compress_dds(
            Path(args.input),
            width=width,
            height=height,
            compression=args.compression,
            has_alpha=args.has_alpha,
            output_path=output_path,
        )
        print(f"wrote {output_path}")
        return 0

    if args.command == "pack-hak":
        result = package_hak(Path(args.output), Path(args.source), tool_path=args.tool)
        print(f"created {args.output}: {result}")
        return 0 if result.get("success") else 1

    if args.command == "gallery":
        index = load_json(Path(args.index))
        manifest = load_json(Path(args.manifest))
        result = build_gallery(
            manifest,
            index,
            source_root=Path(args.source_root),
            processed_root=Path(args.processed_root),
            output_path=Path(args.output),
            include_diff=args.diff,
        )
        print(f"wrote gallery: {result['output_path']} ({result['item_count']} items)")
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