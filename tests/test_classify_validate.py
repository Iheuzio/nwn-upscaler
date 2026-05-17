from __future__ import annotations

import unittest

from nwntex.classify import classify_index
from nwntex.validate import validate_manifest


class ClassifyValidateTests(unittest.TestCase):
    def test_classify_routes_plt_to_manual_special(self) -> None:
        index = {
            "schema": 1,
            "project": "test",
            "resources": [
                {
                    "resref": "pmy0_tail001",
                    "restype": "plt",
                    "source_id": "override",
                    "physical_path": "override/pmy0_tail001.plt",
                    "sha1": "abc",
                    "is_runtime_winner": True,
                }
            ],
        }
        taxonomy = {
            "schema": 1,
            "default_class": "review_unknown",
            "classes": {
                "plt_tintable": {"automation": "manual_special", "extensions": [".plt"]},
                "fixed_opaque": {"automation": "auto", "extensions": [".dds", ".tga"], "map_policy": {}},
            },
        }

        manifest = classify_index(index, taxonomy)

        self.assertEqual(manifest["resources"][0]["class"], "plt_tintable")
        self.assertEqual(manifest["resources"][0]["recipe"]["route"], "manual_special")

    def test_validate_rejects_long_or_uppercase_outputs(self) -> None:
        manifest = {
            "schema": 1,
            "resources": [
                {
                    "resref": "c_bad_name_that_is_long",
                    "restype": "dds",
                    "class": "fixed_opaque",
                    "outputs": {"diffuse": "C_BAD_NAME_THAT_IS_LONG.dds"},
                }
            ],
        }

        issues = validate_manifest(manifest)

        self.assertTrue(any("longer than 16" in issue["message"] for issue in issues))
        self.assertTrue(any("lowercase" in issue["message"] for issue in issues))


if __name__ == "__main__":
    unittest.main()
