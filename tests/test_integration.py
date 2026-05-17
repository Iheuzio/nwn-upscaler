"""Integration tests for the end-to-end texture processing pipeline."""
from __future__ import annotations

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from nwntex.classify import classify_index
from nwntex.config import load_json, write_json
from nwntex.extract import extract_manifest_sources
from nwntex.gallery import build_gallery
from nwntex.pack_hak import package_hak
from nwntex.packaging import build_pack_plan
from nwntex.process import process_resource
from nwntex.validate import validate_manifest, validate_pack_plan


class IntegrationTests(unittest.TestCase):
    def test_end_to_end_pipeline_flow(self) -> None:
        """Test the complete pipeline from scan to HAK packaging."""
        with TemporaryDirectory() as directory:
            tmp_path = Path(directory)

            # Setup: Create source files
            source_dir = tmp_path / "source"
            source_dir.mkdir()
            (source_dir / "c_orc.dds").write_bytes(b"fake_dds_content")

            # Setup: Create project config
            project = {
                "schema": 1,
                "project": "test_integration",
                "nwn_home": str(tmp_path),
                "sources": [
                    {"id": "test_source", "kind": "loose", "path": "source", "priority": 100},
                ],
                "resource_extensions": [".dds"],
                "packaging": {"hak_size_limit_bytes": 2_147_483_648, "hak_order": ["test.hak"]},
            }

            # Step 1: Scan
            from nwntex.scan import scan_project

            index = scan_project(project)
            self.assertEqual(index["summary"]["resource_count"], 1)

            # Step 2: Classify
            taxonomy = {
                "classes": {
                    "fixed_opaque": {"extensions": [".dds"], "name_contains": ["c_orc"]},
                },
                "default_class": "review_unknown",
                "map_policy": {"fixed_opaque": {"normal": "auto", "roughness": "auto"}},
            }
            manifest = classify_index(index, taxonomy)
            self.assertEqual(len(manifest["resources"]), 1)

            # Step 3: Validate
            issues = validate_manifest(manifest)
            self.assertEqual(len(issues), 0)

            # Step 4: Extract (source files are already loose, so this copies them)
            extract_root = tmp_path / "extracted"
            extract_root.mkdir()
            report = extract_manifest_sources(index, manifest, output_root=extract_root)
            self.assertEqual(report["summary"]["artifact_count"], 1)

            # Step 5: Process
            processed_root = tmp_path / "processed"
            processed_root.mkdir()

            # Create a valid PNG for processing
            from PIL import Image

            img = Image.new("RGBA", (64, 64), (128, 64, 32, 255))
            test_png = extract_root / "c_orc.dds"
            img.save(test_png)

            result = process_resource(
                manifest["resources"][0],
                test_png,
                processed_root,
                target_size=128,
            )
            self.assertEqual(result["status"], "processed")

            # Step 6: Build gallery
            gallery_root = tmp_path / "gallery"
            gallery_root.mkdir()
            gallery_result = build_gallery(
                manifest,
                index,
                source_root=extract_root,
                processed_root=processed_root,
                output_path=gallery_root / "index.html",
            )
            self.assertEqual(gallery_result["item_count"], 1)
            self.assertTrue((gallery_root / "index.html").exists())

            # Step 7: Pack plan
            plan = build_pack_plan(manifest, project)
            self.assertEqual(len(plan["packages"]), 1)

            # Step 8: Validate pack plan
            pack_issues = validate_pack_plan(plan, project["packaging"]["hak_size_limit_bytes"])
            self.assertEqual(len(pack_issues), 0)

    def test_process_resource_with_derived_maps(self) -> None:
        """Test processing generates correct material maps."""
        with TemporaryDirectory() as directory:
            tmp_path = Path(directory)

            # Create test image
            from PIL import Image

            img = Image.new("RGBA", (256, 256), (200, 100, 50, 255))
            source_path = tmp_path / "test_texture.png"
            img.save(source_path)

            manifest_resource = {
                "resref": "test_texture",
                "class": "fixed_opaque",
                "recipe": {"map_policy": {"normal": "auto", "roughness": "auto", "specular": "conservative"}},
            }

            output_root = tmp_path / "output"
            output_root.mkdir()

            result = process_resource(manifest_resource, source_path, output_root, target_size=128)

            self.assertEqual(result["status"], "processed")
            self.assertTrue(result["has_alpha"])

            # Check outputs exist
            output_dir = output_root / "test_texture"
            self.assertTrue((output_dir / "test_texture_refined.png").exists())
            self.assertTrue((output_dir / "test_texture.mtr").exists())

    def test_erf_round_trip(self) -> None:
        """Test ERF container write and read."""
        with TemporaryDirectory() as directory:
            tmp_path = Path(directory)

            # Create test resources
            resources = [
                ("c_test", "dds", b"fake_dds_data"),
                ("t_test", "tga", b"fake_tga_data"),
            ]

            # Write ERF
            erf_path = tmp_path / "test.erf"
            from nwntex.backends.erf import write_erf

            write_erf(erf_path, resources, erf_type="HAK ")

            self.assertTrue(erf_path.exists())

            # Read back
            from nwntex.backends.erf import extract_erf_resource_by_name

            dds_data = extract_erf_resource_by_name(erf_path, "c_test", "dds")
            self.assertEqual(dds_data, b"fake_dds_data")

            tga_data = extract_erf_resource_by_name(erf_path, "t_test", "tga")
            self.assertEqual(tga_data, b"fake_tga_data")


if __name__ == "__main__":
    unittest.main()