from __future__ import annotations

import struct
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from nwntex.extract import extract_manifest_sources


class ExtractTests(unittest.TestCase):
    def test_extract_manifest_sources_from_key_backed_bif(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            data = root / "data"
            data.mkdir()
            key_path = data / "nwn_base.key"
            bif_path = data / "textures_01.bif"
            key_path.write_bytes(b"key")
            _write_bif_fixture(bif_path, [(2033, b"dds-payload")])
            index = {
                "schema": 1,
                "project": "test",
                "resources": [
                    {
                        "resref": "c_orc",
                        "restype": "dds",
                        "winner_key": "c_orc.dds",
                        "source_id": "base_key",
                        "source_kind": "key",
                        "physical_path": str(key_path),
                        "relative_path": "data/textures_01.bif/c_orc.dds",
                        "container_path": "data/textures_01.bif",
                        "resource_index": 0,
                        "is_runtime_winner": True,
                        "is_container_member": True,
                    }
                ],
            }
            manifest = {"schema": 1, "project": "test", "resources": [{"resref": "c_orc", "restype": "dds"}]}

            report = extract_manifest_sources(index, manifest, output_root=root / "work")

            self.assertEqual(report["summary"]["artifact_count"], 1)
            self.assertEqual(report["summary"]["selected_count"], 1)
            self.assertEqual(report["summary"]["skipped_count"], 0)
            self.assertEqual((root / "work" / "c_orc.dds").read_bytes(), b"dds-payload")

    def test_extract_manifest_sources_applies_filters_and_limit(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            data = root / "data"
            data.mkdir()
            key_path = data / "nwn_base.key"
            bif_path = data / "textures_01.bif"
            key_path.write_bytes(b"key")
            _write_bif_fixture(bif_path, [(2033, b"orc"), (2033, b"bat"), (6, b"tail")])
            index = {
                "schema": 1,
                "project": "test",
                "resources": [
                    _index_resource("c_orc", "dds", key_path, 0),
                    _index_resource("c_bat", "dds", key_path, 1),
                    _index_resource("pmy0_tail001", "plt", key_path, 2),
                ],
            }
            manifest = {
                "schema": 1,
                "project": "test",
                "resources": [
                    _manifest_resource("c_orc", "dds", "fixed_opaque", "auto"),
                    _manifest_resource("c_bat", "dds", "fixed_alpha_cutout", "review"),
                    _manifest_resource("pmy0_tail001", "plt", "plt_tintable", "manual_special"),
                ],
            }

            report = extract_manifest_sources(
                index,
                manifest,
                output_root=root / "work",
                filters={"classes": ["fixed_opaque"], "routes": ["auto"], "limit": 1},
            )

            self.assertEqual(report["summary"]["selected_count"], 1)
            self.assertEqual(report["summary"]["artifact_count"], 1)
            self.assertEqual([artifact["winner_key"] for artifact in report["artifacts"]], ["c_orc.dds"])


def _write_bif_fixture(path: Path, resources: list[tuple[int, bytes]]) -> None:
    header_size = 20
    table_offset = header_size
    data_offset = table_offset + len(resources) * 16
    entries = bytearray()
    payloads = bytearray()
    current_offset = data_offset
    for index, (restype, payload) in enumerate(resources):
        entries.extend(struct.pack("<IIIHH", index, current_offset, len(payload), restype, 0))
        payloads.extend(payload)
        current_offset += len(payload)
    header = struct.pack("<4s4sIII", b"BIFF", b"V1  ", len(resources), 0, table_offset)
    path.write_bytes(header + bytes(entries) + bytes(payloads))


def _index_resource(resref: str, restype: str, key_path: Path, resource_index: int) -> dict[str, object]:
    return {
        "resref": resref,
        "restype": restype,
        "winner_key": f"{resref}.{restype}",
        "source_id": "base_key",
        "source_kind": "key",
        "physical_path": str(key_path),
        "relative_path": f"data/textures_01.bif/{resref}.{restype}",
        "container_path": "data/textures_01.bif",
        "resource_index": resource_index,
        "is_runtime_winner": True,
        "is_container_member": True,
    }


def _manifest_resource(resref: str, restype: str, class_name: str, route: str) -> dict[str, object]:
    return {
        "resref": resref,
        "restype": restype,
        "class": class_name,
        "recipe": {"route": route},
    }


if __name__ == "__main__":
    unittest.main()
