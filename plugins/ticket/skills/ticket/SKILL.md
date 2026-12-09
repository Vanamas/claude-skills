---
name: ticket
description: >
  Use to take one ticket from start to a reviewed change ready for a PR, in one go: read it,
  settle every open decision up front, implement test-first, prove each Acceptance Criteria item
  with a test, then /simplify, /code-review, re-verify everything, check it by hand in the running
  app (with before/after screenshots of a visual change) and prepare the PR. It stops only
  for decisions and for the go to commit, push and open the PR. Works with Linear, GitHub issues and
  Gitea issues, in any repo. Invoked as `/ticket:ticket AND-1234`, `/ticket:ticket #42`, or with
  an issue link.
  Also in Czech: "vyřeš tiket", "udělej AND-1234", "dotáhni tiket až do PR", "vyřeš to, otestuj,
  simplify, review a PR".
---

# One ticket, start to PR

The goal is as few interruptions as possible **without** moving any decision from the user to the
agent. So every question is asked once, at the start (phase 1). After that the run goes on alone and
stops at the end (phase 9) with everything the user needs to say one word.

**The repository decides, this skill fills the gaps.** Its `CLAUDE.md`, `.claude/rules/`, the
user's rules in `~/.claude/rules/` that apply to it, and the repo's own skills, if it has any (such
as an `open-pr`, `test-review` or `ui-test` skill, a release or deploy skill), win over every
default below: build commands, branch names, PR title,
ticket states, who may commit, which test lanes count. Read them in phase 1, before planning.

Keep the plan list (`update_plan`, or the todo list) to the phases below, because the user follows the run there.

## Arguments

`/ticket:ticket <ticket> [--base <branch>] [--no-ui-test]`

- `<ticket>` is an ID (`AND-1234`, `#42`, `42`), an issue URL, or pasted text.
- `--base` overrides the base branch phase 1 would pick.
- `--no-ui-test` is only for when the user says the ticket has no UI+API flow. It is reported, not
  decided by the agent.

## Trackers

Pick the tracker from the argument:

- a `linear.app` URL or `ABC-123` with Linear tools loaded → Linear;
- a `github.com/.../issues/N` URL → GitHub;
- a URL on a Gitea host → Gitea;
- a bare `#42` or `42` → the tracker of the `origin` remote.

If the tracker cannot be read, ask for the ticket text once. Never guess its content.

| | Linear | GitHub | Gitea |
|---|---|---|---|
| Read | `get_issue` with relations, `list_comments`, `extract_images` on description and comments; parent, sibling sub-issues, project | `gh issue view N --comments --json title,body,labels,assignees,comments,milestone`; linked issues and PRs (`gh issue view` / `gh pr list --search`); images via the URLs in the body | `mcp__gitea__*` when loaded (it is project-scoped); else the API with `curl` and the token from `git credential fill` for the host (`/api/v1/repos/{owner}/{repo}/issues/{n}` and `/comments`) |
| Start | state `In Progress`, assign `me` | `gh issue edit N --add-assignee @me` | assign yourself; set an in-progress label only if the repo already uses one |
| PR links it | the ID in the title or branch | `Closes #N` in the body | `Closes #N` in the body |
| After PR | state `In Review` | none; the PR shows on the issue | the review label, if the repo uses one |
| New ticket | `save_issue` in Triage, unless the repo says otherwise | `gh issue create` | MCP `issue_write` or the API |

- Comments override the description where they disagree; the newest wins.
- Labels and states come from what the repo and the tracker already use. **Never invent a label or
  a state.**
- Read any spec or design the ticket links to: Figma, a doc, another issue.
- A ticket with no Acceptance Criteria section: derive a numbered checklist from its text, and
  have the user confirm it in the phase 1 question round.

## Phase 1 - Intake: read everything, ask everything, once

1. **The ticket, whole**, as **Trackers** describes.
2. **Mark it started** (the Start row), where the repo or the user's memory says so - but only
   once step 6's answers keep the ticket in scope, so a ticket that turns out to be someone
   else's or a different ticket is not left In Progress.
3. **Base branch and worktree.** Use the repo's main branch (`develop` / `main`) unless the ticket belongs
   to an epic or a stack with its own branch: check which branch its sibling PRs targeted. Name the
   branch by the repo's convention (CLAUDE.md, recent `git branch -r`), else `<type>/<id>_snake_case`.
   Use a new worktree when the current checkout carries other work, and do the repo's
   fresh-checkout steps (local properties, submodules). A session that cannot make a worktree
   itself (a project thread started without the Worktree option) does not work in a checkout that
   carries other work: say so in step 6 - the fix is a new thread with that option on.
4. **AC checklist.** Number every item (`AC1`...). Next to each, write how it will be proven:
   - which unit test,
   - which UI / end-to-end test,
   - or "not testable - why";

   and whether the user will see it in the app: **visual** (layout, copy, colour, a new or changed
   screen), **behaviour** (a flow, a result on screen), or **none** (build, refactor without a visible
   effect). This decides phase 7 and whether phase 2 starts with "before" screenshots.

   Run the planned tests through the repo's own test-review skill, or `test-value-review` (from the
   `test-review` plugin) when it has none, **now**, before writing them. With neither installed,
   apply the same judgement yourself: one risk per test, at the lowest layer that catches it.
5. **Read the code it touches** enough to know the shape of the change. Use an `Explore` subagent
   for a wide sweep. Find existing helpers, fakes, fixtures and test steps before planning new
   ones. Check the files you will change against the repo's size limits and lint baselines: a file
   over its limit, or one with baseline entries you would have to clear, is a scope question for
   step 6, not a surprise in phase 4.
6. **Collect every open decision** and ask them in **one** `AskUserQuestion` round (up to 4
   questions per call; if there are more, make a second call right away, never later in the run).
   Put the recommended option first in each. What counts:
   - anything visual, copy, analytics, public API / config / integrator change, any AC item too
     vague to test;
   - scope: an AC item that looks like a separate ticket; an adjacent bug already visible; a file
     the change would have to split or take out of a lint baseline;
   - the base branch, if step 3 was not clear-cut;
   - **commit rhythm**: "commit locally after each phase whose tests pass, and merge
     `origin/<base>` before the final checks" (recommended) or "nothing committed until the end".
     Ask it when the ticket has several independent steps or `origin/<base>` moves often; a merge
     is a commit, so without this answer phase 6 does not merge.

   With no open decision, say so in one line and go on without asking.
7. **Write the plan** (files, order, tests) as the `update_plan` items' detail, not in chat.

From here the run is unattended. If a **new** decision appears later:
- if the work can continue around it (another AC item, tests), ask and continue with that;
- otherwise ask with `wrap_up` `blocked: true` (a session without `wrap_up` asks it as the last
  line of its message and stops).

Never pick an answer to a product or design question and move on.

## Phase 2 - Implement, test-first

**"Before" screenshots first**, when an AC item is visual and changes a screen that already exists:
the branch is still the base branch now, so build and install it, reach each affected state and
take the shots as phase 7 describes, naming them `-before`. Write down how each state was reached
(navigation path, fixture, account) - phase 7 replays exactly that. A new screen has no "before".

- For each class the change touches, write a test of its **current** behaviour first, then make the
  change. For new logic, write the failing test first and see it fail.
- Follow the rules the touched files fall under (`.claude/rules/`). Strings and resources go where
  the repo keeps them.
- Run the touched module's unit tests after each step. Read the results from the test reports
  (JUnit XML, xcresult), not from a green task.
- UI / end-to-end tests: use the repo's own way and skill (a `ui-test` skill if it has one,
  Maestro, XCUITest). Run them
  on the device or emulator the repo's rules allow, never one the user keeps logged in for
  themselves, and with no other build running in parallel.
- A multiplatform change is done only when every platform lane ran.

Long builds and device runs go to the background (`run_in_background`); do the next independent
step in the meantime.

## Phase 3 - AC gate

For every `ACn`, list:
- the code that does it (`file:line`),
- the test that proves it (class + method),
- the run that saw it pass (task + count from the report, or the UI-test report),
- for a test written against a bug: that it failed before the fix.

Any item missing one of these goes back to phase 2.

Then run the repo's test-review skill (or `test-value-review`, if installed) over every test the
branch adds, and delete or merge
what it says does not earn its place. Its verdicts apply only to tests written in this session.

Two rounds of the gate at most. A gap still open after that goes into the final report, named, not
hidden.

## Phase 4 - /simplify

Invoke `simplify` on the branch diff (`origin/<base>...HEAD` plus the working tree). Apply what it
proposes inside the ticket's files. A cleanup in code the ticket did not touch is a note for a
follow-up, not a fix. Re-run the touched modules' tests and the linter.

## Phase 5 - /code-review

Invoke `code-review` at level `high` on the same diff. For each finding:

- **real and in scope** → fix it, add a test that would have caught it, re-run;
- **real but outside the ticket** (adjacent bug, older code) → leave it unfixed; it goes into the report as a
  proposed ticket, with the evidence;
- **a design, product or analytics question** → ask it (phase 1 rules); don't decide it;
- **false positive** → one line on why, in the report.

Re-report the findings with their outcome (`ReportFindings` again, where the session has it). Run one more `code-review` pass
only if the fixes changed more than a few lines.

## Phase 6 - Everything still works

Simplify and review changed code after phase 3 ran, so this is the run that counts.

1. `git fetch origin`. If `origin/<base>` moved and phase 1 agreed to local commits: commit the
   work, then `git merge origin/<base>` (merge, never rebase) and resolve conflicts. Without that
   agreement nothing is committed here: run the checks on the branch as it is, and phase 9's go
   covers the merge (and the re-run it needs).
2. The repo's full check set from its CLAUDE.md: tests, lint, static analysis, build. Use
   `--continue` or the equivalent so one failure does not hide the rest.
   - Clear old test reports with `find . -path '*/build/test-results' -prune -exec rm -rf {} +`, not
     a glob: zsh aborts the whole command on an unmatched glob.
   - Count tests and failures from the reports.
3. Any snapshot / stability / API baseline check the repo runs before a PR. A changed baseline
   caused by this change is re-dumped for **this ticket's modules only**, and the reason goes into
   the PR. One the branch never touched means a regression already on the base branch: stop and
   say so.
4. The UI / end-to-end tests that drive a screen the ticket touched, the whole class.
5. Instrumentation or device suites of the touched modules, one module per run, with the device
   named explicitly.

If something fails and it is this branch's fault, fix it. If it also fails on `origin/<base>`, say
so with the evidence and do not fix it here.

## Phase 7 - Manual check, screenshots

Automated tests prove what they assert; this phase looks at what the user will see. It runs on the
final code, after phase 6. Skip it only for tickets phase 1 marked **none**, and say so in the
report.

1. **Build and install** the repo's debug build on the device or emulator the repo's rules allow for
   manual use (a mock backend with a fake login where the repo has one). Install over the existing
   app; never uninstall, clear data or sign in on a device the user keeps logged in. A flow that
   needs a real account the repo cannot fake: ask the user to log in, then continue.
2. **Walk every behaviour and visual AC item** in the app, by the repo's tools: `adb` / the `android`
   CLI, the iOS Simulator tool, the browser tools for web. Also the obvious neighbours of the change:
   back navigation, an empty or error state the code touches, rotation where the screen allows it.
3. **Screenshots** of every visual AC item, in the same states the "before" shots used (phase 2),
   on the same device: `adb exec-out screencap -p`, the simulator's or the browser's screenshot.
   - Phone portrait always; tablet or landscape too when the change touches layout; dark mode when
     it touches colour.
   - Files go to `build/ticket-screenshots/<ticket>/`, named `ACn-<state>-before.png` /
     `-after.png`. Nothing in it is staged.
   - Look at each pair yourself. A difference the ticket did not ask for, or a mismatch with the
     linked design, is a question for the user (phase 1 rules), never a silent fix.
4. **Something wrong** → back to phase 2 with a test that would have caught it, then phase 6 for
   the touched modules again. Two rounds at most; a gap still open goes into the report, named.

Keep a short log of what was done by hand: it becomes the PR body's "What to test", which then lists
only what neither the tests nor this check covered.

## Phase 8 - Sweep

- KDoc, comments and names describe what the code does **now**. A name from an earlier shape gets
  renamed; grep for the old name across the repo.
- Update the docs the change touches: README, architecture docs, CLAUDE.md where it names the code.
- Check `git diff origin/<base>...HEAD --stat` plus `git status`: every file belongs to this ticket.
  No worktree folders, no submodule pointer drift, no foreign baseline.
- Stage by explicit path, never `git add -A`. With the "commit per phase" answer, the phase commits
  already exist, in the repo's commit convention, with no co-author line.

## Phase 9 - Hand over, then wait for one word

Write the PR body to `build/pr-body.md`, the way the repo's own PR skill (such as `open-pr`), if
it has one, or its recent PRs read.
Default sections:
- Why
- What changed (including behaviour that differs and why)
- Result (runs with counts)
- What to test (only what the diff does not show)
- the test-review table, if one was made
- coverage, if the repo measures it

The title follows the repo's convention. Then write a short final message:

1. **AC table**: `ACn | done / gap | test | run`.
2. **Tests**: per suite, the task, the count from the report, the device; before/after evidence for
   bug tests.
3. **Manual check**: device and backend, what was walked through, what it found; or why it was
   skipped. Send the screenshots with `SendUserFile` where the session has it (before and after
   of one state together, the caption naming the AC item and the state); without it, list their paths. They stay out of the PR: images do not upload through
   the CLI.
4. **Simplify / review**: what changed, and what was rejected and why (one line each).
5. **Notes for tickets**: adjacent bugs and follow-ups found, each with evidence. Not filed yet.
6. **PR**: the title and the path to the body; the branch and its base; whether `origin/<base>`
   still has to be merged.

Then call `wrap_up` with the ask "Commit, push and open the PR?" and the buttons "Yes, open the
PR" / "I'll review the diff first" (without `wrap_up`, that question is the last line of the
message).
Nothing is committed (beyond agreed phase commits), pushed or opened before that answer.

On yes:
1. Commit what is staged. If `origin/<base>` moved and is not merged yet, merge it now, re-run the
   touched modules' tests and lint, and stop on a failure instead of pushing. Then push.
2. Open the PR: with the repo's own PR skill, if it has one, from its step that creates the PR (the body was
   already shown, so the yes covers its approval), else with `gh pr create` or the Gitea API,
   against the base branch.
3. Update any coverage line that names the measured commit.
4. Bind the PR to the session where the app supports it (`ccd_pr`), and move the ticket (the After
   PR row).
5. Reply with the link and a two-sentence summary the user can share.

**Filing the notes as tickets** needs the user's go. When it comes:
- verify each finding first (reproduce it, or read the code path end to end); drop the ones that
  are not user-visible and say why;
- search the tracker for duplicates, done and closed issues included;
- add a "new fact" comment on an existing ticket instead of rewriting its description;
- give new tickets a short product title and their own Acceptance Criteria, and link them to this
  ticket.

## What this skill never does

- decide a design, copy, analytics, API or scope question;
- fix code outside the ticket, or file a ticket without a go;
- invent a tracker label or state;
- run a whole device suite on a device the user keeps for themselves, wipe app data on it, or sign
  in on it;
- hand over a visible change it has not seen running in the app;
- commit or merge before the user's go, beyond what phase 1 agreed;
- re-dump a baseline of a module the ticket did not touch;
- report "tests pass" without the report counts of every lane it names.
