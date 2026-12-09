---
name: autonomous-oversight
description: "Unattended find-fix-PR maintenance pass over a KMP or Android codebase: \"fix what you find and open PRs\", \"autonomous maintenance\", \"najdi a oprav co najdeš\", \"autonomní údržba\", scheduled runs. Reuses the oversight review panel, fixes small/medium findings with TDD in worktrees, verifies, safety-reviews each diff, opens one PR per finding (max 10 open); large ones become plans + issues. Never merges or touches deps/CI/secrets. Stops at a read-only report on repos whose rules forbid agent PRs before owner review. Read-only report: oversight. Interactive roadmap work: autopilot."
---

# autonomous-oversight

## Goal
One unattended pass: review → triage → fix → independent safety review → PR, ending in open PRs,
filed issues and a report. The user only starts the run and judges the PRs; never ask mid-run — when
something can't be decided safely, route it to plan + issue or report-only.

## Hard boundaries
- Never merge, never push/commit/rebase the default branch, never force-push. Never approve, comment
  on or modify existing PRs, including earlier runs' (they only shrink the free slots).
- Never edit dependencies, CI, release/fastlane, signing, secrets, DB schema or public API — such
  findings become plan + issue.
- All edits in disposable worktrees; the invoking checkout stays untouched (except the unstaged
  `docs/oversight/`).
- Never open a red PR. Never implement feature ideas.
- At most `--max-prs` (default 10) of this skill's PRs open at once — a queue, not a per-run quota:
  free slots = cap − open PRs labelled `autonomous-oversight`. It protects the user's review time; a
  run that stacked a second batch on an unreviewed first one ended at 20 PRs.
- On a physical device: only variants talking to a real server; never uninstall or clear data.
- If the user's or repo's rules (`CLAUDE.md`, `.claude/rules/`) forbid agent PRs before owner review,
  run as `--dry-run` and name the file and rule on the report's first line. Starting this skill is not
  that review or the owner's go-ahead.

## Inputs
`[path] [--since=<sha>] [--rotate] [--max-prs=n] [--dry-run] [--no-ideate] [--issues]`, parsed by
`python3 ${CLAUDE_SKILL_DIR}/scripts/parse_args.py "$ARGUMENTS"` (stop on `error`).
Modes: path → targeted (C); `--issues` → open GitHub issues as the work source (D; needs `gh`; skip
issues with an open PR, and `oversight` issues whose last comment is this skill's literal
`needs a decision` note with no human reply since; an issue asking an open product question is
report-only); `--since`/new commits → diff (A); otherwise rotation (B).
First run with no state: diff from `HEAD~10`, stated in the report. `--dry-run` leaves no trace but
the report.

## Facts the run depends on
- State lives in `<main checkout>/docs/oversight/autonomous-state.json` (via
  `${CLAUDE_SKILL_DIR}/../oversight/scripts/state.py`), never in a worktree's copy. Distrust
  `last_reviewed_sha` unless it is an ancestor of the reviewed HEAD. History entries use the keys
  `run`, `mode`, `base_start`, `base_end`, `prs_opened`, `prs_merged_during_run`, `issues_filed`,
  `issues_commented`, `baseline_tests`, `note` — later runs read them.
- Review fresh `origin/<base>`, not the launch branch (use a detached worktree if they differ).
- Panel, finding schema and stack addenda come from `${CLAUDE_SKILL_DIR}/../oversight/`; the ideator
  gets open issue titles and the roadmap and must not re-propose them.
- Triage rules: `references/triage_policy.md`. Implement = effort S/M, confidence ≥ medium, no boundary
  trigger; up to 4 low-severity S findings in one module may share one tidy-up PR (never bugs).
- Before the first fix, the full gate set with `--rerun-tasks` on `origin/<base>` must be green and
  its test count recorded; red base → implement nothing. "Tests pass" covers every KMP target.
- Fixes run sequentially. Re-fetch before each; drop findings the moved base already removed or fixed.
  Overlapping an open PR: stack one level deep (create the stacked PR right after pushing, so GitHub
  retargets it when the parent merges), or defer with "waiting on #n".
- Implementer = `agents/implementer.md` (TDD, two attempts max). Safety reviewer =
  `agents/safety-reviewer.md` in a fresh subagent; its reject is final, one revise round allowed.
- No `gh` → local branches, no issues; say so.

## Language
- The user's language (the one they invoked the skill in; for a bare or scheduled run, one their
  `~/.claude/CLAUDE.md` names, else English) for the report and the chat.
- The repo's language for PR bodies, issue bodies and plans: one the repo's `CLAUDE.md` names, else
  the prose of recent human-written PR bodies (skip `autonomous-oversight`-labelled ones), else
  English.
- English always for code, comments, tests, commits, branches, PR titles, labels, `Closes #<n>`, the
  `needs a decision` marker and history keys.
- The templates under `references/` are English skeletons: translate headings and prose, keep
  commands, paths, identifiers, finding IDs and titles verbatim.

## Output
- PRs per `references/pr_template.md`, label `autonomous-oversight`, title = conventional commit,
  `Closes #N` in mode D. No AI co-author trailers.
- Report `docs/oversight/reports/YYYY-MM-DD-HHMM-autonomous.md` per `references/report_template.md`:
  what shipped, and everything that didn't (deferred, rejected with reason, failed, not-on-base,
  report-only), environment degradations, merge order and expected conflicts.
- State updated (not in dry-run/mode C), worktrees pruned.
- Final chat: PR and issue links, rejects in one line each, report path, "nothing was merged".
