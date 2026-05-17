from __future__ import annotations

from typing import Any


def validate_manifest(manifest: dict[str, Any], *, nwsync_file_limit_bytes: int = 15 * 1024 * 1024) -> list[dict[str, str]]:
    issues: list[dict[str, str]] = []
    seen: dict[str, str] = {}
    for resource in manifest.get("resources", []):
        resref = resource.get("resref", "")
        issues.extend(_validate_resref("resource", resref))
        for label, output in resource.get("outputs", {}).items():
            stem = output.rsplit(".", 1)[0]
            issues.extend(_validate_resref(f"output.{label}", stem))
            key = output.lower()
            previous = seen.get(key)
            if previous and previous != resref:
                issues.append(_issue("error", resref, f"output collision: {output} already emitted by {previous}"))
            seen[key] = resref
        if resource.get("class") == "plt_tintable":
            recipe = resource.get("recipe", {})
            if "texture0" in recipe:
                issues.append(_issue("error", resref, "PLT recipe must not specify texture0"))
        size = resource.get("source", {}).get("size_bytes")
        if isinstance(size, int) and size > nwsync_file_limit_bytes:
            issues.append(_issue("warning", resref, f"source file exceeds NWSync practical limit: {size} bytes"))
    return issues


def validate_pack_plan(plan: dict[str, Any], hak_size_limit_bytes: int) -> list[dict[str, str]]:
    issues: list[dict[str, str]] = []
    for package in plan.get("packages", []):
        name = package.get("name", "")
        stem = name.rsplit(".", 1)[0]
        issues.extend(_validate_resref("hak", stem))
        size = int(package.get("estimated_size_bytes", 0))
        if size > hak_size_limit_bytes:
            issues.append(_issue("error", name, f"HAK exceeds configured size limit: {size} bytes"))
    return issues


def _validate_resref(kind: str, value: str) -> list[dict[str, str]]:
    issues: list[dict[str, str]] = []
    if len(value) > 16:
        issues.append(_issue("error", value, f"{kind} resref is longer than 16 characters"))
    if value != value.lower():
        issues.append(_issue("error", value, f"{kind} must be lowercase"))
    if any(char in value for char in {" ", "\\", "/", ":"}):
        issues.append(_issue("error", value, f"{kind} contains invalid path/name characters"))
    return issues


def _issue(level: str, subject: str, message: str) -> dict[str, str]:
    return {"level": level, "subject": subject, "message": message}
