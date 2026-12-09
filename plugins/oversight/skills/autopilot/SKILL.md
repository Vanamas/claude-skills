---
name: autopilot
description: Use when the user wants a prioritized roadmap for the whole codebase, wants Claude to decide the next move, or wants approved improvements executed in small safe steps across sessions. Maintains a living wiki under `docs/` (log, roadmap, optionally health) so progress persists between sessions. Trigger on "run autopilot", "what should I work on next", "give me a roadmap", "continue the roadmap", "what's worst", or any request scoped to the codebase as a whole where the user has NOT pre-specified the work. A one-off audit with no execution is `oversight`. Not for pre-scoped tasks (bug fixes, named migrations, single features).
---

# Autopilot

## Goal
Act as tech lead across sessions: leave the project measurably better (test count, lint issues,
outdated deps, locale parity…) with continuity kept in a wiki, so no session re-analyses from scratch.

## One cycle per invocation
Orient from the wiki → propose → **wait for explicit approval** → execute and log. The approval gate
holds even after "just go"; nothing starts without it.

First run (no `docs/log.md`): ask once to create `docs/log.md` and `docs/roadmap.md`. If CLAUDE.md
forbids new docs, offer a one-time exception or `docs/claude/`; declined → in-memory mode with the
continuity cost stated. Then a health report (`references/health-checks.md`; delegate to `oversight`
on KMP/Android) whose top 3 moves become the first proposal.

## Proposal — always this shape
```
### Autopilot proposal — cycle <N>
**This cycle I will:** 1–5 one-sentence items
**NOT touching this cycle:** related areas left alone
**Skills / subagents I'll use:**
**Verification plan:** concrete commands
**Roadmap delta:**
**Estimated risk:** low | medium | high — one sentence
```
`<N>` = highest cycle number in `docs/log.md` titles (ranges count by their upper bound) + 1.

## Boundaries
Autonomous inside an approved cycle: reads, read-only commands, the approved changes, trivial fixes
that block them (logged), wiki edits. Everything else needs approval: dependencies, schema/API, build/CI/
release config, any git write, destructive commands, files outside the project, secrets/signing, and
any work outside the proposal — new ideas go to the roadmap. Prefer small reversible steps over
rewrites. User and repo instructions override this skill.

## Evidence
Run the verification plan after each change; every "works" names the command and its output. On
failure or block: stop, find the root cause, log a `blocked` entry.

## Wiki
- `docs/log.md`, append-only: `## [YYYY-MM-DD HH:MM] <cycle|audit|fix|feat|refactor|blocked> | <title>`,
  time from `date`, cycle titles start "Cycle N — ". Copy each health report's Metrics block here.
- `docs/roadmap.md`: `- [backlog|in-progress|done|wontfix|blocked] Title — rationale (cycle N)` under
  P0/P1/P2; never delete items; an existing roadmap keeps its own format.
- `docs/health.md`: current snapshot, overwritten; refresh is proposed as a cycle item when older than
  two weeks or after big changes.
- Other pages only for stable facts; `index.md` past ~4 pages.

## End of cycle
Log entry, roadmap statuses updated, and an offer to commit if code changed — never leave a dirty tree
unmentioned.
