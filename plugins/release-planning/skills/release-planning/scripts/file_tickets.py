#!/usr/bin/env python3
"""File release-planning briefs as GitHub issues, in dependency order.

- New briefs (`existing: null`) become issues with title, labels and milestone;
  `{{KEY}}` in bodies is replaced by `#N` once KEY has a number.
- Briefs with `existing: N` get labels + milestone added and the body posted as a
  comment ("<version> prep"); the original issue body is left alone. A prep comment
  already posted by an earlier, interrupted run is updated in place, not posted twice.
- Every body and prep comment gets a `## Files (planned, for collisions)` section
  built from `files:` (before the `Depends on:` line), because the run reads only
  the issue, never the front matter.
- `shape: human` briefs are skipped — they belong in the tracking ticket.
- Numbers are recorded in `<tickets_dir>/_numbers.json`, so a re-run after a
  partial failure continues instead of filing duplicates.
- After filing, every touched issue body and every prep comment posted here is re-read; forward
  references are patched in place and any leftover `{{` is reported.

Usage:
  file_tickets.py <tickets_dir> --repo owner/name --milestone <version> [--dry-run]
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from brief import KEY_REF, is_external, load_dir, topo_order  # noqa: E402


def gh(args: list[str], dry: bool, body: str | None = None) -> str:
    if dry:
        shown = " ".join(a if " " not in a else repr(a) for a in args)
        print(f"$ gh {shown}" + (f"   <body {len(body)} chars>" if body else ""))
        return ""
    res = subprocess.run(["gh", *args], input=body, capture_output=True, text=True)
    if res.returncode != 0:
        sys.exit(f"gh {' '.join(args[:3])} failed: {res.stderr.strip()}")
    return res.stdout.strip()


def substitute(body: str, numbers: dict[str, int]) -> str:
    return KEY_REF.sub(lambda m: f"#{numbers[m.group(1)]}" if m.group(1) in numbers else m.group(0), body)


def with_files(brief) -> str:
    """The brief's body plus its `files:` list. The run reads only the issue, never the front matter,
    so without this section its collision check had nothing to read (lesson 36)."""
    if not brief.files or "## Files" in brief.body:
        return brief.body
    lines = "\n".join(f"- `{f.lstrip('+')}`" + (" (new)" if f.startswith("+") else "") for f in brief.files)
    body = brief.body.rstrip()
    tail = ""
    # keep the parsed "Depends on:" line last
    idx = body.rfind("\nDepends on:")
    if idx != -1:
        body, tail = body[:idx], body[idx:]
    return f"{body}\n\n## Files (planned, for collisions)\n{lines}\n{tail}"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("tickets_dir", type=Path)
    ap.add_argument("--repo", required=True)
    ap.add_argument("--milestone", required=True)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--prep-heading", default=None, help='comment heading for existing issues, default "<milestone> prep"')
    args = ap.parse_args()

    briefs = load_dir(args.tickets_dir)
    order, cycles = topo_order(briefs)
    if cycles:
        sys.exit("dependency cycle — run check_plan.py first")

    state_file = args.tickets_dir / "_numbers.json"
    numbers: dict[str, int] = json.loads(state_file.read_text()) if state_file.exists() else {}
    for b in briefs:
        if b.existing:
            numbers.setdefault(b.key, b.existing)
    heading = args.prep_heading or f"{args.milestone} prep"
    touched: list[int] = []
    # existing issue -> (id of the prep comment we posted, its brief), for the forward-reference pass
    comments: dict[int, tuple[int, object]] = {}

    for b in order:
        if b.shape == "human":
            print(f"skip {b.key} (human — goes to the tracking ticket)")
            continue
        body = substitute(with_files(b), numbers)
        label_args = [x for lab in b.labels for x in ("--label", lab)]
        if b.existing:
            gh(["issue", "edit", str(b.existing), "--repo", args.repo, "--milestone", args.milestone, *(
                x for lab in b.labels for x in ("--add-label", lab))], args.dry_run)
            # Idempotent re-run: a prep comment posted by an earlier, interrupted run is updated in place, never
            # posted twice (lesson 43: a 504 mid-run, the re-run doubled 33 prep comments).
            prior = "" if args.dry_run else gh(
                ["api", f"repos/{args.repo}/issues/{b.existing}/comments", "--paginate", "-q",
                 f'[.[] | select(.body | startswith("## {heading}\\n"))] | last | .id // empty'], False)
            if prior:
                cid = int(prior.split()[-1])
                gh(["api", "-X", "PATCH", f"repos/{args.repo}/issues/comments/{cid}", "-F", "body=@-"],
                   False, body=f"## {heading}\n\n{body}")
                comments[b.existing] = (cid, b)
                touched.append(b.existing)
                print(f"{b.key} → #{b.existing} (prep comment already there, updated)")
                continue
            url = gh(["issue", "comment", str(b.existing), "--repo", args.repo, "--body-file", "-"],
                     args.dry_run, body=f"## {heading}\n\n{body}")
            if not args.dry_run and "#issuecomment-" in url:
                comments[b.existing] = (int(url.rsplit("#issuecomment-", 1)[1].strip()), b)
            touched.append(b.existing)
            print(f"{b.key} → #{b.existing} (updated)")
            continue
        if b.key in numbers:
            print(f"{b.key} → #{numbers[b.key]} (already filed)")
            touched.append(numbers[b.key])
            continue
        url = gh(["issue", "create", "--repo", args.repo, "--title", b.title, "--milestone", args.milestone,
                  *label_args, "--body-file", "-"], args.dry_run, body=body)
        if args.dry_run:
            numbers[b.key] = -1
            continue
        n = int(url.rstrip("/").rsplit("/", 1)[-1])
        numbers[b.key] = n
        touched.append(n)
        state_file.write_text(json.dumps(numbers, indent=2))
        print(f"{b.key} → #{n}")

    if args.dry_run:
        print("\n(dry run — nothing filed)")
        return 0

    # Second pass: forward references (body mentions a key filed later).
    by_num = {numbers[b.key]: b for b in briefs if b.key in numbers and not b.existing}
    for n in touched:
        if n not in by_num:
            continue
        fixed = substitute(with_files(by_num[n]), numbers)
        current = gh(["issue", "view", str(n), "--repo", args.repo, "--json", "body", "-q", ".body"], False)
        if "{{" in current and "{{" not in fixed:
            gh(["issue", "edit", str(n), "--repo", args.repo, "--body-file", "-"], False, body=fixed)

    # Prep comments on existing issues carry forward references too (an earlier run had three that
    # named keys filed after them). Patch the comment we posted, never anyone else's.
    for n, (cid, brief) in comments.items():
        fixed = f"## {heading}\n\n{substitute(with_files(brief), numbers)}"
        current = gh(["api", f"repos/{args.repo}/issues/comments/{cid}", "-q", ".body"], False)
        if "{{" in current and "{{" not in fixed:
            gh(["api", "-X", "PATCH", f"repos/{args.repo}/issues/comments/{cid}", "-F", "body=@-"],
               False, body=fixed)

    leftovers = []
    for n in touched:
        text = gh(["issue", "view", str(n), "--repo", args.repo, "--json", "body", "-q", ".body"], False)
        if n in comments:
            text += gh(["api", f"repos/{args.repo}/issues/comments/{comments[n][0]}", "-q", ".body"], False)
        if "{{" in text:
            leftovers.append(n)
    ext = sorted({d for b in briefs for d in b.depends if is_external(d)})
    print("\nfiled:", json.dumps(numbers))
    if ext:
        print("external dependencies referenced:", ", ".join(ext))
    if leftovers:
        print("UNRESOLVED {{KEY}} in:", ", ".join(f"#{n}" for n in leftovers))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
