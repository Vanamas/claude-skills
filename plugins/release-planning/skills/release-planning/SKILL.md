---
name: release-planning
description: |
  Use whenever a request involves an autonomous release run of an app, before or after it, even if
  phrased as a plain task. Before: preparing the next release or milestone as tickets — triaging open
  issues, flagging stale ones, turning a ticket range into a milestone, proposing additions, writing
  tickets a session can implement unattended or overnight, often ending with a launch prompt. After:
  evaluating how an autonomous or overnight run went (e.g. "vyhodnoť běh 1.3.0"). Any tracker, any
  language. Not for shipping a build, bumping a version, executing the run, writing one issue, checking
  ticket status, a codebase roadmap, or an unattended find-and-fix pass.
---

# release-planning

## Goal
A milestone of tickets a fresh session can implement **without asking anyone anything**, plus a short
launch prompt pointing at a runbook in the repo. The user sees one batched decision round and the
finished plan; everything else is yours. Retro of a finished run is a standalone mode
(`references/retro.md`); run it first whenever a previous run exists, and feed its lessons into the
plan and where `references/retro.md` says.

`references/lessons.md` lists each failure of earlier runs with the step that now prevents it; read it
once per run. Files in `references/` say `<this skill's directory>/`; that is `${CLAUDE_SKILL_DIR}/`.

## Hard boundaries
- Plans and files only: no production code, no merges, no CI/dependency/release config changes. The
  only repo change is one docs PR (runbook, decision record, plan), under the repo's git rules — if a
  human reviews before commit, stage by path and stop.
- Never launch the run yourself.
- No open question survives into a ticket. A real choice left open makes the ticket `needs-decision`
  (decision-PR, no code). Anything encoding a verdict about health, money, privacy, security, auth or
  data loss is `needs-decision` unless the user decides it now.
- Decisions in briefs carry the owner's name and date. "Decided on the owner's behalf" by an earlier
  run is re-asked as a confirmation.
- Boundary exceptions (a dependency, a migration) are granted per ticket, by name, never inherited.
- Filing a milestone and issues is visible: confirm the whole batch once ("File it?") first. Don't
  rewrite others' issue bodies — add a dated "<version> prep" comment. Close done-looking tickets only
  on the user's word.

## Evidence standard
- Work from fresh `origin/<base>`. Every claim about current code in a brief is verified there with
  file:line; a fix claimed in memory or a comment counts only once it is on the base.
- Tickets with an open PR, branch, worktree or assignee are in flight, not candidates; plan around
  their files.
- Record from the repo: tracker (`references/trackers.md`), gates, hard boundaries, git rules,
  platforms a change must cover, release mechanism, what a merge deploys, how many builds the machine
  can run at once, devices, build-running git hooks.
- Discovery panel (`agents/signal-scout.md`, `state-auditor.md`, `product-ideator.md`, in parallel)
  unless the user asked for triage only; keep the few additions you would defend, not duplicates of
  open tickets.
- `python3 ${CLAUDE_SKILL_DIR}/scripts/check_plan.py <tickets dir> --repo . --ref origin/<base>` must
  pass: paths exist, no unknown or cyclic dependencies; resolve every file collision (depend, merge, or
  ordered merge). For bodies not in English, add that language's hedge words with
  `--open-question-word`. On GitHub file with `${CLAUDE_SKILL_DIR}/scripts/file_tickets.py` (dry-run
  first); no `{{` may remain in a created body.

## Output
- Each ticket per `references/ticket-template.md` with shape (`auto-ok` / `needs-decision` / `epic` /
  human-only), effort (unsure M vs L → L), depends, files, and done-when naming tests (one failing on
  old code), gates and device checks — manual ones for hardware automation lacks.
- A tracking ticket: version rationale, streams and waves, merge order with predicted conflicts, the
  user's manual steps tied to the tickets they block, what merges deploy, "Decided by Claude (for
  review)", hand-off to the release skill or script, "not in this release".
- Runbook `docs/AUTONOMOUS_TICKETS.md` from `references/runbook-template.md` (or amended), checked
  against every ticket and against files that still exist.
- Launch prompt from `references/launch-prompt.md`, ending with the activation sentence.
- Final chat, in order: release + theme + tracking link; streams table; what was added and why;
  decided by Claude with reasons; preflight checklist (merge the docs PR first); the launch prompt in a
  `text` block. FYI items last.
- Talk in the user's language. Ticket bodies in the repo's language — the templates are English
  skeletons, translate their headings and prose. `Closes #N` / `Refs #N` and the `Depends on:` line
  stay in English: trackers, `check_plan.py` and the run parse them.
