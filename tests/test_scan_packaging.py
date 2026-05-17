from __future__ import annotations

import unittest
import struct
from pathlib import Path
from tempfile import TemporaryDirectory

from nwntex.packaging import build_pack_plan
from nwntex.scan import scan_project
from nwntex.backends.bif import read_bif_payload, read_bif_table


class ScanPackagingTests(unittest.TestCase):
    def test_scan_loose_resources_resolves_highest_priority(self) -> None:
        with TemporaryDirectory() as directory:
            tmp_path = Path(directory)
            low = tmp_path / "low"
            high = tmp_path / "high"
            low.mkdir()
            high.mkdir()
            (low / "c_orc.dds").write_bytes(b"low")
            (high / "c_orc.dds").write_bytes(b"high")
            project = {
                "schema": 1,
                "project": "test",
                "nwn_home": str(tmp_path),
                "sources": [
                    {"id": "low", "kind": "loose", "path": "low", "priority": 10},
                    {"id": "high", "kind": "loose", "path": "high", "priority": 20},
                ],
                "resource_extensions": [".dds"],
            }

            index = scan_project(project)
            winners = [item for item in index["resources"] if item["is_runtime_winner"]]

            self.assertEqual(len(winners), 1)
            self.assertEqual(winners[0]["source_id"], "high")

    def test_scan_native_key_members(self) -> None:
        with TemporaryDirectory() as directory:
            tmp_path = Path(directory)
            data = tmp_path / "data"
            data.mkdir()
            key_path = data / "nwn_base.key"
            _write_key_fixture(
                key_path,
                bif_names=["textures_01.bif"],
                resources=[("c_orc", 2033, 0, 7), ("c_tail", 6, 0, 8), ("ignored", 9999, 0, 9)],
            )
            project = {
                "schema": 1,
                "project": "test",
                "nwn_home": str(tmp_path),
                "native_key_scan": True,
                "sources": [
                    {"id": "base_key", "kind": "key", "path": "data/nwn_base.key", "priority": 100},
                ],
                "resource_extensions": [".dds", ".plt", ".key"],
            }

            index = scan_project(project)
            members = [item for item in index["resources"] if item["is_container_member"]]

            self.assertEqual([item["winner_key"] for item in members], ["c_orc.dds", "c_tail.plt"])
            self.assertEqual(members[0]["relative_path"], "textures_01.bif/c_orc.dds")
            self.assertEqual(members[0]["container_path"], "textures_01.bif")
            self.assertEqual(members[0]["container_index"], 0)
            self.assertEqual(members[0]["resource_index"], 7)
            self.assertEqual(index["summary"]["native_key_member_count"], 2)

    def test_scan_ingests_backend_manifest_container_members(self) -> None:
        with TemporaryDirectory() as directory:
            tmp_path = Path(directory)
            data = tmp_path / "data"
            data.mkdir()
            key_path = data / "nwn_base.key"
            key_path.write_bytes(b"key")
            backend_path = tmp_path / "backend.json"
            backend_path.write_text(
                """
{
  "schema": 1,
  "backend": "fixture",
  "resources": [
    {
      "source_id": "base_key",
      "name": "c_orc.dds",
      "relative_path": "textures_01.bif/c_orc.dds",
      "size_bytes": 123,
      "sha1": "abc"
    }
  ]
}
""".strip(),
                encoding="utf-8",
            )
            project = {
                "schema": 1,
                "project": "test",
                "nwn_home": str(tmp_path),
                "sources": [
                    {"id": "base_key", "kind": "key", "path": "data/nwn_base.key", "priority": 100},
                ],
                "resource_extensions": [".dds", ".key"],
            }

            index = scan_project(project, backend_manifest_paths=[backend_path])
            member = next(item for item in index["resources"] if item["winner_key"] == "c_orc.dds")

            self.assertTrue(member["is_container_member"])
            self.assertTrue(member["is_runtime_winner"])
            self.assertEqual(member["source_id"], "base_key")
            self.assertEqual(member["source_kind"], "key")
            self.assertEqual(member["physical_path"], str(key_path))
            self.assertEqual(index["summary"]["container_member_count"], 1)
            self.assertEqual(index["summary"]["backend_manifest_count"], 1)

    def test_scan_accepts_backend_manifest_with_utf8_bom(self) -> None:
        with TemporaryDirectory() as directory:
            tmp_path = Path(directory)
            data = tmp_path / "data"
            data.mkdir()
            (data / "nwn_base.key").write_bytes(b"key")
            backend_path = tmp_path / "backend.json"
            backend_path.write_text(
                '{"schema": 1, "resources": [{"source_id": "base_key", "name": "c_orc.dds"}]}',
                encoding="utf-8-sig",
            )
            project = {
                "schema": 1,
                "project": "test",
                "nwn_home": str(tmp_path),
                "sources": [
                    {"id": "base_key", "kind": "key", "path": "data/nwn_base.key", "priority": 100},
                ],
                "resource_extensions": [".dds", ".key"],
            }

            index = scan_project(project, backend_manifest_paths=[backend_path])

            self.assertTrue(any(item["winner_key"] == "c_orc.dds" for item in index["resources"]))

    def test_backend_member_loses_to_higher_priority_loose_resource(self) -> None:
        with TemporaryDirectory() as directory:
            tmp_path = Path(directory)
            data = tmp_path / "data"
            override = tmp_path / "override"
            data.mkdir()
            override.mkdir()
            (data / "nwn_base.key").write_bytes(b"key")
            (override / "c_orc.dds").write_bytes(b"override")
            backend_path = tmp_path / "backend.json"
            backend_path.write_text(
                '{"schema": 1, "resources": [{"source_id": "base_key", "name": "c_orc.dds"}]}',
                encoding="utf-8",
            )
            project = {
                "schema": 1,
                "project": "test",
                "nwn_home": str(tmp_path),
                "sources": [
                    {"id": "base_key", "kind": "key", "path": "data/nwn_base.key", "priority": 100},
                    {"id": "override", "kind": "loose", "path": "override", "priority": 600},
                ],
                "resource_extensions": [".dds", ".key"],
            }

            index = scan_project(project, backend_manifest_paths=[backend_path])
            winner = next(item for item in index["resources"] if item["winner_key"] == "c_orc.dds" and item["is_runtime_winner"])

            self.assertEqual(winner["source_id"], "override")
            self.assertFalse(winner["is_container_member"])

    def test_scan_dedupes_repeated_backend_manifest_paths(self) -> None:
        with TemporaryDirectory() as directory:
            tmp_path = Path(directory)
            data = tmp_path / "data"
            data.mkdir()
            (data / "nwn_base.key").write_bytes(b"key")
            backend_path = tmp_path / "backend.json"
            backend_path.write_text(
                '{"schema": 1, "resources": [{"source_id": "base_key", "name": "c_orc.dds"}]}',
                encoding="utf-8",
            )
            project = {
                "schema": 1,
                "project": "test",
                "nwn_home": str(tmp_path),
                "backend_manifests": [str(backend_path)],
                "sources": [
                    {"id": "base_key", "kind": "key", "path": "data/nwn_base.key", "priority": 100},
                ],
                "resource_extensions": [".dds", ".key"],
            }

            index = scan_project(project, backend_manifest_paths=[backend_path])
            matching = [item for item in index["resources"] if item["winner_key"] == "c_orc.dds"]

            self.assertEqual(len(matching), 1)
            self.assertEqual(index["summary"]["backend_manifest_count"], 1)

    def test_scan_rejects_backend_manifest_with_unknown_source(self) -> None:
        with TemporaryDirectory() as directory:
            tmp_path = Path(directory)
            backend_path = tmp_path / "backend.json"
            backend_path.write_text(
                '{"schema": 1, "resources": [{"source_id": "missing", "name": "c_orc.dds"}]}',
                encoding="utf-8",
            )
            project = {
                "schema": 1,
                "project": "test",
                "nwn_home": str(tmp_path),
                "sources": [],
                "resource_extensions": [".dds"],
            }

            with self.assertRaises(ValueError):
                scan_project(project, backend_manifest_paths=[backend_path])

    def test_bif_reader_extracts_payload_by_resource_index(self) -> None:
        with TemporaryDirectory() as directory:
            bif_path = Path(directory) / "fixture.bif"
            _write_bif_fixture(bif_path, [(2033, b"dds-payload"), (6, b"plt-payload")])

            table = read_bif_table(bif_path)
            payload = read_bif_payload(bif_path, 1)

            self.assertEqual(table[0]["resource_index"], 0)
            self.assertEqual(table[0]["restype_id"], 2033)
            self.assertEqual(table[0]["size_bytes"], len(b"dds-payload"))
            self.assertEqual(payload, b"plt-payload")

    def test_pack_plan_assigns_materials_to_mtr_hak(self) -> None:
        manifest = {
            "schema": 1,
            "project": "test",
            "resources": [
                {"resref": "c_orc", "restype": "dds", "class": "fixed_opaque"},
                {"resref": "c_orc", "restype": "mtr", "class": "material_metadata"},
            ],
        }
        project = {"packaging": {"hak_order": ["mx_idx.hak", "mx_mtr.hak", "mx_mon_a.hak"]}}

        plan = build_pack_plan(manifest, project)
        packages = {item["name"]: item for item in plan["packages"]}

        self.assertEqual(packages["mx_mon_a.hak"]["resources"], ["c_orc"])
        self.assertEqual(packages["mx_mtr.hak"]["resources"], ["c_orc"])


if __name__ == "__main__":
    unittest.main()


def _write_key_fixture(
    path: Path,
    *,
    bif_names: list[str],
    resources: list[tuple[str, int, int, int]],
) -> None:
    header_size = 64
    file_table_offset = header_size
    file_table_size = len(bif_names) * 12
    name_table_offset = file_table_offset + file_table_size
    encoded_names = [name.encode("utf-8") + b"\x00" for name in bif_names]
    key_table_offset = name_table_offset + sum(len(name) for name in encoded_names)

    header = struct.pack(
        "<4s4sIIIIII32s",
        b"KEY ",
        b"V1  ",
        len(bif_names),
        len(resources),
        file_table_offset,
        key_table_offset,
        0,
        0,
        b"\x00" * 32,
    )
    file_table = bytearray()
    name_offset = name_table_offset
    for name in encoded_names:
        file_table.extend(struct.pack("<IIHH", 0, name_offset, len(name), 0))
        name_offset += len(name)

    key_table = bytearray()
    for resref, restype, bif_index, resource_index in resources:
        resource_id = (bif_index << 20) | resource_index
        key_table.extend(struct.pack("<16sHI", resref.encode("ascii")[:16].ljust(16, b"\x00"), restype, resource_id))

    path.write_bytes(header + bytes(file_table) + b"".join(encoded_names) + bytes(key_table))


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
