"""NWN file format parsers for texture/material metadata."""

from .mtr import get_texture_references, parse_mtr
from .mdl import get_bitmap_references, parse_mdl
from .plt import get_tint_channels, parse_plt
from .txi import get_txi_semantic_flags, parse_txi

__all__ = [
    "parse_mtr",
    "get_texture_references",
    "parse_mdl",
    "get_bitmap_references",
    "parse_plt",
    "get_tint_channels",
    "parse_txi",
    "get_txi_semantic_flags",
]