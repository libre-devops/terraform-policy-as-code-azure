"""Tests for the naming rules and the generated terraform-compliance features."""

from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import generate_naming_features  # noqa: E402
import naming  # noqa: E402

STANDARD = naming.load_standard(Path(__file__).resolve().parent.parent / "standards" / "azure-naming.json")
RULES = naming.rules_by_type(STANDARD)


def accepts(tf_type: str, name: str) -> bool:
    """Whether the generated check for a type accepts a name, as terraform-compliance applies it."""
    return re.match(naming.type_regex(RULES[tf_type]), name) is not None


class ExamplesTest(unittest.TestCase):
    def test_every_example_follows_its_own_rule(self) -> None:
        for resource in STANDARD["azure_resources"]:
            with self.subTest(resource["asset"]):
                self.assertRegex(resource["example"], naming.rule(resource).pattern)

    def test_the_length_is_checked(self) -> None:
        # dcra-${purpose} matches any purpose, but the name is 3-64 characters.
        association = "azurerm_monitor_data_collection_rule_association"
        self.assertTrue(accepts(association, "dcra-" + "a" * 59))
        self.assertFalse(accepts(association, "dcra-" + "a" * 60))


class RulesTest(unittest.TestCase):
    CASES = [
        ("azurerm_storage_account", "saldouksprd001", True),
        ("azurerm_storage_account", "saldouksprd", True),
        ("azurerm_storage_account", "saldouksprdmgt001", True),
        ("azurerm_storage_account", "stldouksprd01", False),      # the old st prefix and two digits
        ("azurerm_storage_account", "SALDOUKSPRD001", False),     # upper case
        ("azurerm_storage_account", "saldouksprd001x", False),    # trailing text
        ("azurerm_resource_group", "rg-ldo-uks-prd", True),
        ("azurerm_resource_group", "rg-crg-ukw-ppd-mgt", True),
        ("azurerm_resource_group", "rg-ldo-uks-live", False),     # not an approved stage
        ("azurerm_resource_group", "rg-ldo1-uks-prd", False),     # infix is letters only
        ("azurerm_key_vault", "kv-ldo-uks-prd-001", True),
        ("azurerm_key_vault", "kv-ldo-uks-prd-01", False),        # numbering is three digits
        ("azurerm_virtual_network", "vnet-ldo-uks-prd-001", True),
        ("azurerm_virtual_network", "vnet-ldo-uks-prd-0001", False),
        ("azurerm_cosmosdb_account", "cosno-ldo-uks-prd-001", True),   # one type, several entries
        ("azurerm_cosmosdb_account", "cosmon-ldo-uks-prd-001", True),
        ("azurerm_cosmosdb_account", "cosxx-ldo-uks-prd-001", False),
        ("azurerm_windows_virtual_machine_scale_set", "vmsshwuksprd001", True),
        ("azurerm_logic_app_standard", "logic-ldo-uks-prd-001", True),
        ("azurerm_logic_app_workflow", "logic-ldo-uks-prd-001", True),
    ]

    def test_names(self) -> None:
        for tf_type, name, expected in self.CASES:
            with self.subTest(f"{tf_type} {name}"):
                self.assertEqual(accepts(tf_type, name), expected)

    def test_no_pattern_breaks_the_gherkin_string(self) -> None:
        for tf_type, rules in RULES.items():
            with self.subTest(tf_type):
                self.assertNotIn('"', naming.type_regex(rules))

    def test_name_attributes_override_name(self) -> None:
        self.assertEqual(naming.name_attribute(STANDARD, "azurerm_api_management_product"), "product_id")
        self.assertEqual(naming.name_attribute(STANDARD, "azurerm_storage_account"), "name")


class LengthTest(unittest.TestCase):
    def test_lookahead(self) -> None:
        self.assertEqual(naming.length_lookahead(3, 24), "(?=.{3,24}$)")
        self.assertEqual(naming.length_lookahead(None, None), "")


class FeaturesTest(unittest.TestCase):
    def test_features_match_the_standard(self) -> None:
        self.assertEqual(generate_naming_features.main(["--check"]), 0)


if __name__ == "__main__":
    unittest.main()
