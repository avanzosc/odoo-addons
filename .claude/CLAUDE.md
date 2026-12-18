# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in
this repository.

## What this repository is

AvanzOSC's `odoo-addons` repository for **Odoo 18.0**: a flat collection of ~280
independent Odoo addons, one per top-level directory, with no shared Python package.
Each addon has a `__manifest__.py` (`version` of the form `18.0.x.y.z`, `license`
AGPL-3, `author` "AvanzOSC"), and usually `models/`, `views/`, `security/`, `i18n/`,
`tests/` and a `README.rst`. Python files start with
`# Copyright <year> <Name> - AvanzOSC` and the AGPL-3 license line.

Addons depend on Odoo core, on OCA addons (installed from PyPI as `odoo-addon-<name>`)
and on addons in AvanzOSC's other repos (`sale-addons`, `mrp-addons`, `crm-addons`,
`hr-addons`, `project-addons`, `mrp-repair-addons`). Some depend on Odoo Enterprise or
private addons and cannot be tested in CI.

## Lint and format

Pre-commit runs on every commit and follows the OCA setup (`.pre-commit-config.yaml`):
ruff (lint and format, config in `.ruff.toml`, py310, isort sections `odoo` /
`odoo.addons`), pylint-odoo (`.pylintrc` optional checks, `.pylintrc-mandatory`
blocking), prettier with the XML plugin, eslint, the OCA module and `.po` checks, and
whool (generates each addon's `pyproject.toml`).

```bash
pre-commit run --files <addon>/path/to/file.py   # lint specific files
pre-commit run --all-files                       # whole repo (slow)
```

If ruff-format or prettier rewrite files during `git commit`, the commit is aborted:
review the changes, `git add` them again and recommit. `en.po` files are forbidden;
translations go in `i18n/<lang>.po` plus the regenerated `i18n/<addon>.pot`.

## Tests

Tests are Odoo `TransactionCase` classes in `<addon>/tests/`, run through Odoo itself;
there is no standalone test runner:

```bash
# Install the addon with its tests in a scratch database
odoo -c <odoo.conf> -d <test_db> -i <addon> --test-enable --stop-after-init
# Single test class or method (Odoo test tags)
odoo -c <odoo.conf> -d <test_db> -u <addon> --test-tags /<addon>:TestClass.test_method --stop-after-init
```

The `addons_path` must include this repo, the OCA dependencies and the sibling AvanzOSC
repos.

CI (`.github/workflows/test.yml`) runs in the `ghcr.io/oca/oca-ci/py3.10-odoo18.0`
container on PRs to `18.0*` and pushes to `18.0`, and **only tests the addons changed**
in the diff. `.github/scripts/ci_prepare_addons.py` resolves dependencies (this repo →
cloned sibling AvanzOSC repos → Odoo core → OCA wheels via pip), skips addons whose
dependencies cannot be found (Enterprise/private) and exports `TEST_ADDONS` /
`DEP_ADDONS`. The run fails on any `ERROR` or `CRITICAL` line in the Odoo log, not only
on failing tests. To run it for specific addons, use the workflow's manual
`workflow_dispatch` with a comma-separated `addons` list.

## Git conventions

- Work for one addon happens on a branch named `18.0-<addon>`, pushed to a personal
  fork; PRs target `18.0`.
- Commit subjects follow OCA style: `[18.0][TAG] <addon>: <summary>` or
  `[TAG] <addon>: <summary>`, with `TAG` one of `ADD`, `IMP`, `FIX`, `MIG`, `REF`. Use
  `ci` as the scope for workflow changes.
- When a change needs data migration, bump the manifest `version` and add
  `migrations/<version>/pre-migration.py` / `post-migration.py` (usually with
  `openupgradelib`, declared in `external_dependencies`). Odoo only runs scripts for
  versions above the installed one.
