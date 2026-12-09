# ticket

Takes one ticket from intake to a reviewed, verified change ready for a PR, in one run. It interrupts you as little as possible without
moving any decision from you to the agent: every question is asked once, at the start, and the run stops at the end with everything you
need to say one word.

The repository decides, the skill fills the gaps. The repo's `CLAUDE.md`, `.claude/rules/`, your rules in `~/.claude/rules/` that apply to it,
and the repo's own skills (a PR, test-review, UI-test or release skill) win over every default: build commands, branch names, PR title, ticket
states, who may commit, which test lanes count.

## How it works

1. **Intake: read everything, ask everything, once.** The whole ticket with comments, images, linked specs and designs, parent and siblings.
   It picks the base branch (an epic's branch if sibling PRs targeted one) and a fresh worktree when the checkout carries other work. It numbers
   every Acceptance Criteria item (`AC1`...), names the test that will prove each one, and marks it **visual**, **behaviour** or **none**. The
   planned tests go through a test-value review before any is written. Then every open decision goes into one question round, recommended
   answer first: visual, copy, analytics, public API, scope, the base branch, and whether to commit locally after each green phase. Only then
   is the ticket marked started.
2. **Implement, test-first.** "Before" screenshots of every visual AC item on an existing screen, taken on the base branch. A test of the current
   behaviour before each change; a failing test first for new logic. Results are read from the test reports, not from a green task.
3. **AC gate.** For each `ACn`: the code (`file:line`), the test, the run that saw it pass, and for a bug test, that it failed before the fix.
   Tests that don't earn their place are deleted or merged. Two rounds at most; a gap left after that is named in the report.
4. **`/simplify`** on the branch diff, applied inside the ticket's files only.
5. **`/code-review`** at level `high`. Real and in scope: fixed, with a test that would have caught it. Outside the ticket: a proposed ticket. A
   design or product question: asked, not decided. A false positive: one line on why.
6. **Everything still works.** The repo's full check set after simplify and review changed the code: tests, lint, static analysis, build,
   baseline checks, the UI tests of touched screens, device suites of touched modules. A failure that also happens on the base branch is
   reported with evidence, not fixed here.
7. **Manual check.** It installs the debug build and walks every behaviour and visual AC item in the running app, plus the obvious neighbours:
   back navigation, empty and error states, rotation. "After" screenshots in the same states as the "before" ones go to
   `build/ticket-screenshots/<ticket>/`. A difference the ticket didn't ask for is a question for you.
8. **Sweep.** Comments, KDoc, names and docs describe what the code does now. Every file in the diff belongs to the ticket. Files are staged by
   explicit path.
9. **Hand over.** The PR body goes to `build/pr-body.md`. The final message has an AC table, test counts per suite, what the manual check found
   with before/after screenshots, what simplify and review changed or rejected, and notes for follow-up tickets. Then it asks one question:
   commit, push and open the PR? On yes it commits, merges the base if it moved (re-running tests, stopping on a failure), pushes, opens the PR
   and moves the ticket.

New decisions that come up mid-run are asked as they appear. The run carries on with other work where it can, and stops where it can't.

## Trackers

| | Linear | GitHub | Gitea |
|---|---|---|---|
| Read | Linear MCP: issue, relations, comments, images | `gh issue view --comments` | Gitea MCP, or the API with the token from `git credential fill` |
| Start | `In Progress`, assigned to you | assigned to you | assigned to you; an in-progress label only if the repo uses one |
| PR links it | the ID in the title or branch | `Closes #N` | `Closes #N` |
| After PR | `In Review` | nothing | the review label, if the repo uses one |

A bare `#42` uses the tracker of the `origin` remote. If the tracker can't be read, it asks for the ticket text once.

## What it never does

- Decide a design, copy, analytics, API or scope question.
- Fix code outside the ticket, or file a ticket without your go.
- Invent a tracker label or state.
- Run a whole device suite on a device you keep for yourself, wipe app data on it, or sign in on it.
- Hand over a visible change it hasn't seen running in the app.
- Commit, push or merge before your go, beyond the phase commits you agreed to at intake.
- Re-dump a baseline of a module the ticket didn't touch.
- Report "tests pass" without the counts from every lane it names.

## Use

Run `/ticket:ticket AND-1234`, `/ticket:ticket #42`, or pass an issue URL or pasted ticket text. Options: `--base <branch>` overrides the base
branch, `--no-ui-test` when you say the ticket has no UI flow to drive.

## Requires

- git, and a repo whose `CLAUDE.md` names its check set.
- A tracker: the Linear MCP server, `gh` for GitHub, or the Gitea MCP server or API access for Gitea. Without one, paste the ticket text.
- `gh` or the Gitea API to open the PR.
- For the manual check: whatever runs the app, such as `adb` or the `android` CLI, the iOS Simulator, or browser tools.
- Built-in `/simplify` and `/code-review`.

Optional:

- [`test-review`](../test-review/) for the test-value review in intake and the AC gate. Without it, a repo-local test-review skill or the same
  judgement inline.
- The Claude desktop app for the one-click final question, sending screenshots and binding the PR to the session. Elsewhere the question is the
  last line of the message and screenshots are listed by path.
