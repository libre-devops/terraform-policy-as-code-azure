set shell := ["bash", "-euo", "pipefail", "-c"]

standard_url := "https://libredevops.org/standards/azure-naming.json"

# List the recipes
default:
    @just --list

# Regenerate the naming features from the standard's snapshot
naming:
    python3 tools/generate_naming_features.py

# Refresh the standard's snapshot from libredevops.org, then regenerate the features
sync-naming:
    curl -fsSL "{{ standard_url }}" -o standards/azure-naming.json
    just naming

# Unit tests, including that the features match the standard
test:
    python3 -m unittest discover -s tools -p "test_*.py"

# terraform-compliance on a compliant and a non-compliant plan
naming-e2e:
    tools/naming_e2e.sh

# Every check CI runs
check: test naming-e2e
