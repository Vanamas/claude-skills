#!/usr/bin/env python3
"""Print the part of an inventory.py JSON file that one consumer needs.

Lives apart from inventory.py so that a repo's own audit skill can reuse that
script unchanged.

Usage:
    python3 slice_inventory.py <inventory.json> meta|docs|setup|ecosystem|snapshot
"""
import json
import sys


def previous_summary(inv):
    """The previous audit without its snapshot, which only the script itself needs."""
    return {k: v for k, v in inv["previous_audit"].items() if k != "snapshot"}


def skills_only_env(inv):
    """claude_env reduced to its skills: the scout needs no rules, hooks or settings."""
    env = inv["claude_env"]
    return {
        "project": {"skills": env["project"]["skills"]},
        "user": {"skills": env["user"]["skills"]},
    }


def build_slice(inv, area):
    base = {"repo": inv["repo"], "audit_dir": inv["audit_dir"]}
    eco = inv["ecosystem"]
    if area == "meta":
        return {**base, "generated_at": inv["generated_at"], "previous_audit": previous_summary(inv)}
    if area == "docs":
        return {**base, "docs": inv["docs"], "previous_audit": previous_summary(inv)}
    if area == "setup":
        return {
            **base,
            "claude_env": inv["claude_env"],
            "installed_plugins": eco["installed_plugins"],
        }
    if area == "ecosystem":
        return {
            **base,
            "claude_env": skills_only_env(inv),
            "ecosystem": eco,
            "since_last_audit": inv["since_last_audit"],
        }
    if area == "snapshot":
        return {"ecosystem": {k: v for k, v in eco.items() if k != "catalog_paths"}}
    raise ValueError(f"unknown slice: {area}")


def main():
    if len(sys.argv) != 3:
        print(__doc__, file=sys.stderr)
        return 2
    with open(sys.argv[1], encoding="utf-8") as f:
        inventory = json.load(f)
    try:
        json.dump(build_slice(inventory, sys.argv[2]), sys.stdout, indent=2, ensure_ascii=False)
    except ValueError as e:
        print(e, file=sys.stderr)
        return 2
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
