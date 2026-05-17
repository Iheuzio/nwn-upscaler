from __future__ import annotations

from typing import Any


def parse_txi(content: str) -> dict[str, Any]:
    """Parse an NWN .txi (texture extended info) file into a structured dict.

    TXI files are plain text with key = value pairs that control
    texture blending, mipmapping, tiling, and other texture behavior.

    Format:
        key = value
        key = value
    """
    result: dict[str, Any] = {"params": {}}

    for line in content.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or line.startswith("//"):
            continue
        if "=" not in line:
            continue

        key, _, value = line.partition("=")
        key = key.strip().lower()
        value = value.strip()

        # Handle multi-line or array-like values
        existing = result["params"].get(key)
        if existing is not None:
            if not isinstance(existing, list):
                result["params"][key] = [existing]
            result["params"][key].append(value)
        else:
            result["params"][key] = value

    return result


def serialize_txi(data: dict[str, Any]) -> str:
    """Serialize a parsed TXI dict back into NWN .txi text format."""
    lines: list[str] = []
    params = data.get("params", {})

    for key, value in params.items():
        if isinstance(value, list):
            for item in value:
                lines.append(f"{key} = {item}")
        else:
            lines.append(f"{key} = {value}")

    return "\n".join(lines) + "\n"


def has_alpha_semantics(txi_params: dict[str, Any]) -> bool:
    """Check if TXI params indicate alpha-related blending behavior."""
    alpha_keys = {"alphachannel", "alphablend", "alphatest", "transparence", "transparency"}
    return any(key in alpha_keys for key in txi_params)


def has_procedural_semantics(txi_params: dict[str, Any]) -> bool:
    """Check if TXI params indicate procedural/controller behavior."""
    procedural_keys = {"procedural", "controller", "emitter", "particle", "frame", "animloop"}
    return any(key in procedural_keys for key in txi_params)


def has_blending_override(txi_params: dict[str, Any]) -> bool:
    """Check if TXI params override the default blending mode."""
    blending_keys = {"blending", "blendmode", "additive", "multiplicative"}
    return any(key in blending_keys for key in txi_params)


def get_txi_semantic_flags(txi_params: dict[str, Any]) -> dict[str, bool]:
    """Return a dict of semantic flags derived from TXI params."""
    return {
        "has_alpha": has_alpha_semantics(txi_params),
        "is_procedural": has_procedural_semantics(txi_params),
        "has_blending_override": has_blending_override(txi_params),
        "no_mipmaps": txi_params.get("nomipmap", "").lower() in {"1", "true", "yes"},
        "clamp_texture": txi_params.get("clamp", "").lower() in {"1", "true", "yes"},
    }


def get_controller_params(txi_params: dict[str, Any]) -> list[dict[str, Any]]:
    controllers: list[dict[str, Any]] = []
    for key, value in txi_params.items():
        if key.lower() in {"procedural", "controller", "emitter", "particle"}:
            controller: dict[str, Any] = {"type": key.lower(), "params": value if isinstance(value, dict) else {"value": value}}
            controllers.append(controller)
    return controllers


def get_frame_info(txi_params: dict[str, Any]) -> dict[str, Any] | None:
    frame_param = txi_params.get("frame")
    if not frame_param:
        return None
    frames: list[str] = []
    if isinstance(frame_param, list):
        frames = frame_param
    else:
        frames = [frame_param]
    loop = txi_params.get("animloop", "false").lower() in {"1", "true", "yes"}
    return {"frames": frames, "frame_count": len(frames), "loop": loop}