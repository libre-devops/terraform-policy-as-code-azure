"""Write Terraform plan JSON fixtures for the naming features: one compliant, one not.

Usage: python tools/naming_plans.py OUT_DIR

good.json has a resource of every azurerm type in the standard, named after its entry's example, so
terraform-compliance must pass it. bad.json has the same resources with names that break the
convention, so every scenario must fail.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import naming  # noqa: E402

PROVIDER = "registry.terraform.io/hashicorp/azurerm"
BAD_NAME = "Not_A Convention-Name!"


def plan(resources: list[tuple[str, str, str]]) -> dict:
    """A minimal plan JSON, as terraform show -json writes it, for (type, attribute, value) triples."""
    planned, changes, config = [], [], []
    for index, (tf_type, attribute, value) in enumerate(resources):
        address = f"{tf_type}.r{index}"
        common = {"address": address, "mode": "managed", "type": tf_type, "name": f"r{index}"}
        planned.append({**common, "provider_name": PROVIDER, "values": {attribute: value}})
        changes.append({**common, "provider_name": PROVIDER,
                        "change": {"actions": ["create"], "before": None, "after": {attribute: value}, "after_unknown": {}}})
        config.append({**common, "provider_config_key": "azurerm", "expressions": {attribute: {"constant_value": value}}})
    return {
        "format_version": "1.2",
        "terraform_version": "1.17.3",
        "planned_values": {"root_module": {"resources": planned}},
        "resource_changes": changes,
        "configuration": {
            "provider_config": {"azurerm": {"name": "azurerm", "full_name": PROVIDER}},
            "root_module": {"resources": config},
        },
    }


def main(out: Path) -> None:
    """Write good.json and bad.json for the standard's snapshot."""
    standard = naming.load_standard(Path(__file__).resolve().parent.parent / "standards" / "azure-naming.json")
    good, bad = [], []
    for tf_type, rules in sorted(naming.rules_by_type(standard).items()):
        attribute = naming.name_attribute(standard, tf_type)
        good.append((tf_type, attribute, rules[0].example))
        bad.append((tf_type, attribute, BAD_NAME))
    out.mkdir(parents=True, exist_ok=True)
    # One line, as terraform show -json writes it: terraform-compliance reads a longer file as
    # setup-terraform wrapper output and keeps only its second line.
    (out / "good.json").write_text(json.dumps(plan(good)) + "\n", encoding="utf-8")
    (out / "bad.json").write_text(json.dumps(plan(bad)) + "\n", encoding="utf-8")
    print(f"naming plans: {len(good)} resources each -> {out}/good.json, {out}/bad.json")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
