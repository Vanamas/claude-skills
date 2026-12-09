# claude-skills

Skills for [Claude Code](https://code.claude.com). Each one is its own plugin, so you install only
what you need: every skill listed in a session costs context on every turn.

| Plugin | Skills | What it does | For |
|---|---|---|---|
| [context-diet](plugins/context-diet) | `context-diet` | Measures what every session loads at start, then finds what doesn't earn its place: rules without a scope, duplicates, plugins a repo never uses, resolved memories. Changes only what you approve. | Any repo |
| [test-review](plugins/test-review) | `test-value-review`, `test-suite-audit` | Decides per test whether to keep, merge, move to a cheaper layer or delete it, for a plan or a PR. The audit does the same for a whole suite, and adds CI cost and gaps on critical paths. Proposes changes and deletes nothing existing. | Kotlin, Android, KMP |
| [handoff](plugins/handoff) | `handoff` | Writes the prompt that carries a session's work into the next one, using git and forge state rather than recall. Separates what has evidence from what is only claimed, and can start the new session for you. | Any repo |
| [oversight](plugins/oversight) | `oversight`, `autonomous-oversight`, `autopilot` | Reviews a repo with a panel of specialist agents. `oversight` only writes a report and plans for the findings you pick. `autonomous-oversight` runs unattended: it fixes findings in worktrees, has each diff reviewed, and opens PRs without merging them. `autopilot` keeps a prioritized roadmap in `docs/` and executes the steps you approve, across sessions. | Kotlin, Android, KMP |
| [release-planning](plugins/release-planning) | `release-planning` | Turns the next release into tickets a session can implement unattended, with collisions and merge order checked, your decisions collected in one round, and a runbook and launch prompt. Afterwards it reviews how the run went. It doesn't run the release. | Any tracker; rules lean mobile |
| [cmp-adaptive-layout](plugins/cmp-adaptive-layout) | `cmp-adaptive-layout` | Adapts an app to phones, tablets, foldables and iPhone Duo: an audit, one shared foundation, then one verified screen at a time with a ledger a later session can continue. Still changing. | Compose Multiplatform |
| [ticket](plugins/ticket) | `ticket` | Takes one ticket to a change ready for a PR: settles open decisions up front, implements test-first with a test per acceptance criterion, runs `/simplify` and `/code-review`, checks the change by hand in the running app and drafts the PR. Commit, push and PR wait for your go. | Linear, GitHub, Gitea |
| [worktree-cleanup](plugins/worktree-cleanup) | `worktree-cleanup` | Finds worktrees whose work is finished, reports them by size and age, checks each for uncommitted work, running sessions and open PRs, and moves the ones you pick to the Trash. | Any git repo |
| [docs-and-setup-audit](plugins/docs-and-setup-audit) | `docs-and-setup-audit` | Checks `CLAUDE.md`, README, architecture docs and the changelog against the code, and the `.claude/` rules, skills and hooks for staleness and contradictions. Fixes only what you approve. | Any repo |

Each plugin's README says what it does step by step, what it never does and what it needs.

`autonomous-oversight` opens pull requests under your name without supervision, so
[read its limits](plugins/oversight/README.md#before-you-run-it) first.

## Install

Add the marketplace once:

```bash
claude plugin marketplace add Vanamas/claude-skills
```

Then install what you want, for example:

```bash
claude plugin install context-diet@vanamas
```

Plugin skills are namespaced, so that one runs as `/context-diet:context-diet`.

To use a skill without the plugin system, copy its folder to `~/.claude/skills/`:

```bash
git clone https://github.com/Vanamas/claude-skills.git
```

```bash
cp -R claude-skills/plugins/context-diet/skills/context-diet ~/.claude/skills/
```

Skills in one plugin can depend on each other (`autonomous-oversight` uses `oversight`,
`test-suite-audit` uses `test-value-review`), so copy them together.

## Layout

```text
.claude-plugin/marketplace.json     lists every plugin
plugins/<name>/
  .claude-plugin/plugin.json        name, version, description
  README.md                         what it does, what it needs
  skills/<skill>/SKILL.md           each skill, with anything it bundles
  tests/                            tests for bundled scripts, where there are any
```

To add a skill, add its folder under `plugins/`, list it in `marketplace.json` and in the table above,
then run `claude plugin validate .` from the repo root.

## License

[MIT](LICENSE)
