#!/usr/bin/env python3
"""Report on a repository's git worktrees and move finished ones to the Trash.

Subcommands:
  report          read-only (apart from `git fetch`); classifies every worktree
  remove          moves chosen worktrees to the Trash, re-checking each one first
  slim            moves only regenerable build output of chosen worktrees to the Trash
  prune-branches  deletes local branches whose work is proven merged

Nothing is deleted permanently: disk space comes back when the user empties the Trash.
Only the standard library is used; `gh` is optional and only adds PR evidence.
"""
from __future__ import annotations

import argparse
import concurrent.futures as futures
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

SAFE, REVIEW, KEEP, POOL, STALE = "safe", "review", "keep", "pool", "stale-entry"

# Ignored paths with these names can be rebuilt, so losing them costs only time.
REGENERABLE = {
    ".build", ".cxx", ".dart_tool", ".DS_Store", ".externalNativeBuild", ".gradle", ".idea",
    ".kotlin", ".next", ".pytest_cache", ".swiftpm", ".venv", "__pycache__", "build", "captures",
    "coverage", "DerivedData", "dist", "kotlin-js-store", "node_modules", "out", "Pods", "target",
    "venv", "xcuserdata",
}
# Ignored files every agent worktree carries; per-checkout tool config, not anybody's work.
NOT_WORK = {".claude/settings.local.json", ".firebase/"}
# Processes that touch every file on the disk and say nothing about a worktree being in use.
NOISE_PROCESSES = re.compile(r"^(lsof|mds|mds_stores|mdworker|mdworker_shared|fseventsd|backupd|bird|fileproviderd)")
WORKTREE_PARENTS = (".claude/worktrees", ".worktrees", "worktrees")
SECONDS_PER_DAY = 86400
GIT_TIMEOUT_SECONDS = 120
PR_FETCH_LIMIT = "3000"
PARALLEL_WORKERS = 8
IGNORED_SAMPLE_LIMIT = 5
UNTRACKED_SAMPLE_LIMIT = 3
CONTEXT_MAX_AGE_SECONDS = 30


def run(cmd, cwd=None, check=False, timeout=GIT_TIMEOUT_SECONDS):
    """Runs a command and returns stdout, or None when it fails and `check` is off."""
    try:
        done = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired) as error:
        if check:
            raise SystemExit(f"{' '.join(cmd)}: {error}")
        return None
    if done.returncode != 0:
        if check:
            raise SystemExit(f"{' '.join(cmd)}: {done.stderr.strip()}")
        return None
    return done.stdout


def git(repo, *args, check=False):
    return run(["git", "--no-optional-locks", "-C", str(repo), *args], check=check)


def git_ok(repo, *args):
    return git(repo, *args) is not None


def real(path):
    return os.path.realpath(path)


def is_under(path, parent):
    return path == parent or path.startswith(parent.rstrip("/") + "/")


# ---------------------------------------------------------------- collecting facts

def list_worktrees(repo):
    entries, entry = [], {}
    for line in git(repo, "worktree", "list", "--porcelain", check=True).splitlines():
        if not line:
            if entry:
                entries.append(entry)
            entry = {}
            continue
        key, _, value = line.partition(" ")
        if key == "worktree":
            entry["path"] = value
        elif key == "HEAD":
            entry["head"] = value
        elif key == "branch":
            entry["branch"] = value.removeprefix("refs/heads/")
        elif key in ("detached", "bare"):
            entry[key] = True
        elif key in ("locked", "prunable"):
            entry[key] = value or True
    if entry:
        entries.append(entry)
    for index, item in enumerate(entries):
        item["is_main"] = index == 0
    return entries


def find_base(repo, explicit):
    candidates = [explicit] if explicit else []
    symbolic = git(repo, "symbolic-ref", "--quiet", "--short", "refs/remotes/origin/HEAD")
    if symbolic:
        candidates.append(symbolic.strip())
    candidates += ["origin/main", "origin/master", "main", "master"]
    for ref in candidates:
        if git_ok(repo, "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}"):
            return ref
    raise SystemExit("No base branch found; pass --base.")


def load_prs(repo, prs_json):
    """Returns PR records, or None when no forge data is available."""
    if prs_json:
        return json.loads(Path(prs_json).read_text())
    if not shutil.which("gh"):
        return None
    out = run(["gh", "pr", "list", "--state", "all", "--limit", PR_FETCH_LIMIT, "--json",
               "number,state,title,isDraft,reviewDecision,updatedAt,headRefName,headRefOid,baseRefName,mergedAt,createdAt"], cwd=repo)
    return json.loads(out) if out else None


def load_sessions(path):
    if not path:
        return None
    data = json.loads(Path(path).read_text())
    sessions = {}
    for item in data:
        if item.get("cwd"):
            sessions.setdefault(real(item["cwd"]), []).append(item)
    return sessions


def open_processes():
    """Maps each open file to the processes holding it. lsof is one call for the whole machine."""
    out = run(["lsof", "-n", "-P", "-Fpcn"], timeout=GIT_TIMEOUT_SECONDS)
    if out is None:
        return None
    me, pid, command, found = str(os.getpid()), None, None, {}
    for line in out.splitlines():
        tag, value = line[:1], line[1:]
        if tag == "p":
            pid = value
        elif tag == "c":
            command = value
        elif tag == "n" and value.startswith("/") and pid != me and not NOISE_PROCESSES.match(command or ""):
            found.setdefault(value, set()).add(f"{command}({pid})")
    return found


def size_kb(path):
    out = run(["du", "-sk", str(path)], timeout=GIT_TIMEOUT_SECONDS * 3)
    return int(out.split()[0]) if out else 0


def same_as_main(entry, path, main_path):
    """A file identical to the main checkout's copy (local.properties, .env) is not unique work."""
    mine, theirs = Path(path, entry), Path(main_path, entry)
    if not mine.is_file() or not theirs.is_file():
        return False
    try:
        return mine.stat().st_size == theirs.stat().st_size and mine.read_bytes() == theirs.read_bytes()
    except OSError:
        return False


def is_regenerable(entry):
    name = entry.rstrip("/").rsplit("/", 1)[-1]
    return name in REGENERABLE or name.startswith("build-") or name.endswith(".iml")


def deepest_worktree(path, canonical_paths):
    """Worktrees nest inside the main checkout, so a path belongs to the longest match only."""
    matches = [w for w in canonical_paths if is_under(path, w)]
    return max(matches, key=len, default=None)


def attribute_processes(open_files, canonical_paths):
    if open_files is None:
        return None
    by_worktree = {}
    for name, processes in open_files.items():
        owner = deepest_worktree(name, canonical_paths)
        if owner:
            by_worktree.setdefault(owner, set()).update(processes)
    return by_worktree


def read_status(path, main_path):
    """Sorts `git status` into dirty files and two kinds of ignored files."""
    out = git(path, "status", "--porcelain", "--ignored", "--untracked-files=normal")
    if out is None:
        return None
    tracked, untracked, regenerable, ignored_other = [], [], [], []
    for line in out.splitlines():
        code, entry = line[:2], line[3:].strip('"')
        if code == "??":
            untracked.append(entry)
        elif code != "!!":
            tracked.append(entry.split(" -> ")[-1])
        elif is_regenerable(entry):
            regenerable.append(entry)
        elif entry not in NOT_WORK and not same_as_main(entry, path, main_path):
            ignored_other.append(entry)
    return tracked, untracked, regenerable, ignored_other


def last_activity(path, dirty, sessions):
    """Newest of: HEAD moved, a dirty file changed, the owning session did something."""
    stamps = []
    for spec in ("logs/HEAD", "HEAD"):
        out = git(path, "rev-parse", "--git-path", spec)
        if out:
            try:
                stamps.append(os.path.getmtime(Path(path, out.strip())))
            except OSError:
                pass
    for entry in dirty:
        try:
            stamps.append(os.path.getmtime(Path(path, entry)))
        except OSError:
            pass
    for session in sessions:
        stamp = session.get("lastActivityAt")
        if stamp:
            stamps.append(dt.datetime.fromisoformat(stamp.replace("Z", "+00:00")).timestamp())
    return max(stamps) if stamps else None


def owner_of(path):
    if "/.claude/worktrees/" in path:
        return "claude-agent" if path.rsplit("/", 1)[-1].startswith("agent-") else "claude-app"
    if "/.superset/" in path:
        return "superset"
    if path.startswith(("/private/tmp/", "/tmp/")):
        return "tmp"
    return "other"


def merge_evidence(repo, item, base, prs):
    """Names the proof that this HEAD's work reached its destination, or None."""
    head = item["head"]
    if item["ahead"] == 0:
        return "no commits beyond base"
    for pr in prs or []:
        if pr.get("state") == "MERGED" and pr.get("headRefOid") == head:
            return f"PR #{pr['number']} merged at exactly this commit"
    for pr in prs or []:
        same_branch = item.get("branch") and pr.get("headRefName") == item["branch"]
        if same_branch and pr.get("state") == "MERGED" and git_ok(repo, "merge-base", "--is-ancestor", head, pr["headRefOid"]):
            return f"PR #{pr['number']} merged; this commit is part of it"
    cherry = git(repo, "cherry", base, head)
    if cherry is not None and cherry.strip() and not any(l.startswith("+") for l in cherry.splitlines()):
        return "every commit already in base (same patch)"
    merged_tree = git(repo, "merge-tree", "--write-tree", base, head)
    base_tree = git(repo, "rev-parse", f"{base}^{{tree}}")
    if merged_tree and base_tree and merged_tree.split()[0] == base_tree.strip():
        return "merging it into base changes nothing (squash)"
    return None


def related_pr(item, prs):
    """Latest PR on this branch or commit; a reused branch name can carry several."""
    matches = [pr for pr in prs or [] if pr.get("headRefOid") == item["head"]
               or (item.get("branch") and pr.get("headRefName") == item["branch"])]
    return max(matches, key=lambda pr: pr.get("createdAt") or "", default=None)


def worktree_age(path, now):
    """Days since `git worktree add`: the birth of its folder inside .git."""
    out = git(path, "rev-parse", "--absolute-git-dir")
    try:
        info = os.stat(out.strip())
    except (AttributeError, OSError):
        return None
    born = getattr(info, "st_birthtime", None)
    return None if born is None else round((now - born) / SECONDS_PER_DAY, 1)


def describe_topic(repo, item, base):
    """What the worktree is about: the session's title, the PR's, the last own commit, the branch."""
    titles = [s.get("title") for s in item["sessions"] if s.get("title")]
    if titles:
        return titles[0]
    if item["pr"] and item["pr"].get("title"):
        return item["pr"]["title"]
    if item["ahead"]:
        subject = git(repo, "log", "-1", "--no-merges", "--format=%s", f"{base}..{item['head']}")
        if subject and subject.strip():
            return subject.strip()
    return item.get("branch") or "no topic of its own (detached, no commits)"


def describe_state(item):
    parts = []
    pr = item["pr"]
    if pr:
        label = {"MERGED": "merged", "OPEN": "open", "CLOSED": "closed unmerged"}.get(pr["state"], pr["state"])
        parts.append(f"PR #{pr['number']} {label}")
        if pr["state"] == "OPEN":
            if pr.get("isDraft"):
                parts.append("draft")
            if pr.get("reviewDecision"):
                parts.append(pr["reviewDecision"].lower().replace("_", " "))
    else:
        parts.append("no PR")
    if item["ahead"] == 0:
        parts.append("no commits of its own")
    elif item["evidence"]:
        parts.append("work landed")
    elif item["ahead"]:
        parts.append(f"{item['ahead']} commits not in base")
    if item["unpushed"]:
        parts.append(f"{item['unpushed']} only local")
    if item["tracked"]:
        parts.append(f"{len(item['tracked'])} uncommitted")
    if item["untracked"]:
        parts.append(f"{len(item['untracked'])} untracked")
    return ", ".join(parts)


def forgotten_signal(item, ctx):
    """Why this looks like work somebody started and left, or None. Status does not matter here:
    an open PR is kept, yet a month of silence on it is exactly what the user wants to hear about."""
    idle = item.get("idle_days")
    busy = item.get("processes") or any(s.get("isRunning") for s in item["sessions"])
    if item["is_main"] or busy or item.get("locked") or idle is None or idle < ctx["forgotten_days"]:
        return None
    if ctx["current"] == real(item["path"]):
        return None
    pr = item["pr"]
    if pr and pr["state"] == "OPEN":
        return f"PR #{pr['number']} open and silent"
    if not item["evidence"] and pr and pr["state"] == "CLOSED":
        return f"PR #{pr['number']} closed unmerged; the work never landed"
    if not item["evidence"]:
        return f"{item['ahead']} commits never reached base and no PR is open"
    if item["tracked"]:
        return f"{len(item['tracked'])} uncommitted changes left behind"
    if item["untracked"]:
        sample = ", ".join(item["untracked"][:UNTRACKED_SAMPLE_LIMIT])
        return f"untracked files left behind: {sample}"
    return None


def inspect(repo, item, ctx):
    path = item["path"]
    canonical = real(path)
    item.update(owner=owner_of(path), name=path.rsplit("/", 1)[-1], exists=os.path.isdir(path))
    item["sessions"] = (ctx["sessions"] or {}).get(canonical, [])
    if not item["exists"]:
        return item

    status = read_status(path, ctx["main"])
    if status is None:
        item["error"] = "git status failed"
        return item
    item["tracked"], item["untracked"], regenerable, ignored_other = status
    item["regenerable"] = regenerable
    item["size_kb"] = size_kb(path)
    item["regenerable_kb"] = sum(size_kb(Path(path, e)) for e in regenerable)
    item["ignored_other"] = [{"path": e, "kb": size_kb(Path(path, e))} for e in ignored_other]

    item["ahead"] = int(git(repo, "rev-list", "--count", f"{ctx['base']}..{item['head']}") or 0)
    item["unpushed"] = int(git(repo, "rev-list", "--count", item["head"], "--not", "--remotes") or 0)
    item["evidence"] = merge_evidence(repo, item, ctx["base"], ctx["prs"])
    pr = related_pr(item, ctx["prs"])
    item["pr"] = {key: pr.get(key) for key in ("number", "state", "baseRefName", "title", "isDraft", "reviewDecision")} if pr else None
    item["age_days"] = worktree_age(path, ctx["now"])
    item["about"] = describe_topic(repo, item, ctx["base"])
    item["state"] = describe_state(item)

    activity = last_activity(path, item["tracked"] + item["untracked"], item["sessions"])
    item["idle_days"] = None if activity is None else round((ctx["now"] - activity) / SECONDS_PER_DAY, 1)
    if ctx["processes"] is None:
        item["processes"] = None
    else:
        item["processes"] = sorted(ctx["processes"].get(canonical, ()))
    return item


def classify(item, ctx):
    """Sets status and reasons. KEEP reasons block removal outright; REVIEW needs a human."""
    if not item["exists"] or item.get("prunable"):
        item.update(status=STALE, reasons=["directory is gone; `git worktree prune` clears it"])
        return
    if item.get("error"):
        item.update(status=REVIEW, reasons=[item["error"]])
        return

    keep = []
    if item["is_main"]:
        keep.append("main checkout")
    if ctx["current"] == real(item["path"]):
        keep.append("this session runs here")
    if item.get("locked"):
        keep.append("locked" + (f": {item['locked']}" if isinstance(item["locked"], str) else ""))
    if item["pr"] and item["pr"]["state"] == "OPEN":
        keep.append(f"PR #{item['pr']['number']} is open")
    if any(s.get("isRunning") for s in item["sessions"]):
        keep.append("a session is running here")
    if item["processes"]:
        keep.append("in use by " + ", ".join(item["processes"][:3]))
    idle = item["idle_days"]
    if idle is not None and idle < ctx["min_idle_days"]:
        keep.append(f"active {idle} days ago")
    if keep:
        item.update(status=KEEP, reasons=keep)
        return

    risks = []
    if item["tracked"]:
        risks.append(f"{len(item['tracked'])} uncommitted changes")
    if item["untracked"]:
        risks.append(f"{len(item['untracked'])} untracked files")
    if item["ignored_other"]:
        sample = ", ".join(e["path"] for e in item["ignored_other"][:IGNORED_SAMPLE_LIMIT])
        risks.append(f"ignored files that are not build output: {sample}")
    if not item["evidence"]:
        if item.get("detached") and item["ahead"]:
            risks.append(f"detached with {item['ahead']} commits not in base")
        elif item["unpushed"]:
            risks.append(f"{item['unpushed']} commits exist only locally")
        elif item["pr"] and item["pr"]["state"] == "CLOSED":
            risks.append(f"PR #{item['pr']['number']} was closed without merging")
        else:
            risks.append("no proof it was merged (commits are on the remote)")
    if risks:
        item.update(status=REVIEW, reasons=risks)
        return

    pool_like = (item["owner"] == "claude-app" and item.get("detached") and item["ahead"] == 0
                 and not item["sessions"])
    if pool_like and ctx["sessions"] is not None:
        item.update(status=POOL, reasons=["idle checkout in the app's reuse pool; the app reaps it"])
        return
    item.update(status=SAFE, reasons=[item["evidence"]])


def find_orphans(main_path, known):
    """Directories in the usual worktree folders that git no longer knows about."""
    orphans = []
    for parent in WORKTREE_PARENTS:
        folder = Path(main_path, parent)
        if not folder.is_dir():
            continue
        for child in sorted(folder.iterdir()):
            if child.is_dir() and real(child) not in known:
                orphans.append({"path": str(child), "size_kb": size_kb(child)})
    return orphans


def find_merged_branches(repo, base, prs, checked_out):
    """Local branches without a worktree whose tip is in base or was merged through a PR."""
    merged_oids = {pr["headRefOid"]: pr["number"] for pr in prs or [] if pr.get("state") == "MERGED"}
    out = git(repo, "for-each-ref", "refs/heads", "--format=%(refname:short) %(objectname)") or ""
    in_base = set((git(repo, "for-each-ref", "refs/heads", "--merged", base, "--format=%(refname:short)") or "").split())
    base_name = base.rsplit("/", 1)[-1]
    branches = []
    for line in out.splitlines():
        name, oid = line.rsplit(" ", 1)
        if name in checked_out or name == base_name:
            continue
        if name in in_base:
            branches.append({"name": name, "oid": oid, "evidence": "tip is in base"})
        elif oid in merged_oids:
            branches.append({"name": name, "oid": oid, "evidence": f"PR #{merged_oids[oid]} merged"})
    return branches


def make_context(repo, worktrees, args):
    canonical = [real(w["path"]) for w in worktrees]
    return {
        "base": find_base(repo, args.base), "prs": load_prs(repo, args.prs_json),
        "sessions": load_sessions(args.sessions), "main": worktrees[0]["path"], "now": time.time(),
        "current": deepest_worktree(real(os.getcwd()), canonical), "min_idle_days": args.min_idle_days,
        "forgotten_days": getattr(args, "forgotten_days", 0),
        "processes": attribute_processes(open_processes(), canonical),
    }


def build_report(args):
    start = git(args.repo, "rev-parse", "--show-toplevel", check=True).strip()
    fetched = args.no_fetch or git_ok(start, "fetch", "--quiet", "--prune", "origin")
    worktrees = list_worktrees(start)
    repo = main = worktrees[0]["path"]
    ctx = make_context(repo, worktrees, args)
    prs, sessions = ctx["prs"], ctx["sessions"]
    with futures.ThreadPoolExecutor(PARALLEL_WORKERS) as pool:
        worktrees = list(pool.map(lambda w: inspect(repo, w, ctx), worktrees))
    for item in worktrees:
        classify(item, ctx)
        item["forgotten"] = forgotten_signal(item, ctx) if item["exists"] and not item.get("error") else None
    # du counted worktrees nested in the main checkout twice.
    nested = sum(w.get("size_kb", 0) for w in worktrees if not w["is_main"] and is_under(real(w["path"]), real(main)))
    worktrees[0]["size_kb"] = max(worktrees[0].get("size_kb", 0) - nested, 0)
    worktrees.sort(key=lambda w: (-w.get("size_kb", 0), w["path"]))
    for number, item in enumerate(worktrees, 1):
        item["id"] = number

    checked_out = {w["branch"] for w in worktrees if w.get("branch")}
    warnings = []
    if not fetched:
        warnings.append("git fetch failed: merge evidence may be out of date")
    if prs is None:
        warnings.append("no PR data (gh missing or not a GitHub repo): squash merges may land in review")
    if sessions is None:
        warnings.append("no session data: a session that is idle now could still own a worktree")
    if ctx["processes"] is None:
        warnings.append("lsof failed: worktrees in use by a process were not detected")
    disk = shutil.disk_usage(main)
    return {
        "repo": repo, "base": ctx["base"], "generated_at": dt.datetime.now().isoformat(timespec="seconds"),
        "free_kb": disk.free // 1024, "warnings": warnings, "worktrees": worktrees,
        "orphans": find_orphans(main, {real(w["path"]) for w in worktrees}),
        "merged_branches": find_merged_branches(repo, ctx["base"], prs, checked_out),
    }


# ---------------------------------------------------------------- rendering

def human(kb):
    kb = kb or 0
    if kb >= 1024 * 1024:
        return f"{kb / (1024 * 1024):.1f} GB"
    return f"{kb / 1024:.0f} MB" if kb >= 1024 else f"{kb} KB"


def days(item):
    return "?" if item.get("idle_days") is None else f"{abs(item['idle_days']):.0f} d"


def table(items, sort, limit=None):
    keys = {"size": lambda w: -w.get("size_kb", 0), "age": lambda w: -(w.get("idle_days") or 0)}
    ordered = sorted(items, key=keys[sort])
    shown = ordered[:limit] if limit else ordered
    lines = ["| # | worktree | branch | size | idle | why |", "|---|---|---|---|---|---|"]
    for w in shown:
        branch = w.get("branch") or "(detached)"
        lines.append(f"| {w['id']} | {w['name']} | {branch} | {human(w.get('size_kb'))} | {days(w)} "
                     f"| {'; '.join(w['reasons'])} |".replace("\n", " "))
    if len(ordered) > len(shown):
        lines.append(f"\n…and {len(ordered) - len(shown)} more, all in the JSON report.")
    return "\n".join(lines)


def biggest_table(items, limit):
    ordered = sorted((w for w in items if not w["is_main"]), key=lambda w: -w.get("size_kb", 0))[:limit]
    lines = ["| # | worktree | about | age | idle | size (build output) | state | group |", "|---|---|---|---|---|---|---|---|"]
    for w in ordered:
        age = "?" if w.get("age_days") is None else f"{abs(w['age_days']):.0f} d"
        lines.append(f"| {w['id']} | {w['name']} | {w.get('about', '')} | {age} | {days(w)} "
                     f"| {human(w.get('size_kb'))} ({human(w.get('regenerable_kb'))}) | {w.get('state', '')} | {w['status']} |")
    return "\n".join(lines)


def render(report, sort, stale_days, slim_min_kb, biggest=10):
    groups = {s: [w for w in report["worktrees"] if w["status"] == s] for s in (SAFE, REVIEW, KEEP, POOL, STALE)}
    total = lambda items: sum(w.get("size_kb", 0) for w in items)
    safe, review, keep = groups[SAFE], groups[REVIEW], groups[KEEP]
    old_safe = [w for w in safe if (w.get("idle_days") or 0) >= stale_days]
    slimmable = [w for w in keep + review if w.get("regenerable_kb", 0) >= slim_min_kb and not w.get("is_main")
                 and not w.get("processes") and not any(s.get("isRunning") for s in w["sessions"])]
    out = [f"# Worktrees of {report['repo']}",
           f"Base `{report['base']}`, {human(report['free_kb'])} free on disk, "
           f"{len(report['worktrees'])} worktrees using {human(total(report['worktrees']))}.", ""]
    out += [f"- WARNING: {w}" for w in report["warnings"]]
    out += ["", "## Summary", "| group | count | size |", "|---|---|---|"]
    for label, items in (("safe to remove", safe), (f"safe, idle at least {stale_days} days", old_safe),
                         ("needs your decision", review), ("keep", keep), ("app reuse pool", groups[POOL])):
        out.append(f"| {label} | {len(items)} | {human(total(items))} |")
    slim_kb = sum(w["regenerable_kb"] for w in slimmable)
    out.append(f"| build output in kept/review worktrees | {len(slimmable)} | {human(slim_kb)} |")
    present = [w for w in report["worktrees"] if w["exists"] and not w.get("error")]
    out += ["", f"## Biggest {biggest}", biggest_table(present, biggest)]
    forgotten = sorted((w for w in present if w.get("forgotten")), key=lambda w: -(w.get("idle_days") or 0))
    if forgotten:
        out += ["", f"## Possibly forgotten: started, not finished ({len(forgotten)})",
                "| # | worktree | about | idle | signal | session |", "|---|---|---|---|---|---|"]
        for w in forgotten:
            session = w["sessions"][0].get("sessionId", "") if w["sessions"] else ""
            out.append(f"| {w['id']} | {w['name']} | {w.get('about', '')} | {days(w)} | {w['forgotten']} | {session} |")
    if safe:
        out += ["", f"## Safe to remove ({human(total(safe))})", table(safe, sort)]
    if review:
        out += ["", f"## Needs your decision ({human(total(review))})", table(review, sort)]
    if slimmable:
        out += ["", "## Can be slimmed (worktree stays, build output goes)", "| # | worktree | build output | why kept |",
                "|---|---|---|---|"]
        for w in sorted(slimmable, key=lambda w: -w["regenerable_kb"]):
            out.append(f"| {w['id']} | {w['name']} | {human(w['regenerable_kb'])} | {'; '.join(w['reasons'])} |")
    if keep:
        out += ["", f"## Keep ({human(total(keep))})", table(keep, "size")]
    if groups[STALE]:
        out += ["", f"## Stale git entries: {len(groups[STALE])}"] + [f"- {w['path']}" for w in groups[STALE]]
    if report["orphans"]:
        out += ["", "## Directories git does not know about"]
        out += [f"- {o['path']} ({human(o['size_kb'])})" for o in report["orphans"]]
    if report["merged_branches"]:
        out += ["", f"## Local branches with proven merged work and no worktree: {len(report['merged_branches'])}"]
    return "\n".join(out)


# ---------------------------------------------------------------- changing things

def to_trash(path):
    """Moves a path to the Trash, so that the user keeps the last word on deleting it."""
    override = os.environ.get("WORKTREE_CLEANUP_TRASH")
    if override:
        os.rename(path, Path(override) / f"{Path(path).name}-{time.time_ns()}")
        return
    if sys.platform == "darwin":
        if os.path.exists("/usr/bin/trash"):
            if run(["/usr/bin/trash", str(path)]) is not None:
                return
        target = Path.home() / ".Trash" / f"{Path(path).name}-{time.strftime('%Y%m%d-%H%M%S')}-{os.getpid()}"
        try:
            os.rename(path, target)
        except OSError as error:
            raise SystemExit(f"Could not move {path} to the Trash: {error}")
        return
    if shutil.which("gio") and run(["gio", "trash", str(path)]) is not None:
        return
    raise SystemExit(f"No Trash available for {path}; nothing was removed.")


def log_action(repo, line):
    common = git(repo, "rev-parse", "--git-common-dir", check=True).strip()
    log = Path(repo, common, "worktree-cleanup.log")
    with log.open("a") as handle:
        handle.write(f"{dt.datetime.now().isoformat(timespec='seconds')} {line}\n")


def load_report(args):
    """Reads a report, refusing one written for another repo: its ids would pick the wrong worktrees."""
    report = json.loads(Path(args.report).read_text())
    here = git(".", "rev-parse", "--path-format=absolute", "--git-common-dir")
    theirs = git(report["repo"], "rev-parse", "--path-format=absolute", "--git-common-dir")
    if not here or not theirs or real(here.strip()) != real(theirs.strip()):
        raise SystemExit(f"{args.report} describes {report['repo']}, not the repo in this directory.")
    return report, report["repo"]


def select(report, args):
    wanted = {int(x) for x in args.ids.split(",") if x} if args.ids else set()
    chosen = [w for w in report["worktrees"] if w["id"] in wanted]
    if getattr(args, "all_safe", False):
        chosen += [w for w in report["worktrees"] if w["status"] == SAFE and w["id"] not in wanted
                   and (w.get("idle_days") or 0) >= args.older_than
                   and w.get("size_kb", 0) >= args.min_size_mb * 1024]
    return chosen


_batch_context = {}


def batch_context(repo, worktrees, args):
    """PRs and sessions load once per run; processes refresh often, since they are what changes."""
    if not _batch_context:
        _batch_context.update(make_context(repo, worktrees, args))
        _batch_context["processes_at"] = time.time()
    if time.time() - _batch_context["processes_at"] > CONTEXT_MAX_AGE_SECONDS:
        canonical = [real(w["path"]) for w in worktrees]
        _batch_context["processes"] = attribute_processes(open_processes(), canonical)
        _batch_context["processes_at"] = time.time()
    _batch_context["now"] = time.time()
    return _batch_context


def recheck(repo, path, args):
    """Sessions run concurrently, so the report may be stale: every item is judged again."""
    worktrees = list_worktrees(repo)
    item = next((w for w in worktrees if real(w["path"]) == real(path)), None)
    if item is None:
        return None
    ctx = batch_context(repo, worktrees, args)
    inspect(repo, item, ctx)
    classify(item, ctx)
    return item


def cmd_remove(args):
    report, repo = load_report(args)
    chosen = select(report, args)
    known = {real(w["path"]) for w in list_worktrees(repo)}
    orphans = [o["path"] for o in report["orphans"] if real(o["path"]) not in known] if args.orphans else []
    if not chosen and not orphans:
        raise SystemExit("Nothing selected.")
    for path in orphans:
        print(f"{'Would move' if args.dry_run else 'Moved'} unregistered directory to the Trash: {path}")
        if not args.dry_run and os.path.isdir(path):
            to_trash(path)
            log_action(repo, f"trashed unregistered directory {path}")
    moved, skipped, freed = [], [], 0
    for planned in chosen:
        path = planned["path"]
        item = recheck(repo, path, args)
        if item is None:
            skipped.append((path, "no longer a worktree"))
            continue
        if item["status"] == KEEP:
            skipped.append((path, "; ".join(item["reasons"])))
            continue
        if item["status"] == STALE:
            if not args.dry_run:
                git(repo, "worktree", "prune", check=True)
            continue
        if item["status"] == REVIEW and not args.allow_review:
            skipped.append((path, "changed since the report or needs a decision: " + "; ".join(item["reasons"])))
            continue
        if args.dry_run:
            moved.append(path)
            freed += item.get("size_kb", 0)
            continue
        rescue = None
        if item.get("detached") and item.get("ahead") and not item.get("evidence"):
            rescue = f"refs/worktree-rescue/{item['name']}"
            git(repo, "update-ref", rescue, item["head"], check=True)
        to_trash(path)
        git(repo, "worktree", "prune", check=True)
        moved.append(path)
        freed += item.get("size_kb", 0)
        log_action(repo, f"trashed {path} branch={item.get('branch')} head={item['head']}"
                         + (f" rescue={rescue}" if rescue else ""))
        if rescue:
            print(f"Commits kept at {rescue}")
        if args.delete_branch and item.get("branch") and item.get("evidence") and not item["sessions"]:
            if git_ok(repo, "branch", "-D", item["branch"]):
                log_action(repo, f"deleted branch {item['branch']} at {item['head']}")
    verb = "Would move" if args.dry_run else "Moved"
    print(f"{verb} {len(moved)} worktrees ({human(freed)}) to the Trash.")
    for path in moved:
        print(f"  {path}")
    for path, why in skipped:
        print(f"Skipped {path}: {why}")
    if moved and not args.dry_run:
        print("Disk space returns once the Trash is emptied.")


def cmd_slim(args):
    report, repo = load_report(args)
    chosen = select(report, args)
    if not chosen:
        raise SystemExit("Nothing selected.")
    total = 0
    for planned in chosen:
        item = recheck(repo, planned["path"], args)
        if item is None or not item.get("exists"):
            print(f"Skipped {planned['path']}: no longer a worktree")
            continue
        busy = item.get("processes") or any(s.get("isRunning") for s in item["sessions"])
        current = deepest_worktree(real(os.getcwd()), [real(w["path"]) for w in list_worktrees(repo)])
        if busy or item["is_main"] or current == real(item["path"]):
            print(f"Skipped {item['path']}: in use or the main checkout")
            continue
        total += item["regenerable_kb"]
        if not args.dry_run:
            for entry in item["regenerable"]:
                to_trash(Path(item["path"], entry))
            log_action(repo, f"slimmed {item['path']} ({len(item['regenerable'])} entries)")
        print(f"  {item['path']}: {human(item['regenerable_kb'])}")
    verb = "Would move" if args.dry_run else "Moved"
    print(f"{verb} {human(total)} of build output to the Trash.")


def cmd_prune_branches(args):
    report, repo = load_report(args)
    checked_out = {w.get("branch") for w in list_worktrees(repo)}
    deleted = 0
    for branch in report["merged_branches"]:
        current = (git(repo, "rev-parse", "--verify", "--quiet", f"refs/heads/{branch['name']}") or "").strip()
        if current != branch["oid"] or branch["name"] in checked_out:
            print(f"Skipped {branch['name']}: moved or checked out since the report")
            continue
        if args.dry_run:
            deleted += 1
            continue
        if git_ok(repo, "branch", "-D", branch["name"]):
            log_action(repo, f"deleted branch {branch['name']} at {branch['oid']}")
            deleted += 1
    print(f"{'Would delete' if args.dry_run else 'Deleted'} {deleted} merged branches. "
          "Each tip is in the repo's worktree-cleanup.log, restorable with `git branch <name> <sha>`.")


def cmd_report(args):
    report = build_report(args)
    if args.json_out:
        Path(args.json_out).write_text(json.dumps(report, indent=1))
    print(render(report, args.sort, args.stale_days, args.slim_min_mb * 1024, args.biggest))


def parser():
    root = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = root.add_subparsers(dest="command", required=True)

    def common(p):
        p.add_argument("--base", help="base branch, default origin/HEAD")
        p.add_argument("--prs-json", help="use this PR list instead of calling gh")
        p.add_argument("--sessions", help="JSON from the app's list_sessions")
        p.add_argument("--min-idle-days", type=float, default=1, help="more recent activity means keep")

    rep = sub.add_parser("report")
    common(rep)
    rep.add_argument("--repo", default=".")
    rep.add_argument("--no-fetch", action="store_true")
    rep.add_argument("--json-out")
    rep.add_argument("--sort", choices=["size", "age"], default="size")
    rep.add_argument("--stale-days", type=int, default=30)
    rep.add_argument("--slim-min-mb", type=int, default=500)
    rep.add_argument("--biggest", type=int, default=10, help="rows in the biggest-worktrees table")
    rep.add_argument("--forgotten-days", type=float, default=3, help="idle days before unfinished work counts as forgotten")
    rep.set_defaults(run=cmd_report)

    rem = sub.add_parser("remove")
    common(rem)
    rem.add_argument("--report", required=True)
    rem.add_argument("--ids", default="")
    rem.add_argument("--all-safe", action="store_true")
    rem.add_argument("--older-than", type=float, default=0, help="with --all-safe: idle days")
    rem.add_argument("--min-size-mb", type=int, default=0, help="with --all-safe")
    rem.add_argument("--allow-review", action="store_true", help="the user decided on these review items")
    rem.add_argument("--delete-branch", action="store_true", help="also delete the merged local branch")
    rem.add_argument("--orphans", action="store_true", help="also the directories git does not know about")
    rem.add_argument("--dry-run", action="store_true")
    rem.set_defaults(run=cmd_remove)

    sli = sub.add_parser("slim")
    common(sli)
    sli.add_argument("--report", required=True)
    sli.add_argument("--ids", required=True)
    sli.add_argument("--dry-run", action="store_true")
    sli.set_defaults(run=cmd_slim)

    bra = sub.add_parser("prune-branches")
    bra.add_argument("--report", required=True)
    bra.add_argument("--dry-run", action="store_true")
    bra.set_defaults(run=cmd_prune_branches)
    return root


if __name__ == "__main__":
    arguments = parser().parse_args()
    arguments.run(arguments)
