# oversight

Two skills that review a Kotlin Multiplatform or native Android repo with a panel of specialist agents,
and a third that turns a repo's state into a roadmap and works through it with you. The two review skills
share the panel, the finding format and the rotation file in `docs/oversight/`, and keep separate state,
so they can run side by side.

| | `oversight` | `autonomous-oversight` |
|---|---|---|
| Result | A report, then plans for the findings you pick | Open pull requests, issues and a report |
| Changes your code | Never | Yes, in disposable worktrees |
| Asks you | At the end, which findings to plan | Nothing between start and report |
| Use it when | You want an honest look at a repo | You trust the findings and want them fixed |

Start with `oversight`. Before the first real autonomous run, use `--dry-run`. To have the next move
decided for you and carried out step by step with your approval, use [`autopilot`](#autopilot).

A finding is an agent's reading of the code, not a confirmed bug. On a large scope expect some false
positives, and check a few findings in the code before you judge the report as a whole.

## oversight

Run `/oversight:oversight`, or ask for a project review, an audit or a health check. Good for a regular
check of what changed, a first look at an unfamiliar repo, or feature ideas anchored in the existing code.

It isn't for executing a backlog or auditing docs and `.claude` setup. If the repo has its own
`*-oversight` skill, that one is used instead.

### How it works

**1. It picks the scope.**

| Mode | Runs when | Reviews |
|---|---|---|
| A: diff | There are commits since the last run | What changed since then |
| B: rotation | No new commits, or `--rotate` | The next area in `docs/oversight/rotation.md` |
| C: targeted | You name a path | That path |

The rotation file is generated once, stays yours to edit and is never regenerated, so repeated runs walk
the whole codebase. On the first run the skill asks for a baseline: `HEAD~10`, a specific commit, or no
diff. Outside git only modes B and C work.

**2. It sizes the panel to the scope.** A small diff, roughly under 200 changed lines in one module, needs
no subagents. Ask for a full audit to run all five.

| Agent | Looks for | Runs when |
|---|---|---|
| bug-hunter | Defects in the Kotlin source | The scope has Kotlin source |
| convention-keeper | Breaches of `CLAUDE.md` and other convention files | Convention files exist |
| architecture-reviewer | Module boundaries, structure, build setup | Modes B and C, or a diff that spans modules, moves files or touches Gradle |
| compose-and-coverage | Composable problems and logic without tests | Modes B and C, or a diff that changes composables or non-trivial logic |
| feature-ideator | Ideas anchored in the existing screens | Modes B and C with screens in scope, `--ideate`, or on request |

The report states who ran and why the others didn't.

**3. It merges the findings.** Invalid ones are dropped, duplicates on the same lines merged, and past 25
findings the low-confidence ones go. The rest are sorted by severity and numbered F1, F2 and so on. The
numbers don't change, so you can refer to them later.

**4. You pick what gets a plan.**

| Reply | Result |
|---|---|
| `F1, F3` | Plans for those findings |
| `all high`, `all bugs`, `all` | Plans for that set |
| `F2 no, others yes` | Everything except F2 |
| `F1 sketch only` | A heading and a few bullets instead of a full plan |
| `skip` | No plans |

A plan holds the goal, files to change, test-first steps and verification commands.

### What a finding looks like

Invented example:

```markdown
### [F1] high · bug · SyncRepository.kt:84-97
**A failed upload marks the item as synced**

`markSynced()` runs after the `try` block, so it also runs when the upload throws. The item is
never retried and the user's change stays only on this device.

**Confidence:** high
**Suggested fix:** Move `markSynced()` inside the `try`, and pin it with a test that makes the upload fail.
```

### Options

| Option | Effect |
|---|---|
| `<path>` | Review that path (mode C) |
| `--rotate` | Take the next rotation area even if there are new commits |
| `--since=<sha>` | Review the diff from that commit |
| `--ideate` | Ask for 4-8 feature ideas instead of 1-3 |
| `--plans-from=<report-id>` | Skip the review and plan from an older report |

### What it writes

It never edits, stages or commits source code, opens no PRs and sends no messages. It writes only under
`docs/oversight/`, and stages nothing:

| Path | Contents |
|---|---|
| `state.json` | Last reviewed commit and rotation position |
| `rotation.md` | The areas to walk |
| `reports/YYYY-MM-DD-HHMM.md` | One report per run |
| `plans/YYYY-MM-DD-<slug>.md` | One plan per picked finding |

Add `docs/oversight/` to `.gitignore` if you don't want it to show up in `git status`.

## autonomous-oversight

Run `/oversight:autonomous-oversight` by hand or on a schedule. It takes no questions between start and
report. Your control points are starting the run and merging or closing its PRs.

### Before you run it

This skill pushes branches and opens PRs under your name with nobody watching. These limits are not
configurable:

- It never merges, never pushes to the default branch and never force-pushes.
- It never edits dependencies, CI, release or signing config, secrets or the DB schema. Such findings
  become a plan and an issue.
- It never touches your working tree, except for `docs/oversight/`, which it doesn't stage.
- It never opens a PR whose checks fail. The fix is dropped and logged.
- It never implements feature ideas. They stay in the report.
- At most 10 of its PRs are open at once (`--max-prs`). This is a queue, not a quota per run: it fills only
  the slots you have freed by merging or closing earlier PRs.
- On a physical device it never uninstalls the app or clears its data.
- If your `CLAUDE.md` or rules forbid agent PRs before owner review, it stops at a read-only report.

The agent checks lower the risk of a bad PR but don't remove it: review each PR as you would a colleague's.

### How it works

1. **Preflight.** It reviews a fresh copy of the default branch rather than the branch you started on, and
   counts the PRs it already has open.
2. **Review.** Modes A, B and C work as above with the full panel. On a first run it takes `HEAD~10` without
   asking and says so in the report. Mode D, `--issues`, works from open GitHub issues instead. An issue that
   asks an open product question goes to the report rather than being decided.
3. **Triage.** Each finding goes into one bucket:

   | Bucket | Which findings |
   |---|---|
   | Implement | Small or medium effort, high or medium confidence, no hard boundary crossed, and a free PR slot |
   | Plan + issue | Large effort, a design decision, or a hard boundary such as dependencies, schema, CI or a public API |
   | Report only | Feature ideas, low confidence, or something a convention file marks as deliberate |
   | Deferred | Would be implemented, but no slot is free or it conflicts with an open PR |

   Up to four minor tidy-ups in one module can share a PR. Bugs never do.
4. **Baseline.** It runs all checks on the untouched default branch. If they fail it implements nothing,
   since it couldn't tell its own breakage from what was already there.
5. **Implementation.** One finding at a time in its own worktree, test first, with two attempts per finding.
   If the fix overlaps an open PR it stacks on that PR one level deep, or defers.
6. **Safety review.** A fresh agent that shares nothing with the implementer checks each diff for malice,
   forbidden files, scope creep, correctness, project invariants and weakened tests. It can approve, ask for
   one revision round, or reject. A rejected fix is dropped.
7. **Pull requests.** One per finding, with the evidence from the commands that ran, the review verdict and a
   checklist for you.
8. **Report.** PRs and issues, plus everything that didn't ship and why: deferred, rejected, failed. It also
   states what the environment prevented, such as tests skipped with no emulator, and a suggested merge order.

### Options

| Option | Effect |
|---|---|
| `--dry-run` | Review and triage only. The report shows what each finding would get, and state doesn't change |
| `--max-prs=<n>` | Size of the open-PR queue, 10 by default |
| `--issues` | Work from open GitHub issues; can't be combined with a path, `--since` or `--rotate` |
| `--no-ideate` | Skip the feature ideator |
| `<path>`, `--since=<sha>`, `--rotate` | As in `oversight` |

Chat and the report follow your language. PR bodies, issues and plans follow the repo's. Code, commits and
branch names stay in English. Its state is in `docs/oversight/autonomous-state.json`, its reports end in
`-autonomous.md`, and its branches are named `oversight/<date>-<slug>`.

## autopilot

Run `/oversight:autopilot`, or ask what to work on next, for a roadmap, or to continue the roadmap. It acts
as a tech lead across sessions: it decides the next move for the whole codebase, executes the steps you
approve, and keeps a wiki in `docs/` so the next session continues instead of re-analysing.

It isn't for work you have already scoped, such as a bug fix, a named migration or a single feature. For a
one-off audit with no execution, use `oversight`.

### How it works

Each invocation is one cycle.

1. **First run.** It asks once to create `docs/log.md` and `docs/roadmap.md`. If your `CLAUDE.md` forbids new
   docs, it offers a one-time exception or `docs/claude/`; declined, it works from memory and says what that
   costs. It then writes a health report: build and tests, dependencies, code quality, structure, docs, repo
   hygiene and security, delegating to `oversight` on a Kotlin Multiplatform or Android repo. The top three
   moves become the first proposal.
2. **Orient.** Later runs start from the wiki, not from scratch.
3. **Propose.** Always the same shape: what it will do this cycle (one to five items), what it won't touch, the
   skills and agents it will use, the verification commands, the roadmap change and the risk.
4. **Wait.** Nothing starts without your explicit approval, even after "just go".
5. **Execute.** Small, reversible steps. After each change it runs the verification plan, and every "works"
   names the command and its output. On a failure it stops, finds the cause and logs a `blocked` entry.
6. **Log.** A log entry, updated roadmap statuses, and an offer to commit if code changed.

### What it never does

Inside an approved cycle it reads, runs read-only commands, makes the approved changes and trivial fixes that
block them, and edits the wiki. Everything else waits for your approval:

- dependencies, the DB schema or a public API
- build, CI or release config, secrets or signing
- any git write, destructive commands, or files outside the project
- work outside the proposal; new ideas go to the roadmap

It never deletes roadmap items and never leaves a dirty tree unmentioned. Your and the repo's instructions
override it.

### What it writes

| Path | Contents |
|---|---|
| `docs/log.md` | Append-only log of cycles, fixes and blocks, with each health report's metrics |
| `docs/roadmap.md` | Items under P0, P1 and P2 with a status; an existing roadmap keeps its format |
| `docs/health.md` | The current health snapshot, overwritten; a refresh is proposed when it is older than two weeks |

## Requires

- **All three:** git. **`oversight` and `autonomous-oversight`:** Python 3, on a Kotlin Multiplatform or Android repo.
- **`autopilot`:** any stack; the project's build and test tools for the verification plan.
- **`autonomous-oversight`:** the project's build and test tools and a suite that passes, since verification
  relies on it. `gh` for PRs and issues: without it the run leaves local branches and puts issues in the
  report. Mode D can't run without it. An emulator or simulator is needed only for UI checks.

A full run costs real time and tokens: it starts several agents, and builds and tests after every fix.
