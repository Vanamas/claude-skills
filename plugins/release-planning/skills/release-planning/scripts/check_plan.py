#!/usr/bin/env python3
"""Check a release plan's ticket briefs before they are filed.

Errors (exit 1): malformed front matter, unknown shape, paths in `files:` that do
not exist at the ref, dependencies on unknown keys, dependency cycles, `{{KEY}}`
references to keys that are not in the plan.

Warnings: backticked paths in bodies that don't exist, missing `Depends on:` line
(always in English, whatever language the body is in), open-question wording in auto-ok briefs, empty `files:`,
declared waves that contradict dependencies.

Report: dependency order with computed waves, and the file-collision matrix —
pairs of tickets whose `files:` overlap, marked ordered (one depends on the other,
transitively) or UNORDERED (would run in parallel and conflict at merge).

Usage:
  check_plan.py <tickets_dir> [--repo .] [--ref origin/HEAD] [--open-question-word WORD ...]

Open-question wording is matched against English hedge words; for briefs written in
another language, add that language's hedges with --open-question-word (repeatable),
e.g. for Czech: --open-question-word možná --open-question-word zvážit --open-question-word případně
(maybe / consider / possibly).

A `files:` entry starting with `+` is a file the ticket creates; it is not checked
for existence but still counts for collisions.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from fnmatch import fnmatch
from itertools import combinations
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from brief import KEY_REF, SHAPES, Brief, is_external, load_dir, topo_order  # noqa: E402

OPEN_QUESTION_WORDS = ("TBD", "TODO", "maybe", "consider", "perhaps", "probably", "possibly", "optionally")
DEPENDS_LINE = re.compile(r"^Depends on:", re.M)
BODY_PATH = re.compile(r"`([\w./-]+/[\w.-]+\.[A-Za-z0-9]+)(?::\d+(?:-\d+)?)?`")


# Append-only files: nearly every ticket adds a line or an entry, and the merge
# conflict is resolved by keeping both sides. Code is never noise — even a DI
# module or a keyword table conflicts semantically (an earlier run: three translation
# PRs in one Kotlin file).
NOISE_PATTERNS = (
    "CHANGELOG*", "RELEASE_NOTES*", "NEWS*",                  # changelogs
    "*/values*/strings.xml", "*/values*/plurals.xml",          # Android / Compose resources
    "*.strings", "*.stringsdict", "*.xcstrings",               # Apple
    "*.arb", "*.po",                                           # Flutter / gettext
    "*/metadata/*/changelogs/*", "*/metadata/*/release_notes.txt",  # fastlane store notes
)


def is_noise_collision(path: str) -> bool:
    """Whether two tickets touching `path` should NOT count as a collision.

    Counting append-only files would serialize the whole release; they are
    reported separately as soft collisions so the merge order can mention them.
    """
    name = path.rsplit("/", 1)[-1]
    return any(fnmatch(path, p) or fnmatch(name, p) for p in NOISE_PATTERNS)


def open_question_re(extra: list[str]) -> re.Pattern[str]:
    words = "|".join(re.escape(w) for w in (*OPEN_QUESTION_WORDS, *extra))
    return re.compile(rf"\b({words})\b|\?\?", re.I)


def git_files(repo: str, ref: str) -> set[str]:
    out = subprocess.run(
        ["git", "-C", repo, "ls-tree", "-r", "--name-only", ref],
        capture_output=True, text=True,
    )
    if out.returncode != 0:
        sys.exit(f"git ls-tree {ref} failed: {out.stderr.strip()}")
    return set(out.stdout.splitlines())


def exists(path: str, tracked: set[str]) -> bool:
    path = path.rstrip("/")
    if path in tracked:
        return True
    prefix = path + "/"
    return any(t.startswith(prefix) for t in tracked)  # a directory


def ancestors(key: str, by_key: dict[str, Brief]) -> set[str]:
    seen, stack = set(), [key]
    while stack:
        for dep in by_key[stack.pop()].depends:
            if dep in by_key and dep not in seen:
                seen.add(dep)
                stack.append(dep)
    return seen


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("tickets_dir", type=Path)
    ap.add_argument("--repo", default=".")
    ap.add_argument("--ref", default="origin/HEAD")
    ap.add_argument("--open-question-word", action="append", default=[], metavar="WORD",
                    help="extra hedge word to flag in auto-ok briefs (repeatable)")
    args = ap.parse_args()
    open_question = open_question_re(args.open_question_word)

    briefs = load_dir(args.tickets_dir)
    by_key = {b.key: b for b in briefs}
    tracked = git_files(args.repo, args.ref)
    errors: list[str] = []
    warnings: list[str] = []

    dup = {b.key for b in briefs if sum(x.key == b.key for x in briefs) > 1}
    for k in sorted(dup):
        errors.append(f"key {k} used by more than one brief")

    for b in briefs:
        tag = f"{b.key} ({b.path.name})"
        if b.shape not in SHAPES:
            errors.append(f"{tag}: shape '{b.shape}' not in {sorted(SHAPES)}")
        for f in b.files:
            if not f.startswith("+") and not exists(f, tracked):
                errors.append(f"{tag}: files: `{f}` does not exist at {args.ref}")
        for d in b.depends:
            if not is_external(d) and d not in by_key:
                errors.append(f"{tag}: depends on unknown key '{d}'")
        for ref in set(KEY_REF.findall(b.body)):
            if ref not in by_key:
                errors.append(f"{tag}: body references {{{{{ref}}}}}, not a key in this plan")
            elif ref not in b.depends:
                warnings.append(f"{tag}: body mentions {{{{{ref}}}}} but depends: does not list it")
        for p in set(BODY_PATH.findall(b.body)):
            if not exists(p, tracked) and not any(f.lstrip("+") == p for f in b.files):
                warnings.append(f"{tag}: body names `{p}`, not found at {args.ref}")
        if b.shape != "human":
            if not DEPENDS_LINE.search(b.body):
                warnings.append(f"{tag}: no 'Depends on:' line (write '—' when there is none)")
            if not b.files:
                warnings.append(f"{tag}: files: is empty — collisions cannot be predicted")
        if b.shape == "auto-ok":
            hits = sorted({m.group(0) for m in open_question.finditer(b.body)})
            if hits:
                warnings.append(f"{tag}: auto-ok but body contains {hits} — open question?")

    order, cycles = topo_order(briefs)
    for c in cycles:
        errors.append("dependency cycle: " + " → ".join(c))

    # Waves: 1 + deepest in-plan dependency.
    wave: dict[str, int] = {}
    if not cycles:
        for b in order:
            wave[b.key] = 1 + max((wave[d] for d in b.depends if d in wave), default=0)
            if b.wave is not None and b.wave < wave[b.key]:
                warnings.append(
                    f"{b.key}: declared wave {b.wave} but its dependencies put it in wave {wave[b.key]} or later"
                )

    print("## Order\n")
    print("| # | key | shape | wave (declared/min) | depends | title |")
    print("|---|---|---|---|---|---|")
    for i, b in enumerate(order, 1):
        deps = ", ".join(b.depends) or "—"
        print(f"| {i} | {b.key} | {b.shape} | {b.wave or '—'}/{wave.get(b.key, '?')} | {deps} | {b.title} |")

    print("\n## File collisions\n")
    rows = []
    soft: dict[str, list[str]] = {}
    for a, b in combinations(briefs, 2):
        both = sorted(
            {f.lstrip("+") for f in a.files} & {f.lstrip("+") for f in b.files}
        )
        shared = [f for f in both if not is_noise_collision(f)]
        for f in both:
            if is_noise_collision(f):
                soft.setdefault(f, []).append(f"{a.key}×{b.key}")
        if not shared:
            continue
        ordered = b.key in ancestors(a.key, by_key) or a.key in ancestors(b.key, by_key)
        rows.append((ordered, a.key, b.key, shared))
    if not rows:
        print("none")
    else:
        print("| pair | status | shared files |")
        print("|---|---|---|")
        for ordered, ka, kb, shared in sorted(rows, key=lambda r: r[0]):
            status = "ordered" if ordered else "**UNORDERED**"
            print(f"| {ka} × {kb} | {status} | {', '.join(shared)} |")
        unordered = sum(not r[0] for r in rows)
        if unordered:
            warnings.append(
                f"{unordered} unordered collision(s): add a dependency, merge the tickets, "
                "or list the pair in the tracking ticket's merge order"
            )
    if soft:
        print("\nSoft (append-only files, keep both sides at merge):")
        for f, pairs in sorted(soft.items()):
            print(f"- {f}: {', '.join(pairs)}")

    if warnings:
        print("\n## Warnings\n")
        print("\n".join(f"- {w}" for w in warnings))
    if errors:
        print("\n## Errors\n")
        print("\n".join(f"- {e}" for e in errors))
        return 1
    print(f"\nOK — {len(briefs)} briefs, {len(warnings)} warning(s).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
