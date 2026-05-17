from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any


def package_hak(
    output_path: Path,
    source_dir: Path,
    *,
    tool_path: str | None = None,
    validate: bool = True,
) -> dict[str, Any]:
    """Package a HAK file from a source directory using nwn_erf or native writer.

    Args:
        output_path: Path to write the .hak file
        source_dir: Directory containing files to include
        tool_path: Path to nwn_erf executable (if using external tool)
        validate: Whether to validate the output

    Returns:
        Dict with packaging results
    """
    output_path = Path(output_path)
    source_dir = Path(source_dir)

    if tool_path:
        return _package_with_nwn_erf(output_path, source_dir, tool_path)

    return _package_native(output_path, source_dir)


def _package_with_nwn_erf(output_path: Path, source_dir: Path, tool_path: str) -> dict[str, Any]:
    """Use nwn_erf CLI to create the HAK."""
    result = subprocess.run(
        [tool_path, "-f", str(output_path), "-c", str(source_dir)],
        capture_output=True,
        text=True,
    )

    return {
        "output_path": str(output_path),
        "source_dir": str(source_dir),
        "success": result.returncode == 0,
        "stdout": result.stdout,
        "stderr": result.stderr,
    }


def _package_native(output_path: Path, source_dir: Path) -> dict[str, Any]:
    """Use native ERF writer to create the HAK."""
    from nwntex.backends.erf import write_erf

    resources: list[tuple[str, str, bytes]] = []
    for file_path in source_dir.rglob("*"):
        if file_path.is_file():
            resref = file_path.stem.lower()
            restype = file_path.suffix.lower().lstrip(".") or "dat"
            payload = file_path.read_bytes()
            resources.append((resref, restype, payload))

    write_erf(output_path, resources, erf_type="HAK ")

    return {
        "output_path": str(output_path),
        "source_dir": str(source_dir),
        "success": True,
        "files_added": len(resources),
    }


def calculate_hak_size(hak_path: Path) -> int:
    """Return the size of a HAK file in bytes."""
    return hak_path.stat().st_size


def validate_hak(hak_path: Path, max_size: int = 2_147_483_648) -> dict[str, Any]:
    """Validate a HAK file against size and format constraints."""
    if not hak_path.exists():
        return {"valid": False, "error": "file not found"}

    size = hak_path.stat().st_size
    if size > max_size:
        return {"valid": False, "error": f"HAK exceeds {max_size} bytes", "size": size}

    # Check magic
    magic = hak_path.read_bytes()[:4]
    if magic not in {b"ERF ", b"HAK "}:
        return {"valid": False, "error": f"invalid HAK magic: {magic!r}"}

    return {"valid": True, "size": size}