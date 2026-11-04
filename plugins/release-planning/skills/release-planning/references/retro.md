# Retro of the previous autonomous run

Run this at the start of planning (Phase 0, step 7) whenever the repo has a
previous release that was planned this way — a closed or open milestone with a
tracking ticket, or a `docs/release-*/` directory. It is also a mode of its own:
"evaluate the autonomous run", "how did the release run go", "what can we learn from
the last run" (in any language) → do only this and stop.

The point: every run so far failed in ways the next plan could have prevented.
Those lessons are cheap to capture right after a run and expensive to rediscover.

## Collect (read-only)

1. **The run's own report** — the final comment on the previous tracking ticket
   (ticket → PR → gates → what didn't run), and the handoff it wrote
   (`~/.claude/handoffs/<repo>/`, or wherever the runbook said).
2. **What happened to its PRs** since: merged, closed unmerged, still open, and
   which needed follow-up commits after review.
   `gh pr list --state all --search "milestone:<prev>"` or by the tickets' numbers;
   for each merged one, `gh pr view <n> --json commits,reviews,mergedAt`.
3. **Merge-time conflicts** — merge commits on the base mentioning conflicts, PRs
   whose last commits say "merge", "resolve", "rebase".
4. **The user's interventions** — messages in the orchestrator session if its
   transcript is on this machine (`~/.claude/projects/<repo-slug>*/*.jsonl`, user
   messages only), else comments the owner left on the tracking ticket and PRs.
   Each intervention is a place where the plan or runbook was silent or wrong.
5. **Tickets that didn't become PRs**, and why.

## Classify each finding

| Kind | Goes to |
|---|---|
| Generic — would bite any repo (gate handoff, device permission, collisions, stale paths) | the user's own notes (for example a lessons file their global CLAUDE.md points at, so later plans read it). If they maintain this skill, a new row at the end of `references/lessons.md` in its source, and if the fix is a planning step, the step itself in SKILL.md or a template. Don't store it only in `<this skill's directory>/`: a plugin's copy is overwritten on update |
| Repo-specific trap (a gate precondition, a module that always conflicts, a deploy-on-merge) | the repo's runbook, section "Traps of this repo" / "Hard boundaries" — lands in this release's docs PR. Fix it there, don't only report it: a finding left in the tracking ticket stays unfixed (lesson 22) |
| Wrong ticket assumption (the brief claimed X, code did Y) | nothing to store — it's why Phase 5 verifies claims; count it, and if the same kind recurs, it becomes a generic lesson |
| Unfinished work | carried into this release's candidate list |

Don't record a generic lesson silently: show the proposed lessons and any
SKILL.md/template changes to the user in the Phase 4 question round (or, in
retro-only mode, as the result) and apply them after a yes. The skill is shared
across repos; a change driven by one repo's quirk would mislead the others.

## Output (chat, in the user's language)

Write the headings below in the user's language too.

```markdown
## Retro <prev version> — <N> tickets → <M> PRs, <K> merged

**What worked:** <1–3 lines, with numbers>

**Where the plan or runbook was silent** (your interventions):
- "<quoted intervention>" → <what the plan should have said> → <where it goes>

**Wrong assumptions in tickets:** <count, 1–2 examples>

**Unfinished → candidates for <next version>:** #…, #…

**Proposed for recording:** <lessons / runbook changes>
```
