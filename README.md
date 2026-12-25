<div align="center">

<a href="https://libredevops.org">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://libredevops.org/assets/libre-devops-white.png">
    <img alt="Libre DevOps" src="https://libredevops.org/assets/libre-devops-black.png" width="300">
  </picture>
</a>

# Terraform Policy as Code for Azure

Checks for Terraform plans on Azure: naming generated from the Libre DevOps Azure naming
convention, tagging and VM sizes with terraform-compliance, plus Checkov and OPA policies.

[![CI](https://github.com/libre-devops/terraform-policy-as-code-azure/actions/workflows/ci.yml/badge.svg)](https://github.com/libre-devops/terraform-policy-as-code-azure/actions/workflows/ci.yml)
[![License](https://img.shields.io/github/license/libre-devops/terraform-policy-as-code-azure)](./LICENSE)

</div>

---

These policies run against a Terraform plan before anything is applied, so a resource that breaks a
standard is caught in the pipeline rather than in review. The naming features are not written by
hand: they are generated from the [Libre DevOps Azure naming
convention](https://libredevops.org/docs/documents/azure-naming-convention), which is published as
JSON, so they cannot drift from it. CI fails if they do.

---

## What is here

| Folder | What it holds |
|:--|:--|
| [`terraform-compliance/`](./terraform-compliance) | [terraform-compliance](https://terraform-compliance.com/) features: `naming-*.feature`, generated from the naming convention, one per Azure provider namespace; `tagging.feature`; `allowed-vm-sizes.feature` |
| [`standards/`](./standards) | `azure-naming.json`, a snapshot of [the published convention](https://libredevops.org/standards/azure-naming.json) that the naming features are generated from |
| [`tools/`](./tools) | The generator, its tests, and the end-to-end check that runs the features through terraform-compliance |
| [`checkov/`](./checkov) | Custom [Checkov](https://www.checkov.io/) policies in YAML: allowed locations, and naming for a few resource types |
| [`opa/`](./opa) | [OPA](https://www.openpolicyagent.org/) policies in Rego. The naming convention's Rego policies live in [terraform-rego-policies](https://github.com/libre-devops/terraform-rego-policies) |
| [`tests/builds/`](./tests/builds) | Terraform builds the Checkov and OPA policies are tried against |

## Checking a plan's names

terraform-compliance reads the plan as JSON:

```bash
terraform plan -out tfplan
terraform show -json tfplan > plan.json
terraform-compliance -p plan.json -f terraform-compliance
```

Each scenario covers one azurerm resource type and checks the argument that holds its name (`name`
for nearly every type) against an anchored, case-sensitive regular expression built from the
convention:

- The construct, such as `sa${infix}${outfix}${suffix}${numbering}` for a storage account.
- The token rules the convention publishes: a 2-4 letter infix, a region code such as `uks` or `eus2`, an
  approved environment stage and a three-digit number.
- The length range Azure allows for the resource.

The number is optional, as is the short qualifier after the stage (such as `mgt`), as the
convention says. Where one azurerm type creates several of the convention's resources (a Cosmos DB
account of any API, or an internal or external load balancer), a name that follows any of them
passes. Resource types the convention has no entry for are not checked.

## Changing the convention

The convention lives in the website's repository,
[`components/azure-naming-data.ts`](https://github.com/libre-devops/libredevops-dot-org/blob/main/components/azure-naming-data.ts),
where each entry also lists the azurerm types that create it. Change it there. Once the site has
published the change, refresh the snapshot and regenerate the features here:

```bash
just sync-naming
```

Then commit `standards/azure-naming.json` and the changed features together.

## Development

| Recipe | What it does |
|:--|:--|
| `just naming` | Regenerate the naming features from `standards/azure-naming.json` |
| `just sync-naming` | Refresh the snapshot from libredevops.org, then regenerate |
| `just test` | Unit tests, including that every feature matches the standard and every example in the standard follows its own rule |
| `just naming-e2e` | Run the features through terraform-compliance against a plan where every name follows the convention (all must pass) and one where none do (all must fail) |
| `just check` | Everything CI runs |

The tools need Python 3.9 or later, and [uv](https://docs.astral.sh/uv/), which runs a pinned
terraform-compliance for the end-to-end check.

## Contributing

See [CONTRIBUTING.md](./CONTRIBUTING.md).

## Licence

[MIT](./LICENSE)
