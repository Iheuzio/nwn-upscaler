from __future__ import annotations

import struct
from dataclasses import dataclass


@dataclass
class DDSPixelFormat:
    size: int
    flags: int
    four_cc: str
    rgb_bit_count: int
    r_mask: int
    g_mask: int
    b_mask: int
    a_mask: int


@dataclass
class DDSHeader:
    magic: str
    size: int
    flags: int
    height: int
    width: int
    pitch_or_linear_size: int
    depth: int
    mipmap_count: int
    pixel_format: DDSPixelFormat
    capsule: bytes


@dataclass
class DDSInfo:
    width: int
    height: int
    format: str
    has_alpha: bool
    mipmap_count: int


DDS_PIXEL_FORMATS = {
    0x01: "RGBA",
    0x02: "RGB",
    0x04: "YUV",
    0x08: "IYUV",
    0x10: "RGB_AS_8BIT",
    0x20: "RGB_32BIT",
    0x40: "ALPHAPIXELS",
}

DDS_FOUR_CC = {
    b"DXT1": ("DXT1", False),
    b"DXT3": ("DXT3", True),
    b"DXT5": ("DXT5", True),
    b"RGBA": ("RGBA", True),
    b"RGB ": ("RGB", False),
    b"RGB8": ("RGB8", False),
    b"RGBA": ("RGBA", True),
    b"DX10": ("DX10", True),
}


def parse_dds_header(data: bytes) -> DDSHeader | None:
    if len(data) < 128:
        return None
    magic = data[:4]
    if magic != b"DDS ":
        return None
    header_data = data[4:128]
    size, flags, height, width, pitch, depth, mipmap = struct.unpack(
        "<IIIIIII", header_data[4:32]
    )
    pf_data = header_data[32:64]
    pf_size, pf_flags = struct.unpack("<II", pf_data[:8])
    four_cc_raw = pf_data[8:12]
    four_cc = four_cc_raw.decode("ascii", errors="replace").strip("\x00")
    rgb_bit_count, r_mask, g_mask, b_mask, a_mask = struct.unpack(
        "<IIIII", pf_data[12:32]
    )
    pixel_format = DDSPixelFormat(
        size=pf_size,
        flags=pf_flags,
        four_cc=four_cc,
        rgb_bit_count=rgb_bit_count,
        r_mask=r_mask,
        g_mask=g_mask,
        b_mask=b_mask,
        a_mask=a_mask,
    )
    capsule = header_data[32:32]
    return DDSHeader(
        magic="DDS",
        size=size,
        flags=flags,
        height=height,
        width=width,
        pitch_or_linear_size=pitch,
        depth=depth,
        mipmap_count=mipmap,
        pixel_format=pixel_format,
        capsule=capsule,
    )


def get_dds_info(data: bytes) -> DDSInfo | None:
    header = parse_dds_header(data)
    if not header:
        return None
    pf = header.pixel_format
    has_alpha = bool(pf.flags & 0x04) or pf.four_cc in ("DXT3", "DXT5", "RGBA", "RGBa")
    if pf.four_cc:
        fmt = pf.four_cc
    elif pf.rgb_bit_count == 32:
        fmt = "RGBA"
    elif pf.rgb_bit_count == 24:
        fmt = "RGB"
    else:
        fmt = "UNKNOWN"
    return DDSInfo(
        width=header.width,
        height=header.height,
        format=fmt,
        has_alpha=has_alpha,
        mipmap_count=header.mipmap_count,
    )


def get_dds_mipmap_sizes(data: bytes) -> list[tuple[int, int]]:
    header = parse_dds_header(data)
    if not header:
        return []
    sizes = []
    w, h = header.width, header.height
    for _ in range(header.mipmap_count):
        sizes.append((w, h))
        w = max(1, w // 2)
        h = max(1, h // 2)
    return sizes


def extract_palette(data: bytes, offset: int, num_colors: int = 256) -> list[tuple[int, int, int, int]]:
    palette = []
    for i in range(num_colors):
        if offset + i * 4 + 4 > len(data):
            break
        b, g, r, a = struct.unpack("<BBBB", data[offset + i * 4 : offset + i * 4 + 4])
        palette.append((r, g, b, a))
    return palette