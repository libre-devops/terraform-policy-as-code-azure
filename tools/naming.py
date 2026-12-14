"""Read the Libre DevOps Azure naming convention as one regular expression per azurerm type.

The convention is published as JSON at https://libredevops.org/standards/azure-naming.json and
snapshotted in standards/azure-naming.json. Each Azure resource there carries the anchored pattern
its names must match, its length bounds and the azurerm types that create it, so nothing here
interprets the constructs or restates the convention.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Rule:
    """One Azure resource's naming rule."""

    asset: str
    namespace: str
    construct: str
    example: str
    pattern: str   # anchored, with the length as a lookahead

    def regex_body(self) -> str:
        """The pattern without its leading anchor, to combine with other rules."""
        return self.pattern[1:]


def load_standard(path: Path) -> dict:
    """Read the naming convention's JSON."""
    return json.loads(path.read_text(encoding="utf-8"))


def length_lookahead(min_length: int | None, max_length: int | None) -> str:
    """A lookahead for a length range, or nothing when the convention gives none.

    terraform-compliance takes a single regular expression, so the length goes into it.
    """
    if min_length is None or max_length is None:
        return ""
    return f"(?=.{{{min_length},{max_length}}}$)"


def rule(resource: dict) -> Rule:
    """A resource's rule, its published pattern with its length folded in."""
    lookahead = length_lookahead(resource["min_length"], resource["max_length"])
    return Rule(
        asset=resource["asset"],
        namespace=resource["namespace"],
        construct=resource["construct"],
        example=resource["example"],
        pattern="^" + lookahead + resource["pattern"].removeprefix("^"),
    )


def rules_by_type(standard: dict) -> dict[str, list[Rule]]:
    """Map every azurerm type in the convention to the rules of the resources it creates."""
    by_type: dict[str, list[Rule]] = {}
    for resource in standard["azure_resources"]:
        for tf_type in resource.get("azurerm", []):
            by_type.setdefault(tf_type, []).append(rule(resource))
    return by_type


def type_regex(rules: list[Rule]) -> str:
    """One anchored regular expression accepting a name that fits any of the rules."""
    if len(rules) == 1:
        return rules[0].pattern
    return "^(?:" + "|".join(r.regex_body() for r in rules) + ")"


def name_attribute(standard: dict, tf_type: str) -> str:
    """The argument that holds a type's name: name, unless the convention says otherwise."""
    return standard.get("azurerm_name_attributes", {}).get(tf_type, "name")
