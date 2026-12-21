#!/usr/bin/env python3
"""Prepare the CI environment to test the addons changed in a PR or push.

Only the addons that are changed are tested (testing the 280+ addons of the
repository together is not possible because some of them depend on Odoo
Enterprise or on private addons).

For every addon to test this script:

1. Resolves its dependencies (transitively) in this order:
   this repository, the other avanzosc repositories cloned in --extra-dir,
   Odoo core, and finally OCA addons published on PyPI/OCA wheelhouse
   (``odoo-addon-<name>==<series>.*``), which are pip installed.
2. Installs the python external dependencies of the local addons involved.
3. Skips (with a notice) the addons with dependencies that cannot be found,
   typically Odoo Enterprise or private addons.
4. Writes the Odoo addons_path in $ODOO_RC and exports to $GITHUB_ENV:
   - TEST_ADDONS: addons to install with tests enabled.
   - DEP_ADDONS: their dependencies, installed beforehand without tests.
"""

import argparse
import ast
import os
import subprocess
import sys
from pathlib import Path

ODOO_SERIES = os.environ.get("ODOO_VERSION", "18.0")
CORE_ADDONS_DIRS = [Path("/opt/odoo/addons"), Path("/opt/odoo/odoo/addons")]

# Import name -> pip distribution name, when they differ.
PYTHON_PIP_NAMES = {
    "dateutil": "python-dateutil",
    "yaml": "pyyaml",
    "Crypto": "pycryptodome",
    "OpenSSL": "pyopenssl",
    "PIL": "pillow",
    "magic": "python-magic",
    "slugify": "python-slugify",
    "stdnum": "python-stdnum",
}


def read_manifest(addon_dir):
    manifest = addon_dir / "__manifest__.py"
    if not manifest.is_file():
        return None
    try:
        return ast.literal_eval(manifest.read_text(encoding="utf-8"))
    except (ValueError, SyntaxError) as exc:
        print(f"::warning::Cannot parse {manifest}: {exc}")
        return None


def index_addons(dirs):
    """Return {addon_name: addon_path}, first directory wins."""
    index = {}
    for base in dirs:
        if not base.is_dir():
            continue
        for child in sorted(base.iterdir()):
            if child.name not in index and (child / "__manifest__.py").is_file():
                index[child.name] = child
    return index


def changed_addons(repo_dir, diff_base, explicit):
    if explicit:
        names = [a.strip() for a in explicit.replace(" ", ",").split(",")]
        return sorted({n for n in names if n})
    if not diff_base:
        return []
    out = subprocess.check_output(
        ["git", "diff", "--name-only", diff_base, "HEAD"],
        cwd=repo_dir,
        text=True,
    )
    names = set()
    for line in out.splitlines():
        top = line.split("/", 1)[0]
        if "/" in line and (repo_dir / top / "__manifest__.py").is_file():
            names.add(top)
    return sorted(names)


def pip_install(requirements):
    if not requirements:
        return True
    cmd = [sys.executable, "-m", "pip", "install", "--quiet", *requirements]
    print("+", " ".join(cmd), flush=True)
    return subprocess.call(cmd) == 0


def install_oca_addons(names):
    """pip install OCA addons, return the set of names that could not be installed."""
    reqs = {n: f"odoo-addon-{n}=={ODOO_SERIES}.*" for n in sorted(names)}
    if pip_install(list(reqs.values())):
        return set()
    # Some of them are not published: retry one by one to know which.
    missing = set()
    for name, req in reqs.items():
        if not pip_install([req]):
            missing.add(name)
    return missing


def select_targets(repo_dir, names, notes):
    targets = []
    for name in names:
        manifest = read_manifest(repo_dir / name)
        if manifest is None:
            notes.append(f"`{name}`: not found in this repository, ignored.")
        elif not manifest.get("installable", True):
            notes.append(f"`{name}`: not installable, ignored.")
        else:
            targets.append(name)
    return targets


def dependency_closure(target, local, core):
    """Return (all addons needed by target, the ones not found locally/core)."""
    seen, unknown, stack = set(), set(), [target]
    while stack:
        name = stack.pop()
        if name in seen:
            continue
        seen.add(name)
        if name in core:
            continue
        if name in local:
            stack.extend((read_manifest(local[name]) or {}).get("depends", []))
        else:
            unknown.add(name)
    return seen, unknown


def python_dependencies(names, local, core):
    deps = set()
    for name in names:
        if name in local and name not in core:
            manifest = read_manifest(local[name]) or {}
            ext = manifest.get("external_dependencies", {}).get("python", [])
            deps.update(PYTHON_PIP_NAMES.get(d, d) for d in ext)
    return deps


def write_outputs(repo_dir, extra_dirs, test_addons, notes):
    dep_addons = set()
    for target in test_addons:
        dep_addons.update((read_manifest(repo_dir / target) or {}).get("depends", []))
    dep_addons = sorted(dep_addons - set(test_addons)) or ["base"]

    # Odoo configuration: this repo first so it wins over duplicated addons.
    odoo_rc = os.environ.get("ODOO_RC")
    if odoo_rc:
        paths = [repo_dir, *extra_dirs, CORE_ADDONS_DIRS[0]]
        with open(odoo_rc, "a", encoding="utf-8") as rc:
            rc.write(f"addons_path={','.join(map(str, paths))}\n")

    github_env = os.environ.get("GITHUB_ENV")
    if github_env:
        with open(github_env, "a", encoding="utf-8") as env:
            env.write(f"TEST_ADDONS={','.join(test_addons)}\n")
            env.write(f"DEP_ADDONS={','.join(dep_addons)}\n")

    summary = ["## Addons tested", ""]
    summary += [f"- `{a}`" for a in test_addons] or ["- (none)"]
    if notes:
        summary += ["", "## Notes", ""] + [f"- {n}" for n in notes]
    text = "\n".join(summary) + "\n"
    print(text)
    for note in notes:
        print(f"::notice::{note}")
    step_summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if step_summary:
        with open(step_summary, "a", encoding="utf-8") as fh:
            fh.write(text)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo-dir", default=".")
    parser.add_argument("--extra-dir", action="append", default=[])
    parser.add_argument("--diff-base", default="")
    parser.add_argument("--addons", default="", help="Explicit list of addons to test")
    args = parser.parse_args()

    repo_dir = Path(args.repo_dir).resolve()
    extra_dirs = [Path(d).resolve() for d in args.extra_dir]
    local = index_addons([repo_dir, *extra_dirs])
    core = index_addons(CORE_ADDONS_DIRS)

    notes = []
    names = changed_addons(repo_dir, args.diff_base, args.addons)
    targets = select_targets(repo_dir, names, notes)

    closures, unknown = {}, set()
    for target in targets:
        closures[target], target_unknown = dependency_closure(target, local, core)
        unknown |= target_unknown

    # Unknown addons: try to get them from OCA (pip resolves their own depends).
    missing = install_oca_addons(unknown) if unknown else set()
    if unknown - missing:
        print("Installed from OCA:", ", ".join(sorted(unknown - missing)))

    test_addons, python_deps = [], set()
    for target in targets:
        lacking = sorted(closures[target] & missing)
        if lacking:
            notes.append(
                f"`{target}`: skipped, dependencies not available "
                f"(Enterprise/private?): {', '.join(lacking)}"
            )
            continue
        test_addons.append(target)
        python_deps |= python_dependencies(closures[target], local, core)

    if python_deps and not pip_install(sorted(python_deps)):
        print("::error::Cannot install python external dependencies")
        return 1

    write_outputs(repo_dir, extra_dirs, test_addons, notes)
    return 0


if __name__ == "__main__":
    sys.exit(main())
