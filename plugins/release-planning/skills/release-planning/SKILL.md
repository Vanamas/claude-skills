---
name: release-planning
description: |
  Use this skill whenever a request involves an autonomous release run of an app,
  before or after it, even if it is phrased as a plain task. Before: the user wants
  the next release or milestone prepared as tickets. That can mean triaging open
  issues, flagging stale ones, turning a ticket range into a milestone, proposing
  additions, or writing tickets with acceptance criteria that a session can
  implement unattended or overnight. It often ends with a request for a launch
  prompt and an invitation to ask questions. After: the user asks how an autonomous
  or overnight run went in any app (e.g. "vyhodnoť běh 1.3.0"), what landed and what
  to learn. Don't handle these ad hoc, because the skill catches stale tickets, file
  collisions, merge order and decisions a machine must not make. It works with any
  tracker, in any language. Not for shipping a build, bumping a version,
  executing the run, writing one issue, checking ticket status, a codebase roadmap,
  or an unattended find-and-fix pass that invents its own work.
---

# release-planning

Turn "what goes into the next release" into a milestone of tickets that a fresh
session can work through **without asking anyone anything**, plus the prompt that
starts that session.

The user sees two moments of work: one batched round of decisions in the middle,
and a finished plan with a launch prompt at the end. Everything else is yours.

Talk to the user in their language. Ticket bodies follow the repo's convention —
look at a few recent issues and write in the language they use. The templates are in
English: translate their headings and prose. Keep the English `Closes #N` / `Refs #N`
keywords, because trackers only parse those in English, and the English `Depends on:`
line, because `check_plan.py` and the run parse it. Identifiers, paths and commands
stay verbatim.

Files in `references/` say `<this skill's directory>/`; that is `${CLAUDE_SKILL_DIR}/`.

## Why this skill is shaped the way it is

It is distilled from earlier autonomous release runs. They worked, and they also
failed in ways that were **visible at planning time** and only discovered during the
run or at merge.

`references/lessons.md` lists each failure with the step that now prevents it; read it
once per run, it is short. The retro of each run (Phase 0, step 7) proposes new
lessons; `references/retro.md` says where they go.

## Phase 0 — Orient

Establish these facts before reading any ticket. Write them to the top of a scratch
file (`$SCRATCH/release-plan/context.md`, scratchpad dir if the session has one) —
later phases read from it.

1. **Repo and base.** `git fetch origin`; default branch from
   `git symbolic-ref refs/remotes/origin/HEAD`. Work from `origin/<base>`, not the
   branch the session started on — worktrees are often weeks behind. If the repo
   has a separate integration branch (e.g. `develop`), CLAUDE.md or recent PR bases
   will say so; PRs target that one.
2. **Tracker.** Detect per `references/trackers.md` (GitHub via `gh`, Gitea via its
   MCP, Jira via Atlassian MCP, else plain markdown files in the repo). CLAUDE.md
   often says where new tickets go — that beats the remote URL.
3. **Conventions.** Read CLAUDE.md / AGENTS.md and `.claude/rules/`. Pull out: the
   gate commands CI runs, hard boundaries (deps, schema, CI, signing, secrets, any
   named invariant), commit and branch conventions, git rules (may the agent open
   PRs? must a human review first?), which platforms a change must cover.
4. **Existing runbook.** Look for a document that tells an unattended session how
   to work a ticket: `docs/AUTONOMOUS_TICKETS.md`, `docs/CLAUDE_CODE_PROMPT.md`,
   `RUNBOOK`, an "autonomous" section in CLAUDE.md. Its presence decides Phase 7.
5. **Release mechanics.** Current version and where it lives, last release tag
   (`git describe --tags --abbrev=0` or the release-tag pattern), and the skill or
   script that ships a build (a release skill if one is installed, a fastlane lane, a
   Makefile). The plan ends where that begins. Read the CI workflows for deploy-on-merge: what a
   merge to base ships goes into the runbook and the tracking ticket (lesson 9).
6. **Machine.** How many builds can run at once on this machine (CLAUDE.md usually
   says — a shared Mac hosting CI runners means 1), what needs to be running for
   gates (Docker, emulator, simulator, local server), whether physical devices are
   connected (`adb devices`, `xcrun devicectl list devices`), and whether git hooks
   run builds (`git config core.hooksPath`, `$(git rev-parse --git-common-dir)/hooks`
   — a pre-commit running detekt makes every commit a build). Don't start anything —
   just record.
7. **Previous run.** If an earlier release was planned this way (a milestone with
   a tracking ticket, a `docs/release-*/` dir), run the retro from
   `references/retro.md` first. Its unfinished tickets become candidates, and its
   lessons go into this plan's runbook and, when generic, where `references/retro.md`
   says. The retro is also a standalone mode ("evaluate the autonomous run") — then
   stop after it.

## Phase 1 — Collect hard state

Read the backlog as evidence, not as a to-do list. Tickets drift: some are already
done, some describe code that no longer exists, some are being worked on right now.

- **Open tickets, full bodies and comments**, dumped to scratch files (one call per
  page, not one per issue). Titles alone hide decisions made in comments.
- **Since the last release:** merged PRs and closed tickets. They tell you what the
  release already contains and what was half-finished.
- **Plans and open questions** in the repo: roadmap, specs, a `QUESTIONS.md`,
  decision records. A spec with an "open questions" section is a decision the user
  may already have an answer to.
- **In-flight work.** Open PRs, remote branches, `git worktree list`, assignees.
  A ticket with any of these is *not* a candidate — note it as "in flight" and plan
  around its files. Earlier runs found tickets that looked free and weren't.
  When the plan hands a ticket to such a stream ("fix it on branch X before it
  merges"), the tracking ticket gets a check line for it at that stream's merge —
  an earlier run lost three fixes that way.
- **Already done?** For every ticket you intend to keep, grep the code for the
  thing it asks for. Close-worthy ones go to the user as "looks done — close?",
  not silently into the plan.
- **Claimed fixes.** A fix claimed in memory, a handoff or a comment counts only once
  it is found in `origin/<base>` (`git log -S`, file present). One that lived only on
  an unmerged branch shipped as "verified" (lesson 26).

## Phase 2 — Discover (specialist panel)

This phase finds what else would be worth shipping beyond the backlog. Skip it when
the user asked only for triage or a given ticket range, or said no additions; say in
the plan that no panel ran. Otherwise dispatch three read-only subagents **in parallel** (one message, three Agent calls),
each with its prompt from `agents/` plus a per-run context block you append:
the tech stack, the scope (modules / screens), the open-ticket titles, the roadmap,
and the rule "an item one of these already covers is not a finding".

| Agent | Looks at | Prompt |
|---|---|---|
| signal-scout | what users and production say: crash reports, support mail, store reviews, analytics — whatever this project has connected | `agents/signal-scout.md` |
| state-auditor | what the code says: debt that blocks the planned work, test gaps on touched areas, stale docs, TODOs with ticket refs, dependency or platform deadlines | `agents/state-auditor.md` |
| product-ideator | what's missing: dead ends, unused data, half-shipped features, platform parity | `agents/product-ideator.md` |

If the user asks for a deep audit and an audit skill such as `oversight` is installed
and fits the stack, it can replace the state-auditor — but the default is the light
panel; a release plan needs a handful of strong additions, not forty findings.

Merge the three result lists, drop duplicates of existing tickets, and keep the
ones you would actually defend. Three good additions beat twelve.

## Phase 3 — Shape the release

Now draft, in scratch, before asking anything:

- **Theme** in one sentence. A release that can't be summarised is two releases.
- **Items**, each with: source (existing ticket / new from panel / from a spec),
  effort S/M/L (when unsure between M and L, it's L — an agent should not start
  what nobody can bound), and a **shape**:

  | Shape | Meaning | Autonomous run does |
  |---|---|---|
  | `auto-ok` | complete brief, no product choice left | fix-PR with tests |
  | `needs-decision` | a real choice is still open | decision-PR: options with file:line evidence and a recommendation, no production code |
  | `epic` / spec | too big or not yet designed | spec-PR only, no code |
  | human-only | console, store, legal, device sign-off, pricing | nothing — goes to the tracking ticket |

- **Version.** Recommend a number from the content (semver: breaking or
  headline-feature → major; features → minor; fixes → patch). The user's guess in
  the prompt is an input, not the answer — in an earlier run "probably major" became
  a minor once the question was put with the actual scope.
- **Out of scope**, explicitly: deferred items with a one-line reason.
- **Safety-relevant judgment.** Anything where the code encodes a verdict about
  health, money, privacy, security, auth or data loss is `needs-decision` unless
  the user decides it now. An agent that "reasonably" reclassifies something as safe
  is the failure this rule exists for.

## Phase 4 — Decide (one batched round)

Ask only what you cannot derive and what an agent must not guess. Before offering
"decide now per the ticket's own recommendation", check in code that the variant is
buildable without a new boundary exception (schema, dependency); if it is not, name the
exception in the option (lesson 23). Everything with a sensible default is decided by
you and **listed** in the plan as "decided by Claude, with reason" — the user reviews
that list instead of answering it.

Any "decided on the owner's behalf" left by a previous run is re-asked here as a
confirmation; it read as settled, but the owner never saw it (lesson 30). Briefs carry
only decisions with the owner's name and date.

Before the question round, post a short chat table of the proposed additions
(what / why / effort) so the multiSelect question has context. Then use
AskUserQuestion — at most 4 questions per call, recommended option first labelled
"(Recommended)" in the user's language, each option saying its consequence. Typical
questions, pick what applies:

1. **Scope** — which proposed additions go in (multiSelect).
2. **Version** — your recommendation vs. the alternative.
3. **Open product questions** — one question per decision a ticket depends on;
   quote the spec's own recommendation if it has one.
4. **Named exceptions to hard boundaries** — "may #X add dependency Y / one
   migration?" An exception is granted per ticket, named, and never inherited.
5. **Dependent tickets** — stacked PRs (faster, the run keeps going) or wait for
   merge (simpler, but the run stalls at every dependency).
6. **Execution** — parallelism (from Phase 0; ask only if unclear), whether the run
   may use connected devices / emulators, and whether review findings get fixed in
   the same PR or become tickets.

A second round is fine when an answer opens a new question. Don't carry a question
into the tickets — "No open question in a ticket" is what makes it autonomous.

## Phase 5 — Write the briefs

Write each ticket as a file in `$SCRATCH/release-plan/tickets/<KEY>.md` using
`references/ticket-template.md` (front matter: key, title, shape, labels, depends,
files; body: context, decided, exception, what to do, boundaries, done-when,
depends-on). Symbolic keys (`S1`, `NS2`) let tickets reference each other before
they have numbers.

A brief is ready when a fresh session could implement it with only the brief, the
runbook and the repo. The template ends with a readiness checklist; walk it for
every ticket. Two items need special care:

- **Every claim about current code** ("X does Y today", a file path, a function
  name) is verified against `origin/<base>` now, with file:line. The runbook will
  also make the implementer re-verify — but a brief built on a wrong claim sends
  the implementer in the wrong direction first.
- **Done-when** names the tests (including one that must fail against the old
  code), the gates, and for UI or platform work, what gets checked on a device.
  Hardware the automation lacks (a physical TV, a real iPad with two windows) always
  gets a manual test (lesson 28).

Then run the deterministic check:

```bash
python3 ${CLAUDE_SKILL_DIR}/scripts/check_plan.py \
  "$SCRATCH/release-plan/tickets" --repo . --ref origin/<base>
```

It fails on paths that don't exist at the ref, unknown or cyclic dependencies,
and prints the **file-collision matrix** (tickets whose `files:` overlap). For
each collision: make one depend on the other, merge them, or accept it and put the
pair in the merge order. Its output also gives a topological order — use it for
the waves. It flags English hedge words in `auto-ok` briefs; for bodies in another
language, add that language's hedges with `--open-question-word <word>` (repeatable).

## Phase 6 — Confirm and file

Creating a milestone and a dozen issues is visible to anyone watching the repo, so
confirm once: a compact table (key → title → shape → depends → wave) plus the
counts ("N new, M updated, 1 tracking, 1 docs PR"), then "File it?".
One yes covers the whole batch.

Then file, per `references/trackers.md`:

1. Milestone (or release label if the tracker has no milestones).
2. New tickets in dependency order, substituting `{{KEY}}` → `#N` as numbers
   appear. On GitHub use `scripts/file_tickets.py` (it does the substitution and
   the order, `--dry-run` first). Afterwards grep every created body for a leftover
   `{{` — an unresolved dependency line is a ticket the run will mis-order.
3. Existing tickets kept in the release: add milestone + shape label, and a
   **"<version> prep" comment** carrying the brief and the dated decision
   ("Decided: <user>, <date>"). Don't rewrite someone else's issue body.
4. **Tracking ticket** (no shape label, so the run skips it by construction):
   why this version number, streams and order, **merge order** with predicted
   conflicts, the user's manual steps as a checklist (each tied to the ticket it
   blocks), what a merge deploys, your own defaults under "Decided by Claude
   (for review)", the release checklist handing off to the project's release skill
   or script, and "not in this release".
5. Close-worthy tickets from Phase 1 only if the user said so.

## Phase 7 — Runbook and launch prompt

The launch prompt should be short and point at a contract that lives in the repo —
a contract can be reviewed, versioned and reused next release; a 200-line prompt
pasted into a chat cannot.

- **No runbook yet:** create `docs/AUTONOMOUS_TICKETS.md` from
  `references/runbook-template.md`, filled with this repo's gates, hard boundaries,
  traps (from CLAUDE.md), PR language and tracker commands. This is the single
  biggest reason the best earlier run went well — it had one.
- **Runbook exists:** amend only what this release needs (e.g. the stacked-PR rule,
  the exceptions clause) and add or refresh its "milestone orchestrator" section.
- **Contradiction check:** read the runbook's hard boundaries against every ticket.
  Also confirm every file the boundaries name still exists at `origin/<base>` — a
  boundary on a deleted file protects nothing (lesson 22). A ticket that must touch
  something the contract forbids needs a named exception in its body — or the contract
  is wrong for this repo (one said server deploys were manual; every merge
  auto-deployed).

Put the runbook changes, a decision record if the repo keeps them, and a short
plan file (if the repo keeps plans in docs) into **one docs PR**, following the
repo's git rules — if they say a human reviews before anything is committed or
pushed, stage by explicit path and stop. The autonomous run reads the runbook from
`origin/<base>`, so this PR must be merged before launch; say so.

Then write the launch prompt from `references/launch-prompt.md`. It has a fixed
skeleton — orchestrator that never writes code, candidate → order → dispatch →
verify-don't-trust → review → report loop, hard limits, machine-safety rules, a
finish that comments on the tracking ticket and writes an evidenced-vs-claimed
handoff — and ends with the activation sentence the user sends to switch autonomy
on. The prompt describes guard rails; it never grants them.

## Phase 8 — Hand over

Final chat message, in this order:

1. **Release <version> — <theme>**, and the tracking ticket link.
2. **Streams table** — stream → tickets with arrows → PR shape → wave.
3. **What I added** from the panel, one line each with why (or that no panel ran).
4. **Decided by me** — defaults you chose, with reasons. This is where the user
   catches a wrong assumption cheaply.
5. **Before you launch** — preflight checklist: merge the docs PR; start Docker /
   emulator / local server as the gates need; free disk; connected devices if
   allowed; the user's manual steps that block wave 1.
6. **The launch prompt** in a fenced `text` block, followed by the activation
   sentence on its own line.

Keep FYI findings (crash data clean, a ticket closed as done) to a short list at
the end — they matter, but not before the launch prompt.

## Boundaries of this skill

It plans and files; it writes no production code, merges nothing, and changes no
CI, dependency or release config. The only repo change is the docs PR from
Phase 7. It never launches the autonomous run itself — the user does, after
merging the docs PR, by pasting the prompt into a fresh session.
