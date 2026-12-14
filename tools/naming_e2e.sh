#!/usr/bin/env bash
# Run the generated naming features through terraform-compliance against two plans: one where every
# azurerm type in the standard is named after its entry's example (every scenario must pass), and
# one where every name breaks the convention (every scenario must fail).
set -euo pipefail

TERRAFORM_COMPLIANCE_VERSION="${TERRAFORM_COMPLIANCE_VERSION:-1.17.2}"
root="$(cd "$(dirname "$0")/.." && pwd)"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT

mkdir -p "$work/features"
cp "$root"/terraform-compliance/naming-*.feature "$work/features/"
python3 "$root/tools/naming_plans.py" "$work"

compliance() {
  uv run --quiet --no-project --with "terraform-compliance==${TERRAFORM_COMPLIANCE_VERSION}" \
    terraform-compliance --no-ansi -f "$work/features" -p "$1"
}

compliance "$work/good.json" > "$work/good.out" || { cat "$work/good.out"; echo "the compliant plan failed" >&2; exit 1; }
grep -E '^[0-9]+ scenarios' "$work/good.out"

if compliance "$work/bad.json" > "$work/bad.out"; then
  echo "the non-compliant plan passed" >&2
  exit 1
fi
scenarios="$(grep -E '^[0-9]+ scenarios' "$work/bad.out")"
echo "$scenarios"
[[ "$scenarios" =~ \(0\ passed ]] || { echo "some scenarios passed a name that breaks the convention" >&2; exit 1; }
