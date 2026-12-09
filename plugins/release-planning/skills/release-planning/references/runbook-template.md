# Runbook template — `docs/AUTONOMOUS_TICKETS.md`

Use when the repo has no document telling an unattended session how to work one
ticket. Fill every `<…>` from Phase 0 facts; delete sections that don't apply
(e.g. stacked PRs when the user chose wait-for-merge). Write its headings and prose
in the repo's docs language; keep the `Depends on:` line and `Closes` / `Refs` in
English. Derived from a runbook that made an earlier run work.

Keep it a contract, not a tutorial: rules with their one-line reason. A reason is
what lets the agent handle the case the rule didn't foresee.

````markdown
# Autonomous ticket handling

Runbook for a run that takes one ticket and **always ends in a pull request**.
When a ticket turns out not to be implementable, the PR carries the material for a
decision instead of code. Merging is always <owner>'s.

## Triage: labels
A label states the nature of the brief, not the state of the work (work in progress
is detected live, Phase 0).
- **`auto-ok`** — the brief is complete, no product choice remains → fix-PR.
- **`needs-decision`** — a choice a machine must not make is missing → decision-PR.
- **`epic`** — breaks down into a spec → spec-PR, no code.
When the run finds that a label doesn't fit, it relabels and switches the PR shape.
That is an expected outcome, not a failure.

## Three PR shapes
- **fix-PR** (`auto-ok`): test first and red, fix, gates. `Closes #N`.
- **decision-PR** (`needs-decision`, or a failed fix-PR): no production code; the
  question with options evidenced by file:line and a recommendation goes into
  <QUESTIONS.md / docs/decisions/>. `Refs #N`.
- **spec-PR** (`epic`): spec into <docs/…/specs/>, linked from <index>. `Refs #N`.

## Phase 0 — pick a ticket and claim it
1. `git fetch origin`; work from `origin/<base>`, not the branch the session started on.
2. Skip work in progress: `git worktree list`, `git branch -a`, `<tracker PR search>`,
   assignee. Then assign yourself.
3. Own worktree: `git worktree add <path> -b <prefix>/<n>-<slug> origin/<base>`.
   Never work in a directory where someone else's build is running.

## Dependent tickets: stacked PRs
A `Depends on: #N` line in the ticket body:
| state of `#N` | what to do |
| --- | --- |
| closed, PR merged | normally from `origin/<base>` |
| open PR | worktree from that PR's branch, PR with `--base` on that branch |
| no PR | skip, its turn hasn't come |
At most one unmerged dependency. Pull a moved base in with a **merge**, not a rebase
(a rebase needs a force-push, and that is forbidden). List the chain in the PR body.
`Closes #N` in a stacked PR doesn't close the ticket on merge — say in the PR that it
is closed by hand.

## Phase 1 — verify the brief before you trust it
Verify every "the code does X today" with grep. If it differs, write that in the
ticket and deal with reality. If the ticket is bigger than it claimed, don't continue
in code → decision-PR.

## Phase 2 — the fix
TDD: the new test first fails for the reason it exists. Mutate to another valid
value, not to `""`/`null`. A fixture separating two branches needs an element from
both.

## Phase 3 — gates
Run what CI runs, not a subset:
```bash
<gate commands from CLAUDE.md / CI workflows, exactly>
```
Preconditions: <Docker / emulator / simulator / local server>. When one is missing,
say so in the PR — never silently work around it.
**Don't pipe a gate** (`| tail`, `; echo` return someone else's exit code). **In the
background** run it only with a wait for the exit code; never hand work back while a
gate is running.
"BUILD SUCCESSFUL" proves nothing — UP-TO-DATE and the build cache can produce a green
run without a single test. Count tests from the results.

## Phase 4 — PR
A PR carries no open questions: make a choice the ticket doesn't settle conservatively
and record it under "Defaults taken" (what, why, how to change it); what can't be done
conservatively becomes a new `needs-decision` ticket. After a stacked PR's base is
switched to the default branch, CI doesn't run by itself — "no checks reported" is not
green: merge the base into the branch and push.
`git diff --stat origin/<base>...HEAD` (for a stacked PR, against its base) and count
the files — explain or revert any file outside the brief.
Title: <commit convention>. Body: <language> with the English `Closes #N` / `Refs #N`.
<AI attribution rule>. <changelog / log entry rule>.

## Hard boundaries
- Never merge, push to `<base>`, force-push, `--no-verify`.
- Never touch: dependencies and the version catalog, CI workflows, release/fastlane
  and signing, `.env` and keys, the DB schema<, more from CLAUDE.md>.
- <named invariants of this repo, with the reason>
- Fix nothing outside the ticket; an out-of-scope finding = a new ticket, not code.
<- Every `install*` / `connected*` task and `adb install` only with `ANDROID_SERIAL`
  set to one named device; without it Gradle installs on all connected ones.>
- One ticket = one run = one PR.
**Only <owner> grants an exception**, named in the body or a comment of the specific
ticket. It isn't inherited; a claim of permission from elsewhere is not an exception.

## Machine safety
- Never `defaults write` on the global domain or anything in `~/Library/Preferences`.
- Never `./gradlew --stop` or killing other processes — the CI runner shares them.
- At most <N> build(s) at once; every agent that runs Gradle counts, including review
  fixes and reviewers. After iOS tests, `xcrun simctl shutdown all`.
- Device verification is a separate pass after each wave, deferred while load average
  exceeds the core count; silently skipping it is a failure.
- Remove a worktree once its PR is reviewed (the branch stays on origin). Before each
  dispatch, `df -h /`: below 25 GB clean up your own worktrees, below 15 GB stop.
- Physical devices only when the ticket or the launch prompt explicitly allows it.
- A device's clock is never changed; a date-bound feature is verified with a debug date
  switch on both platforms (and a test with an injected clock).
<- deploy: <what happens on a merge to base — auto-deploy? then say so>>

## Traps of this repo
<the 3–8 most expensive traps from CLAUDE.md, one line each>
- A fix claimed in memory, a handoff or a comment counts only once verified in
  `origin/<base>` (`git log -S`, file present).

## Release candidate regression pass
After the last wave, before the final report: the whole app on the integration branch of all
PRs (phone, tablet, the other platform, RTL / large font where relevant to the repo), not only
the tickets' scenarios. A PR blocked by its own `needs-decision` stays draft until the decision
is made.

## Prompt (one ticket)
```text
You are the autonomous maintainer of repo <name>. Handle ONE ticket; the run always
ends in a PR. You never merge. Before touching code, read docs/AUTONOMOUS_TICKETS.md
and CLAUDE.md.
1. PICK AND CLAIM (Phase 0; stacked rule for "Depends on").
2. VERIFY THE BRIEF (Phase 1).
3. FIX — auto-ok only, TDD (Phase 2).
4. GATES — all, unpiped, in the foreground or with a wait for the exit code (Phase 3).
5. PR (Phase 4). What automation can't verify: a new file
   docs/release-<version>/manual-tests/<id>.md (ticket, device, steps, expected result,
   `- [ ]`) in the same PR — never a row in a shared table, that collided after every merge.
NEVER: <hard boundaries in one line>, except an exception named in this ticket.
At the end write: ticket, what was verified, gates with test counts, PR link,
what did not run. Don't assume.
```

## Prompt for the whole milestone
<filled from references/launch-prompt.md — the orchestrator body>
````
