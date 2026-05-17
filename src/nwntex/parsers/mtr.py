from __future__ import annotations

from typing import Any


def parse_mtr(content: str) -> dict[str, Any]:
    """Parse an NWN .mtr (material) file into a structured dict.

    MTR files are plain text with materialname = section headers
    and key = value pairs for texture slots, renderhints, etc.

    Format:
        materialname = foo
        texture0 = foo
        texture1 = foo_n
        texture2 = foo_s
    """
    result: dict[str, Any] = {"sections": []}
    current_section: dict[str, str | list[str]] | None = None

    for line in content.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or line.startswith("//"):
            continue

        # Check for section header: materialname = <value>
        if line.lower().startswith("materialname"):
            if current_section is not None:
                result["sections"].append(current_section)
            current_section = {"materialname": _parse_value(line), "textures": {}, "renderhints": [], "params": {}}
            continue

        # Regular key = value pairs
        if "=" in line:
            key, _, value = line.partition("=")
            key = key.strip().lower()
            value = value.strip()

            if current_section is not None:
                if key.startswith("texture"):
                    # texture0, texture1, etc.
                    slot = key[len("texture"):]
                    current_section["textures"][slot] = value
                elif key.startswith("renderhint"):
                    current_section["renderhints"].append(value)
                else:
                    current_section["params"][key] = value
            else:
                result.setdefault("global_params", {})[key] = value

    if current_section is not None:
        result["sections"].append(current_section)

    return result


def serialize_mtr(data: dict[str, Any]) -> str:
    """Serialize a parsed MTR dict back into NWN .mtr text format."""
    lines: list[str] = []

    for section in data.get("sections", []):
        materialname = section.get("materialname", "")
        lines.append(f"materialname = {materialname}")
        lines.append("")

        textures = section.get("textures", {})
        for slot in sorted(textures.keys(), key=_texture_slot_sort_key):
            lines.append(f"texture{slot} = {textures[slot]}")

        for hint in section.get("renderhints", []):
            lines.append(f"renderhint = {hint}")

        for key, value in section.get("params", {}).items():
            lines.append(f"{key} = {value}")

        lines.append("")

    return "\n".join(lines) + "\n"


def _parse_value(line: str) -> str:
    """Extract the RHS of a 'key = value' line."""
    _, _, value = line.partition("=")
    return value.strip()


def _texture_slot_sort_key(slot: str) -> tuple[int, str]:
    """Sort texture slots numerically where possible."""
    try:
        return (0, int(slot))
    except ValueError:
        return (1, slot)


def get_texture_references(mtr_content: str) -> list[dict[str, str]]:
    """Extract all texture references from an MTR file.

    Returns a list of dicts with 'slot', 'resref', and 'restype'.
    """
    parsed = parse_mtr(mtr_content)
    refs: list[dict[str, str]] = []
    for section in parsed.get("sections", []):
        for slot, value in section.get("textures", {}).items():
            refs.append(_parse_texture_ref(slot, value))
    return refs


def _parse_texture_ref(slot: str, value: str) -> dict[str, str]:
    """Parse a texture reference like 'foo_n' or 'foo.dds'."""
    restype = "dds"
    value = value.strip()
    if "." in value:
        resref, _, ext = value.partition(".")
        restype = ext.lower()
    else:
        resref = value
    return {"slot": slot, "resref": resref, "restype": restype}


def get_renderhint_flags(mtr_content: str) -> dict[str, bool]:
    parsed = parse_mtr(mtr_content)
    flags: dict[str, bool] = {}
    for section in parsed.get("sections", []):
        for hint in section.get("renderhints", []):
            hint_lower = hint.lower()
            flags[f"hint_{hint_lower}"] = True
    return flags