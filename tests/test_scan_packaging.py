from __future__ import annotations

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from nwntex.packaging import build_pack_plan
from nwntex.scan import scan_project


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
