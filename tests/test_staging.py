from __future__ import annotations

import unittest

from nwntex.staging import (
    MISSING_INDEX_ENTRY,
    NEEDS_CONTAINER_BACKEND,
    READY,
    build_stage_plan,
)


class StagingTests(unittest.TestCase):
    def test_build_stage_plan_groups_manifest_selection_by_source(self) -> None:
        index = {
            "schema": 1,
            "project": "test",
            "sources": [
                {"id": "loose", "kind": "loose", "path": "override", "priority": 600, "exists": True},
                {"id": "base_key", "kind": "key", "path": "data/nwn_base.key", "priority": 100, "exists": True},
            ],
            "resources": [
                {
                    "resref": "c_orc",
                    "restype": "dds",
                    "source_id": "loose",
                    "source_kind": "loose",
                    "physical_path": "override/c_orc.dds",
                    "relative_path": "c_orc.dds",
                    "priority": 600,
                    "sha1": "111",
                    "winner_key": "c_orc.dds",
                    "is_runtime_winner": True,
                    "is_container_member": False,
                },
                {
                    "resref": "pmy0_tail001",
                    "restype": "plt",
                    "source_id": "base_key",
                    "source_kind": "key",
                    "physical_path": "data/nwn_base.key",
                    "relative_path": "pmy0_tail001.plt",
                    "priority": 100,
                    "sha1": "222",
                    "winner_key": "pmy0_tail001.plt",
                    "is_runtime_winner": True,
                    "is_container_member": True,
                },
            ],
        }
        manifest = {
            "schema": 1,
            "project": "test",
            "resources": [
                {"resref": "pmy0_tail001", "restype": "plt", "class": "plt_tintable", "recipe": {"route": "manual_special"}},
                {"resref": "c_orc", "restype": "dds", "class": "fixed_opaque", "recipe": {"route": "auto"}},
            ],
        }

        plan = build_stage_plan(index, manifest)

        self.assertEqual([item["resref"] for item in plan["resources"]], ["pmy0_tail001", "c_orc"])
        self.assertEqual([item["stage_state"] for item in plan["resources"]], [NEEDS_CONTAINER_BACKEND, READY])
        self.assertEqual([source["source_id"] for source in plan["sources"]], ["base_key", "loose"])
        self.assertEqual(plan["sources"][0]["enumeration_state"], NEEDS_CONTAINER_BACKEND)
        self.assertEqual(plan["sources"][1]["enumeration_state"], READY)
        self.assertEqual(plan["summary"]["pending_backend_count"], 1)
        self.assertEqual(plan["summary"]["ready_count"], 1)

    def test_build_stage_plan_marks_missing_index_entries(self) -> None:
        index = {"schema": 1, "project": "test", "sources": [], "resources": []}
        manifest = {
            "schema": 1,
            "project": "test",
            "resources": [
                {"resref": "c_orc", "restype": "dds", "class": "fixed_opaque", "recipe": {"route": "auto"}},
            ],
        }

        plan = build_stage_plan(index, manifest)

        self.assertEqual(plan["resources"][0]["stage_state"], MISSING_INDEX_ENTRY)
        self.assertEqual(plan["summary"]["missing_index_count"], 1)
        self.assertEqual(plan["summary"]["resource_count"], 1)


if __name__ == "__main__":
    unittest.main()
