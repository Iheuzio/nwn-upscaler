from __future__ import annotations

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import sys
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from nwntex.web.app import create_app


class TestWebApp(unittest.TestCase):
    def setUp(self) -> None:
        self.app = create_app()
        self.app.config["TESTING"] = True
        self.client = self.app.test_client()

    def test_dashboard_returns_200(self) -> None:
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)

    def test_health_endpoint(self) -> None:
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), {"status": "ok"})

    def test_api_status(self) -> None:
        response = self.client.get("/api/status")
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertIn("scan_complete", data)

    def test_api_tools(self) -> None:
        response = self.client.get("/api/tools")
        self.assertEqual(response.status_code, 200)

    def test_scan_page(self) -> None:
        response = self.client.get("/scan/")
        self.assertEqual(response.status_code, 200)

    def test_classify_page(self) -> None:
        response = self.client.get("/classify/")
        self.assertEqual(response.status_code, 200)

    def test_process_page(self) -> None:
        response = self.client.get("/process/")
        self.assertEqual(response.status_code, 200)

    def test_gallery_page(self) -> None:
        response = self.client.get("/gallery/")
        self.assertEqual(response.status_code, 200)

    def test_package_page(self) -> None:
        response = self.client.get("/package/")
        self.assertEqual(response.status_code, 200)

    def test_settings_page(self) -> None:
        response = self.client.get("/settings/")
        self.assertEqual(response.status_code, 200)

    def test_scan_run_endpoint(self) -> None:
        response = self.client.post("/scan/run", json={})
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertIn("status", data)

    def test_classify_run_endpoint(self) -> None:
        response = self.client.post("/classify/run", json={})
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertIn("status", data)

    def test_process_queue_endpoint(self) -> None:
        response = self.client.post("/process/queue", json={"class": "fixed_opaque"})
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertIn("status", data)

    def test_process_progress_endpoint(self) -> None:
        response = self.client.get("/process/progress")
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertIn("total", data)
        self.assertIn("completed", data)
        self.assertIn("progress", data)

    def test_package_plan_endpoint(self) -> None:
        response = self.client.post("/package/plan", json={})
        self.assertIn(response.status_code, [200, 404])

    def test_viewer_page(self) -> None:
        response = self.client.get("/viewer/")
        self.assertEqual(response.status_code, 200)

    def test_viewer_explorer_page(self) -> None:
        response = self.client.get("/viewer/explorer")
        self.assertEqual(response.status_code, 200)

    def test_viewer_resource_not_found(self) -> None:
        response = self.client.get("/viewer/api/resource/nonexistent_resource_12345")
        self.assertEqual(response.status_code, 404)

    def test_viewer_references_endpoint(self) -> None:
        response = self.client.get("/viewer/api/references/test mdl")
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertIn("references", data)

    def test_viewer_index_endpoint(self) -> None:
        response = self.client.get("/viewer/api/index")
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertIn("resources", data)

    def test_viewer_folders_endpoint(self) -> None:
        response = self.client.get("/viewer/api/folders")
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertIn("folders", data)

    def test_viewer_folders_paginated(self) -> None:
        response = self.client.get("/viewer/api/folders?page=1&page_size=50")
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertIn("folders", data)
        self.assertIn("pagination", data)

    def test_viewer_search_endpoint(self) -> None:
        response = self.client.get("/viewer/api/search?q=test")
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertIn("results", data)
        self.assertIn("total", data)

    def test_viewer_prefix_search(self) -> None:
        response = self.client.get("/viewer/api/search?prefix=abc")
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertIn("results", data)

    def test_viewer_folder_tree_endpoint(self) -> None:
        response = self.client.get("/viewer/api/folders/tree")
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertIn("tree", data)

    def test_viewer_sources_endpoint(self) -> None:
        response = self.client.post("/viewer/api/sources", json={"index": "build/index.json"})
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertIn("sources", data)

    def test_viewer_source_browse_endpoint(self) -> None:
        response = self.client.post("/viewer/api/source/test_key/browse?page=1&page_size=10", json={"index": "build/index.json"})
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertIn("resources", data)
        self.assertIn("pagination", data)

    def test_viewer_source_tree_endpoint(self) -> None:
        response = self.client.post("/viewer/api/source/test_key/tree", json={"index": "build/index.json"})
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertIn("tree", data)

    def test_viewer_api_image_endpoint(self) -> None:
        response = self.client.post("/viewer/api/image/test.tga", json={"source_root": "work/source", "processed_root": "work/processed"})
        self.assertIn(response.status_code, [200, 404])

    def test_viewer_api_audio_endpoint(self) -> None:
        response = self.client.post("/viewer/api/audio/test.wav", json={"source_root": "work/source", "processed_root": "work/processed"})
        self.assertIn(response.status_code, [200, 404])

    def test_viewer_api_mdl_endpoint(self) -> None:
        response = self.client.post("/viewer/api/mdl/test.mdl", json={"source_root": "work/source", "processed_root": "work/processed"})
        self.assertIn(response.status_code, [200, 404])


if __name__ == "__main__":
    unittest.main()