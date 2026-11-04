# oversight

Two skills that review a Kotlin Multiplatform or native Android repo with a panel of specialist
agents. They share the panel, the finding format and the state in `docs/oversight/`.

| | `oversight` | `autonomous-oversight` |
|---|---|---|
| Result | A report, then plans for the findings you pick | Open pull requests, issues and a report |
| Changes your code | Never | Yes, in disposable worktrees |
| Asks you | At the end, which findings to plan | Nothing between start and report |
| Use it | Any time you want an honest look at a repo | Once you trust the findings and want them fixed |

Start with `oversight`. Before the first real autonomous run, try `--dry-run`.

## oversight

Run `/oversight:oversight`, or ask for a project review or health check.

1. **Picks the scope.** New commits since the last run are reviewed as a diff. With no new commits it
   takes the next area from `docs/oversight/rotation.md`, which it generates once and you can edit, so
   repeated runs walk the whole codebase. A path reviews just that path.
2. **Sizes the panel to the scope.** A small diff is reviewed without subagents.

   | Agent | Looks for |
   |---|---|
   | bug-hunter | Defects in the Kotlin source |
   | convention-keeper | Breaches of your `CLAUDE.md` and other convention files |
   | architecture-reviewer | Module boundaries, structure, build setup |
   | compose-and-coverage | Composable problems and logic without tests |
   | feature-ideator | Feature ideas anchored in the existing screens |

3. **Writes a report** to `docs/oversight/reports/`, with findings merged, deduplicated, sorted by
   severity and numbered F1, F2 and so on.
4. **Plans on request.** Reply `F1, F3`, `all high` or `skip`. Each pick gets a plan in
   `docs/oversight/plans/`: goal, files, test-first steps and verification commands.

It never edits, stages or commits source code, opens no PRs and sends no messages.

Options: a path, `--rotate`, `--since=<sha>`, `--ideate` for more ideas, `--plans-from=<report>` to plan
from an older report. If the repo has its own `*-oversight` skill, that one is used instead.

## autonomous-oversight

Run `/oversight:autonomous-oversight` by hand or on a schedule. It runs the same review, then:

1. **Triages** each finding. Small and medium fixes with an obvious approach get implemented. Large
   ones and anything crossing a hard boundary become a plan and an issue. Feature ideas stay in the
   report.
2. **Implements** one finding at a time in its own worktree, test first, and runs the checks.
3. **Reviews each diff adversarially.** A separate agent that did not write the code checks safety,
   forbidden files, scope, correctness, project invariants and test integrity. It can veto.
4. **Opens one PR per finding** and writes a report.

### Before you run it

This skill pushes branches and opens PRs under your name with nobody watching. These limits are not
configurable:

- It never merges, never pushes to the default branch and never force-pushes.
- It never edits dependencies, CI, release or signing config, secrets or the DB schema.
- It never touches your working tree, except for `docs/oversight/`, which it doesn't stage.
- It never opens a PR whose checks fail; the fix is dropped and logged.
- At most 10 of its PRs are open at once (`--max-prs`). It fills only the slots you have freed by
  merging or closing earlier ones.
- If your `CLAUDE.md` or rules forbid agent PRs before owner review, it stops at a read-only report.

The agent checks reduce the risk of a bad PR but don't remove it: review each PR as you would a
colleague's.

Options: `--dry-run` shows what it would do and leaves no trace but a report, `--issues` works from open
GitHub issues instead of a review, `--no-ideate` skips the ideator; the path, `--since` and `--rotate`
work as above. Without `gh` or a GitHub remote it leaves local branches and files no issues.

## Requires

Python 3 and git. `autonomous-oversight` also needs `gh`, and the project's build and test tools. It
is written for repos with a working test suite, since verification relies on it.
