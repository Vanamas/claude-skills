# Launch prompt

Two layers, as in earlier runs:

- **Orchestrator body** — the full loop. Lives in the runbook ("Prompt for the whole
  milestone") so it is reviewed in the docs PR and reused next release.
- **Launch prompt** — 8–15 lines the user pastes into a fresh session. It points at
  the runbook, names this release's specifics, and ends with the activation line.

Write both in the user's language; the English below is only the template's own. The
section name the launch prompt cites must match the runbook's actual heading. Fill
`<…>` from the plan; don't leave placeholders in what you hand over.

## Orchestrator body (goes into the runbook)

```text
You are the orchestrator of the autonomous preparation of release <version> of repo <name>.
Milestone: <version>. Tracking ticket: #<tracking> (don't take that one yourself).
You write no code yourself — you assign tickets to subagents, watch for collisions,
verify their evidence and report. You never merge; merging is <owner>'s.

FIRST
- git fetch origin; from origin/<base> read docs/AUTONOMOUS_TICKETS.md (all of it),
  CLAUDE.md and #<tracking> (order, merge order, manual steps).
- Gate preconditions: <Docker / emulator / local server>. If something isn't running,
  say so right away and postpone the tickets that need it to the end — don't work
  around gates.
- `df -h /`: below 25 GB clean up your own worktrees, below 15 GB stop and say so.
- The self-hosted CI runner (if any) is online (`gh api repos/{owner}/{repo}/actions/runners`); offline → say
  so right away, otherwise CI on the PRs sits in the queue and is cancelled after 24 h.
- Repo where a merge deploys: after each batch of merges compare the running revision's commit with the base head.

LOOP — while there is anything to take:
1. CANDIDATES: milestone tickets labelled auto-ok, then needs-decision (decision-PR),
   then epic (spec-PR). Drop work in progress (worktree / branch / PR / assignee) and
   those whose "Depends on" has no PR yet<, or that have two or more unmerged dependencies>.
2. ORDER: by the waves in #<tracking>; tickets that others hang on first. Tickets from
   the same collision row in #<tracking> never run concurrently.
3. DISPATCH: before every dispatch, `df -h /` again (limits above). At most <MAX_PARALLEL>
   subagent(s) at once (Agent, isolation: "worktree"<,
   model per ticket>). Prompt = the "Prompt (one ticket)" block from the runbook + a rider:
   "Your ticket is #<n>, don't pick another. Base: <origin/<base> | branch of PR #X>.
   Only the exceptions named in #<n> apply. Run gates in the foreground, or in the
   background with a wait for the exit code — NEVER hand back while a gate is running or
   before the PR exists. <Devices: allowed / not allowed.>"
4. VERIFY, DON'T TRUST: the PR exists, targets the right base, its body has Closes/Refs #<n>,
   CI started; git diff --stat <base>...<branch> — record any file outside the ticket's
   `files:`. If no PR appeared: one finishing subagent; not a second time — record why,
   remove the assignee, move on.
5. REVIEW: a fresh subagent<, stronger model,> /code-review high on the PR, or the project's
   review command if that isn't installed (+ /security-review for auth, payments, user data).
   The reviewer reads `gh pr diff`; `gh pr checkout` only in its own isolation: "worktree",
   never in your checkout. Findings: <fix in the same PR via SendMessage to the implementer |
   record in the PR as known and file a ticket>. The PR stays draft until the review fixes and
   the device pass are done; then `gh pr ready` — only ready PRs go into the merge order. A
   review-fix round takes a slot like a new ticket. After review remove the worktree (the branch
   stays on origin).
6. RECORD: a comment on the ticket — PR, gates with counts, what is left for a manual test.
   State lives in the tracker, not in your memory: after an interruption it can be resumed from there.
7. DEVICES<, if allowed>: device verification is a separate pass after each wave. Postpone
   it while load average exceeds <threshold from the runbook, measured at planning time>
   (read uptime right before every install, boot, UI test and xcodebuild, not once),
   and don't skip it silently; record any deviation in the tracker.
   Hardware the automation lacks is a manual test.

HARD BOUNDARIES: never merge, push to <base>, force-push, --no-verify; never
<dependencies, CI, release/fastlane, signing, secrets, schema, repo invariants> —
except an exception named in the specific ticket; never anything outside the ticket (a finding →
a new ticket labelled needs-decision).
MACHINE SAFETY: no defaults write on the global domain, no ./gradlew --stop or killing
other processes, at most <MAX_PARALLEL> builds at once — every agent that runs Gradle counts
(implementer, review fix, reviewer), shut simulators down after tests, scratchpad files
with the ticket/PR number in the name, evidence to
~/.claude/release-evidence/<repo>-<version>/<wave>/ (not /tmp, the scratchpad or build/)<,
physical devices only: …><, every install*/connected* task and adb install only with
ANDROID_SERIAL set to one named device>.

END:
- A comment on #<tracking>: table ticket → PR → shape → base → gates (counts) →
  what didn't run; recommended merge order with the conflicts that showed up.
  Below it, the list of manual tests: files from docs/release-<version>/manual-tests/.
- Handoff for the next session: evidenced (with numbers) vs. claimed, what waits for <owner>.
- To me, in <user's language>: PR links, what waits for me, what didn't run. Don't assume.
```

## Launch prompt (what the user pastes)

```text
You are the orchestrator of the autonomous preparation of release <version> of repo <name>.
git fetch origin and from origin/<base> read docs/AUTONOMOUS_TICKETS.md, section
"Prompt for the whole milestone", and follow it to the letter.
Milestone <version>, tracking ticket #<tracking> (don't take that one yourself).
At most <MAX_PARALLEL> ticket(s) concurrently. Dependent tickets <as stacked PRs | only after merge>.
The only exceptions to the hard boundaries are these, named in the tickets: <#X dependency Y;
#Z one migration> — nothing else.
Devices: <you may use the emulator / connected phones | emulator only | no>.
Review findings: <fix in the same PR | record and file a ticket>.
Never merge, never push <base>, never force-push.
At the end, a comment on #<tracking> with a table ticket → PR → gates → what didn't run,
and the same summary to me in <user's language>.
```

Then, on its own line after the block — the prompt describes guard rails, the user's
message grants them:

> We go autonomous per the runbook: you may commit, push branches and open PRs.
> Merging, pushing to <base>, deployment and production are not allowed.

## How to run it (tell the user)

- Fresh session in a clean checkout of the repo (not another session's worktree).
- Strongest available model for the orchestrator; implementers can be cheaper
  for S tickets if the plan says so.
- Permission mode that allows edits and `gh` without a prompt per call, or the
  run stalls on the first approval while nobody is watching.
- For a multi-night release, the same prompt can be re-run: the candidate step
  skips everything that already has a PR.
