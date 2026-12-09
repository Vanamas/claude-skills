#!/usr/bin/env python3
"""Deterministic recon for the docs-and-setup-audit skill.

Collects everything that can be answered by code rather than judgment: which
docs exist and how stale they are, what the agent environment contains, and
what changed in the plugin/skill ecosystem since the previous audit. Emits a
single JSON document on stdout.

The model reads this instead of running a dozen ad-hoc shell commands, so every
run starts from the same facts and the interesting tokens get spent on judgment.

Usage:
    python3 <skill-dir>/scripts/inventory.py [--repo PATH]

Nothing in it is stack- or repo-specific, so a repo's own audit skill can reuse
it unchanged.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys
from pathlib import Path

USER_CLAUDE = Path.home() / ".claude"
SNAPSHOT_MARKER = "<!-- inventory-snapshot -->"
AUDIT_GLOB = "audit-docs-and-setup-*.md"


def git(repo: Path, *args: str) -> str:
    """Run a git command, returning stdout stripped. Empty string on any failure."""
    try:
        out = subprocess.run(
            ["git", *args],
            cwd=repo,
            capture_output=True,
            text=True,
            timeout=30,
        )
        return out.stdout.strip() if out.returncode == 0 else ""
    except Exception:
        return ""


def read_json(path: Path) -> dict | list | None:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None


# --------------------------------------------------------------------------
# Docs
# --------------------------------------------------------------------------

def collect_docs(repo: Path) -> list[dict]:
    """Every tracked markdown file, with staleness signals.

    `code_commits_since` is the load-bearing number: how many non-markdown
    commits landed after this doc was last touched. A high count on a doc that
    describes the code is the definition of drift.
    """
    tracked = git(repo, "ls-files", "*.md").splitlines()
    docs = []
    for rel in tracked:
        path = repo / rel
        if not path.is_file():
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except Exception:
            continue

        last_sha = git(repo, "log", "-1", "--format=%H", "--", rel)
        last_date = git(repo, "log", "-1", "--format=%cI", "--", rel)
        days_since = None
        if last_date:
            try:
                when = dt.datetime.fromisoformat(last_date)
                days_since = (dt.datetime.now(dt.timezone.utc) - when).days
            except Exception:
                pass

        code_commits = 0
        if last_sha:
            raw = git(
                repo, "rev-list", "--count", f"{last_sha}..HEAD",
                "--", ".", ":(exclude)*.md",
            )
            code_commits = int(raw) if raw.isdigit() else 0

        docs.append({
            "path": rel,
            "lines": text.count("\n") + 1,
            "bytes": len(text.encode("utf-8")),
            "last_commit_date": last_date or None,
            "days_since_touched": days_since,
            "code_commits_since": code_commits,
        })
    docs.sort(key=lambda d: (-d["code_commits_since"], d["path"]))
    return docs


# --------------------------------------------------------------------------
# Agent environment
# --------------------------------------------------------------------------

def frontmatter_field(path: Path, field: str) -> str | None:
    """Pull one field out of a SKILL.md/agent YAML frontmatter block."""
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except Exception:
        return None
    if not text.startswith("---"):
        return None
    end = text.find("\n---", 3)
    if end == -1:
        return None
    block = text[3:end]
    match = re.search(rf"^{re.escape(field)}:\s*(.+?)(?=\n\S|\Z)", block, re.S | re.M)
    if not match:
        return None
    return " ".join(match.group(1).split())


def collect_skills(root: Path, scope: str) -> list[dict]:
    base = root / "skills"
    if not base.is_dir():
        return []
    found = []
    for entry in sorted(base.iterdir()):
        skill_md = entry / "SKILL.md"
        if not skill_md.is_file():
            continue
        found.append({
            "scope": scope,
            "name": entry.name,
            "path": str(skill_md),
            "description": frontmatter_field(skill_md, "description"),
            "lines": skill_md.read_text(encoding="utf-8", errors="replace").count("\n") + 1,
        })
    return found


def collect_claude_env(repo: Path) -> dict:
    proj = repo / ".claude"

    def listing(sub: str, root: Path) -> list[str]:
        d = root / sub
        return sorted(p.name for p in d.iterdir()) if d.is_dir() else []

    rules = []
    rules_dir = proj / "rules"
    if rules_dir.is_dir():
        for rule in sorted(rules_dir.glob("*.md")):
            text = rule.read_text(encoding="utf-8", errors="replace")
            rules.append({
                "name": rule.name,
                "path": str(rule.relative_to(repo)),
                "lines": text.count("\n") + 1,
                # Backticked paths a rule points at — the auditor checks these resolve.
                "referenced_paths": sorted(set(re.findall(r"`([\w./-]+\.\w+)`", text))),
            })

    hooks = []
    hooks_dir = proj / "hooks"
    if hooks_dir.is_dir():
        for hook in sorted(hooks_dir.iterdir()):
            if hook.is_file():
                hooks.append({
                    "name": hook.name,
                    "path": str(hook.relative_to(repo)),
                    "executable": os.access(hook, os.X_OK),
                })

    return {
        "project": {
            "root": str(proj),
            "exists": proj.is_dir(),
            "rules": rules,
            "skills": collect_skills(proj, "project"),
            "hooks": hooks,
            "agents": listing("agents", proj),
            "commands": listing("commands", proj),
            "settings": read_json(proj / "settings.json"),
            "settings_local_exists": (proj / "settings.local.json").is_file(),
            "claude_md_lines": (
                (repo / "CLAUDE.md").read_text(encoding="utf-8", errors="replace").count("\n") + 1
                if (repo / "CLAUDE.md").is_file() else None
            ),
        },
        "user": {
            "root": str(USER_CLAUDE),
            "skills": collect_skills(USER_CLAUDE, "user"),
            "commands": listing("commands", USER_CLAUDE),
            "settings": read_json(USER_CLAUDE / "settings.json"),
            "claude_md_lines": (
                (USER_CLAUDE / "CLAUDE.md").read_text(encoding="utf-8", errors="replace").count("\n") + 1
                if (USER_CLAUDE / "CLAUDE.md").is_file() else None
            ),
        },
    }


# --------------------------------------------------------------------------
# Ecosystem
# --------------------------------------------------------------------------

def collect_ecosystem() -> dict:
    plugins_dir = USER_CLAUDE / "plugins"
    marketplaces = read_json(plugins_dir / "known_marketplaces.json") or {}
    installed_raw = read_json(plugins_dir / "installed_plugins.json") or {}

    installed = []
    for key, entries in (installed_raw.get("plugins") or {}).items():
        entry = entries[0] if isinstance(entries, list) and entries else {}
        installed.append({
            "id": key,
            "version": entry.get("version"),
            "installed_at": entry.get("installedAt"),
            "last_updated": entry.get("lastUpdated"),
        })
    installed.sort(key=lambda p: p["id"])

    # Every plugin each registered marketplace offers, from its canonical
    # `.claude-plugin/marketplace.json` catalog (the cached `plugins/` dir only
    # holds what was installed, so it under-reports badly). Names only — the
    # scout reads `catalog_path` for descriptions of the few it shortlists,
    # which keeps a 257-entry catalog out of everyone's context.
    available = {}
    catalogs = {}
    mk_root = plugins_dir / "marketplaces"
    if mk_root.is_dir():
        for mk in sorted(mk_root.iterdir()):
            catalog = mk / ".claude-plugin" / "marketplace.json"
            data = read_json(catalog) if catalog.is_file() else None
            if isinstance(data, dict) and isinstance(data.get("plugins"), list):
                available[mk.name] = sorted(
                    p["name"] for p in data["plugins"] if isinstance(p, dict) and p.get("name")
                )
                catalogs[mk.name] = str(catalog)
            else:
                # Non-standard layout (repo without a catalog) — fall back to
                # the cached plugin dirs so the marketplace isn't invisible.
                pdir = mk / "plugins"
                available[mk.name] = (
                    sorted(p.name for p in pdir.iterdir() if p.is_dir()) if pdir.is_dir() else []
                )
                catalogs[mk.name] = None

    return {
        "marketplaces": {
            name: {
                "repo": (meta.get("source") or {}).get("repo"),
                "last_updated": meta.get("lastUpdated"),
            }
            for name, meta in marketplaces.items()
        },
        "installed_plugins": installed,
        "available_plugins": available,
        "catalog_paths": catalogs,
    }


# --------------------------------------------------------------------------
# Previous audit + diff
# --------------------------------------------------------------------------

def audit_dir(repo: Path) -> Path:
    """Where audit reports live. Prefers an existing docs/ tree, because that is
    where a repo's own history usually goes; falls back to .claude/audits/ so a
    repo without a docs/ directory doesn't get one created just for this."""
    for candidate in (repo / "docs", repo / "doc"):
        if candidate.is_dir():
            return candidate
    return repo / ".claude" / "audits"


def load_previous(repo: Path) -> dict:
    reports = []
    for d in {audit_dir(repo), repo / "docs", repo / ".claude" / "audits"}:
        if d.is_dir():
            reports.extend(d.glob(AUDIT_GLOB))
    reports.sort(key=lambda p: p.name)
    if not reports:
        return {"exists": False, "path": None, "snapshot": None}

    latest = reports[-1]
    text = latest.read_text(encoding="utf-8", errors="replace")
    snapshot = None
    idx = text.find(SNAPSHOT_MARKER)
    if idx != -1:
        fence = re.search(r"```json\s*(.*?)```", text[idx:], re.S)
        if fence:
            try:
                snapshot = json.loads(fence.group(1))
            except Exception:
                snapshot = None
    return {
        "exists": True,
        "path": str(latest.relative_to(repo)),
        "snapshot": snapshot,
        "snapshot_parsed": snapshot is not None,
    }


def diff_ecosystem(current: dict, previous: dict | None) -> dict:
    """What appeared since the last audit. None-safe: first run reports nothing new."""
    if not previous:
        return {"first_run": True, "new_plugins_available": [], "new_marketplaces": []}

    prev_avail = previous.get("available_plugins") or {}
    new_avail = []
    for mk, plugins in (current.get("available_plugins") or {}).items():
        known = set(prev_avail.get(mk, []))
        new_avail.extend(f"{p}@{mk}" for p in plugins if p not in known)

    prev_mk = set((previous.get("marketplaces") or {}).keys())
    new_mk = [m for m in (current.get("marketplaces") or {}) if m not in prev_mk]

    return {
        "first_run": False,
        "new_plugins_available": sorted(new_avail),
        "new_marketplaces": sorted(new_mk),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", default=".")
    args = parser.parse_args()

    repo = Path(args.repo).resolve()
    root = git(repo, "rev-parse", "--show-toplevel")
    if root:
        repo = Path(root)

    ecosystem = collect_ecosystem()
    previous = load_previous(repo)
    prev_eco = (previous.get("snapshot") or {}).get("ecosystem") if previous.get("snapshot") else None

    payload = {
        "generated_at": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
        "repo": {
            "root": str(repo),
            "branch": git(repo, "rev-parse", "--abbrev-ref", "HEAD"),
            "head": git(repo, "rev-parse", "--short", "HEAD"),
            "head_date": git(repo, "log", "-1", "--format=%cI"),
            "dirty": bool(git(repo, "status", "--porcelain")),
        },
        "audit_dir": str(audit_dir(repo).relative_to(repo)),
        "docs": collect_docs(repo),
        "claude_env": collect_claude_env(repo),
        "ecosystem": ecosystem,
        "previous_audit": previous,
        "since_last_audit": diff_ecosystem(ecosystem, prev_eco),
    }
    json.dump(payload, sys.stdout, indent=2, ensure_ascii=False)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
