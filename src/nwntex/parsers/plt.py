from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class TintLayer:
    index: int
    name: str = ""
    channel: str = ""
    color: tuple[int, int, int] = (255, 255, 255)
    intensity: float = 1.0


@dataclass
class PLTEntry:
    resref: str = ""
    layers: list[TintLayer] = field(default_factory=list)
    parameters: dict[str, Any] = field(default_factory=dict)


def parse_plt(content: str) -> PLTEntry:
    result = PLTEntry()
    current_layer: TintLayer | None = None
    for line in content.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or line.startswith("//"):
            continue
        if "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip().lower()
        value = value.strip()
        if key == "name" and result.resref == "":
            result.resref = value
        elif key.startswith("layer"):
            if current_layer is not None:
                result.layers.append(current_layer)
            layer_idx = _parse_layer_index(value)
            current_layer = TintLayer(index=layer_idx, name=value)
        elif current_layer is not None:
            if key == "channel":
                current_layer.channel = value
            elif key == "color":
                current_layer.color = _parse_color(value)
            elif key == "intensity":
                try:
                    current_layer.intensity = float(value)
                except ValueError:
                    pass
            else:
                current_layer.__dict__.setdefault("parameters", {})
                current_layer.parameters[key] = value
    if current_layer is not None:
        result.layers.append(current_layer)
    return result


def _parse_layer_index(value: str) -> int:
    import re
    match = re.search(r'\d+', value)
    return int(match.group()) if match else 0


def _parse_color(value: str) -> tuple[int, int, int]:
    import re
    numbers = re.findall(r'\d+', value)
    if len(numbers) >= 3:
        return (int(numbers[0]), int(numbers[1]), int(numbers[2]))
    return (255, 255, 255)


def get_tint_channels(plt_content: str) -> list[dict[str, Any]]:
    parsed = parse_plt(plt_content)
    channels: list[dict[str, Any]] = []
    for layer in parsed.layers:
        channels.append({
            "index": layer.index,
            "name": layer.name,
            "channel": layer.channel,
            "color": layer.color,
            "intensity": layer.intensity,
        })
    return channels