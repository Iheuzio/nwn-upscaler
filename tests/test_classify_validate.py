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

    def test_classify_generates_unique_16_char_aux_outputs_for_long_resrefs(self) -> None:
        index = {
            "schema": 1,
            "project": "test",
            "resources": [
                {
                    "resref": "xp1credits_f_10",
                    "restype": "dds",
                    "source_id": "base",
                    "physical_path": "data/nwn_base.key",
                    "sha1": "a",
                    "winner_key": "xp1credits_f_10.dds",
                    "is_runtime_winner": True,
                },
                {
                    "resref": "xp1credits_f_11",
                    "restype": "dds",
                    "source_id": "base",
                    "physical_path": "data/nwn_base.key",
                    "sha1": "b",
                    "winner_key": "xp1credits_f_11.dds",
                    "is_runtime_winner": True,
                },
            ],
        }
        taxonomy = {
            "schema": 1,
            "default_class": "review_unknown",
            "classes": {
                "fixed_opaque": {
                    "automation": "auto",
                    "extensions": [".dds"],
                    "map_policy": {"normal": "auto", "roughness": "auto", "specular": "conservative"},
                }
            },
        }

        manifest = classify_index(index, taxonomy)
        outputs = [resource["outputs"]["normal"] for resource in manifest["resources"]]

        self.assertEqual(len(outputs), len(set(outputs)))
        self.assertTrue(all(len(output.rsplit(".", 1)[0]) <= 16 for output in outputs))

    def test_classify_skips_invalid_resrefs(self) -> None:
        index = {
            "schema": 1,
            "project": "test",
            "resources": [
                {
                    "resref": "valid",
                    "restype": "dds",
                    "source_id": "base",
                    "physical_path": "data/nwn_base.key",
                    "sha1": "a",
                    "winner_key": "valid.dds",
                    "is_runtime_winner": True,
                },
                {
                    "resref": "has space",
                    "restype": "dds",
                    "source_id": "base",
                    "physical_path": "data/nwn_base.key",
                    "sha1": "b",
                    "winner_key": "has space.dds",
                    "is_runtime_winner": True,
                },
            ],
        }
        taxonomy = {
            "schema": 1,
            "default_class": "review_unknown",
            "classes": {
                "fixed_opaque": {
                    "automation": "auto",
                    "extensions": [".dds"],
                    "map_policy": {},
                }
            },
        }

        manifest = classify_index(index, taxonomy)

        self.assertEqual([resource["resref"] for resource in manifest["resources"]], ["valid"])

    def test_classify_name_prefix_and_suffix_rules_are_ordered(self) -> None:
        taxonomy = {
            "schema": 1,
            "default_class": "review_unknown",
            "classes": {
                "vfx_or_procedural": {
                    "automation": "manual_special",
                    "extensions": [".dds"],
                    "match": "any",
                    "name_prefixes": ["vfx_"],
                    "name_contains": ["smoke"],
                    "map_policy": {},
                },
                "existing_material_stack": {
                    "automation": "review",
                    "extensions": [".dds"],
                    "name_suffixes": ["_n"],
                    "map_policy": {},
                },
                "fixed_opaque": {"automation": "auto", "extensions": [".dds"], "map_policy": {}},
            },
        }
        index = {
            "schema": 1,
            "project": "test",
            "resources": [
                _resource("vfx_fire", "dds"),
                _resource("spell_smoke", "dds"),
                _resource("c_orc_n", "dds"),
                _resource("c_orc", "dds"),
            ],
        }

        manifest = classify_index(index, taxonomy)
        classes = {resource["resref"]: resource["class"] for resource in manifest["resources"]}

        self.assertEqual(classes["vfx_fire"], "vfx_or_procedural")
        self.assertEqual(classes["spell_smoke"], "vfx_or_procedural")
        self.assertEqual(classes["c_orc_n"], "existing_material_stack")
        self.assertEqual(classes["c_orc"], "fixed_opaque")

    def test_eye_emissive_outputs_illumination_only_when_policy_allows(self) -> None:
        taxonomy = {
            "schema": 1,
            "default_class": "review_unknown",
            "classes": {
                "eye_emissive": {
                    "automation": "review",
                    "extensions": [".dds"],
                    "name_contains": ["eye"],
                    "map_policy": {"illumination": "conservative", "normal": "skip"},
                },
                "fixed_opaque": {"automation": "auto", "extensions": [".dds"], "map_policy": {}},
            },
        }

        manifest = classify_index({"schema": 1, "project": "test", "resources": [_resource("dragon_eye", "dds")]}, taxonomy)

        self.assertEqual(manifest["resources"][0]["class"], "eye_emissive")
        self.assertIn("illumination", manifest["resources"][0]["outputs"])
        self.assertNotIn("normal", manifest["resources"][0]["outputs"])


if __name__ == "__main__":
    unittest.main()


def _resource(resref: str, restype: str) -> dict[str, object]:
    return {
        "resref": resref,
        "restype": restype,
        "source_id": "base",
        "physical_path": "data/nwn_base.key",
        "sha1": "a",
        "winner_key": f"{resref}.{restype}",
        "is_runtime_winner": True,
    }
