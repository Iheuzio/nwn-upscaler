from __future__ import annotations

import unittest

from nwntex.parsers import (
    get_bitmap_references,
    get_tint_channels,
    get_texture_references,
    parse_mdl,
    parse_mtr,
    parse_plt,
    parse_txi,
)
from nwntex.refgraph import RefGraph, build_ref_graph, enrich_resources_with_refs


class MDLParserTests(unittest.TestCase):
    def test_parse_mdl_ascii_simple(self) -> None:
        content = """
        node MainBitmap bitmap texture0
        node NormalBitmap bitmap texture1_normal
        """
        result = parse_mdl(content)
        self.assertEqual(len(result.bitmaps), 2)
        self.assertEqual(result.bitmaps[0].slot, "MainBitmap")
        self.assertEqual(result.bitmaps[0].resref, "texture0")
        self.assertEqual(result.bitmaps[1].resref, "texture1_normal")

    def test_parse_mdl_geometry(self) -> None:
        content = """
        node mesh_model {
            vertices {
                0.0 0.0 0.0
                1.0 0.0 0.0
                1.0 1.0 0.0
                0.0 1.0 0.0
            }
            faces {
                0 1 2
                0 2 3
            }
            uv_coords {
                0.0 0.0
                1.0 0.0
                1.0 1.0
                0.0 1.0
            }
            normals {
                0.0 0.0 1.0
                0.0 0.0 1.0
                0.0 0.0 1.0
                0.0 0.0 1.0
            }
        }
        """
        result = parse_mdl(content)
        self.assertEqual(len(result.vertices), 4)
        self.assertEqual(len(result.faces), 2)
        self.assertEqual(len(result.uvs), 4)
        self.assertEqual(len(result.normals), 4)
        self.assertEqual(result.vertices[0], (0.0, 0.0, 0.0))
        self.assertEqual(result.faces[0], (0, 1, 2))
        self.assertEqual(result.uvs[0], (0.0, 0.0))
        self.assertEqual(result.normals[0], (0.0, 0.0, 1.0))

    def test_get_bitmap_references(self) -> None:
        content = "node foo bitmap bar"
        refs = get_bitmap_references(content)
        self.assertEqual(len(refs), 1)
        self.assertEqual(refs[0]["resref"], "bar")


class MTRParserTests(unittest.TestCase):
    def test_parse_mtr_basic(self) -> None:
        content = """
        materialname = test_material
        texture0 = foo_dds
        texture1 = bar_n
        """
        result = parse_mtr(content)
        self.assertEqual(len(result["sections"]), 1)
        self.assertEqual(result["sections"][0]["materialname"], "test_material")
        self.assertEqual(result["sections"][0]["textures"]["0"], "foo_dds")

    def test_get_texture_references(self) -> None:
        content = """
        materialname = test
        texture0 = diffuse.dds
        texture1 = normal_n.dds
        """
        refs = get_texture_references(content)
        self.assertEqual(len(refs), 2)
        self.assertEqual(refs[0]["resref"], "diffuse")
        self.assertEqual(refs[0]["restype"], "dds")
        self.assertEqual(refs[1]["resref"], "normal_n")


class TXIParserTests(unittest.TestCase):
    def test_parse_txi_basic(self) -> None:
        content = """
        nomipmap = 1
        alphachannel = 1
        """
        result = parse_txi(content)
        self.assertTrue(result["params"]["nomipmap"])
        self.assertTrue(result["params"]["alphachannel"])

    def test_get_txi_semantic_flags(self) -> None:
        from nwntex.parsers.txi import get_txi_semantic_flags
        params = {"alphachannel": "1", "nomipmap": "1"}
        flags = get_txi_semantic_flags(params)
        self.assertTrue(flags["has_alpha"])
        self.assertTrue(flags["no_mipmaps"])


class PLTParserTests(unittest.TestCase):
    def test_parse_plt_basic(self) -> None:
        content = """
        name = test_tint
        layer 0 = SkinBase
        channel = diffuse
        color = 255 128 64
        """
        result = parse_plt(content)
        self.assertEqual(result.resref, "test_tint")
        self.assertEqual(len(result.layers), 1)
        self.assertEqual(result.layers[0].channel, "diffuse")

    def test_get_tint_channels(self) -> None:
        content = "name=test\nlayer 0=SkinBase\nchannel=diffuse\ncolor=255 128 64"
        refs = get_tint_channels(content)
        self.assertEqual(len(refs), 1)
        self.assertEqual(refs[0]["channel"], "diffuse")


class RefGraphTests(unittest.TestCase):
    def test_ref_graph_basic(self) -> None:
        graph = RefGraph()
        node = graph.nodes.get("test")
        self.assertIsNone(node)
        from nwntex.refgraph import RefNode
        graph.add_node(RefNode(resref="test", restype="dds", physical_path="/path/to/test.dds"))
        self.assertIsNotNone(graph.nodes.get("test"))
        graph.add_edge("test", "other", "bitmap", {"slot": "0"})
        self.assertEqual(len(graph.edges), 1)

    def test_build_ref_graph(self) -> None:
        resources = [
            {
                "resref": "test",
                "restype": "dds",
                "physical_path": "/path/to/test.dds",
                "is_runtime_winner": True,
            },
            {
                "resref": "ref",
                "restype": "tga",
                "physical_path": "/path/to/ref.tga",
                "is_runtime_winner": True,
            },
        ]
        graph = build_ref_graph(resources, parse_refs=False)
        self.assertEqual(len(graph.nodes), 2)


if __name__ == "__main__":
    unittest.main()