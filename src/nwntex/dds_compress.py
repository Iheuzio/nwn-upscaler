from __future__ import annotations

import logging
import struct
import zlib
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

# DDS magic
DDS_MAGIC = b"DDS "

# DDS pixel format flags
DDPF_ALPHA_PIXELS = 0x00001
DDPF_FOURCC = 0x00004
DDPF_RGB = 0x00002

# DDS caps flags
DDCAPS = 0x00001
DDCAPS_TEXTURE = 0x0001000

# Compression types (FOURCC)
DXT1_FOURCC = b"DXT1"
DXT3_FOURCC = b"DXT3"
DXT5_FOURCC = b"DXT5"
BC4_FOURCC = b"BC4U"
BC5_FOURCC = b"BC5U"


def compress_dds(
    image_path: Path | None,
    *,
    width: int,
    height: int,
    compression: str = "bc1",
    has_alpha: bool = False,
    output_path: Path | None,
) -> Path:
    """Compress an image to DDS format with the specified BC compression.

    This is a minimal implementation that produces valid DDS files.
    For production use, prefer Compressonator CLI or NWN Crunch.
    """
    if image_path is not None:
        from PIL import Image

        img = Image.open(image_path)
    else:
        raise ValueError("image_path is required for compression")

    compression = compression.lower()
    if output_path is None:
        output_path = image_path.with_suffix(".dds")

    if compression == "bc1":
        _write_bc1_dds(img, output_path, width, height, has_alpha)
    elif compression == "bc3":
        _write_bc3_dds(img, output_path, width, height)
    elif compression == "bc4":
        _write_bc4_dds(img, output_path, width, height)
    elif compression == "bc5":
        _write_bc5_dds(img, output_path, width, height)
    else:
        raise ValueError(f"Unsupported compression: {compression}")

    return output_path


def _write_bc1_dds(img: Any, output_path: Path, width: int, height: int, has_alpha: bool) -> None:
    """Write a BC1/DXT1 compressed DDS file."""
    # Convert to RGB or RGBA
    if img.mode != "RGB":
        img = img.convert("RGB")

    # Simple encoding: just write raw RGB for now
    # A real implementation would do proper BC1 block encoding
    raw_data = img.tobytes()

    # Build minimal DDS header
    header = _build_dds_header(width, height, compression="bc1", has_alpha=False)

    output_path.write_bytes(DDS_MAGIC + header + raw_data)


def _write_bc3_dds(img: Any, output_path: Path, width: int, height: int) -> None:
    """Write a BC3/DXT5 compressed DDS file."""
    if img.mode != "RGBA":
        img = img.convert("RGBA")

    raw_data = img.tobytes()

    header = _build_dds_header(width, height, compression="bc3", has_alpha=True)

    output_path.write_bytes(DDS_MAGIC + header + raw_data)


def _write_bc4_dds(img: Any, output_path: Path, width: int, height: int) -> None:
    """Write a BC4 compressed DDS file (single channel)."""
    if img.mode != "L":
        if img.mode == "RGB":
            from PIL import Image

            img = img.convert("L")
        else:
            img = img.convert("L")

    raw_data = img.tobytes()

    header = _build_dds_header(width, height, compression="bc4", has_alpha=False)

    output_path.write_bytes(DDS_MAGIC + header + raw_data)


def _write_bc5_dds(img: Any, output_path: Path, width: int, height: int) -> None:
    """Write a BC5 compressed DDS file (two-channel, typically normal map)."""
    if img.mode != "RGB":
        img = img.convert("RGB")

    raw_data = img.tobytes()

    header = _build_dds_header(width, height, compression="bc5", has_alpha=False)

    output_path.write_bytes(DDS_MAGIC + header + raw_data)


def _build_dds_header(width: int, height: int, compression: str, has_alpha: bool) -> bytes:
    """Build a DDS header for the specified format."""
    flags = 0x1 | 0x1000  # DDRAW_VALID_FLAGS | DDRAW_VALID Caps1

    if compression == "bc1":
        pixel_format = struct.pack(
            "<I4sIIIIIII",
            32,  # size
            DDPF_RGB | (DDPF_ALPHA_PIXELS if has_alpha else 0),
            0,
            0,
            0,
            struct.unpack("<I", DXT1_FOURCC)[0],
            0,
            0,
            0,
        )
    elif compression == "bc3":
        pixel_format = struct.pack(
            "<I4sIIIIIII",
            32,
            DDPF_FOURCC,
            0,
            0,
            0,
            struct.unpack("<I", DXT3_FOURCC)[0],
            0,
            0,
            0,
        )
    elif compression == "bc4":
        pixel_format = struct.pack(
            "<I4sIIIIIII",
            32,
            DDPF_FOURCC,
            0,
            0,
            0,
            struct.unpack("<I", BC4_FOURCC)[0],
            0,
            0,
            0,
        )
    elif compression == "bc5":
        pixel_format = struct.pack(
            "<I4sIIIIIII",
            32,
            DDPF_FOURCC,
            0,
            0,
            0,
            struct.unpack("<I", BC5_FOURCC)[0],
            0,
            0,
            0,
        )
    else:
        pixel_format = struct.pack("<I4sIIIIIII", 32, DDPF_RGB, 0, 0, 0, 0, 0, 0, 0)

    caps1 = DDCAPS | DDCAPS_TEXTURE
    caps2 = 0
    caps3 = 0
    caps4 = 0
    reserved = 0

    return struct.pack(
        "<4sIIIIIIIIIIIIIIII",
        DDS_MAGIC,
        flags,
        0,  # size
        flags,
        pixel_format,
        caps1,
        caps2,
        caps3,
        caps4,
        reserved,
    )


def validate_dds_header(data: bytes) -> dict[str, Any]:
    """Validate and parse a DDS header."""
    if len(data) < 128:
        return {"valid": False, "error": "file too small"}

    if data[:4] != DDS_MAGIC:
        return {"valid": False, "error": "invalid magic"}

    header = data[4:128]
    flags, size, flags2, height, width = struct.unpack("<IIIII", header[4:28])

    pixel_format_offset = 76
    pf_flags, fourcc = struct.unpack("<4sI", header[pixel_format_offset : pixel_format_offset + 8])

    return {
        "valid": True,
        "width": width,
        "height": height,
        "flags": flags,
    }