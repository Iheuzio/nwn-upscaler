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
            self.assertEqual(report["summary"]["skipped_count"], 0)
            self.assertEqual((root / "work" / "c_orc.dds").read_bytes(), b"dds-payload")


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


if __name__ == "__main__":
    unittest.main()
