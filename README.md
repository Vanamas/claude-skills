# claude-skills

Skills for [Claude Code](https://code.claude.com). Each one is its own plugin, so you install only
what you need: every skill listed in a session costs context on every turn.

| Plugin | Skills | What it does |
|---|---|---|
| [context-diet](plugins/context-diet) | `context-diet` | Measures what every session loads at start, then shrinks it, changing only what you approve. For any repo. |
| [test-review](plugins/test-review) | `test-value-review`, `test-suite-audit` | Decides whether each test earns its CI time, for a diff or a whole suite. Kotlin, Android, KMP. |
| [handoff](plugins/handoff) | `handoff` | Writes the prompt that carries a session's work into the next one, from git and forge state rather than recall. For any repo. |
| [oversight](plugins/oversight) | `oversight`, `autonomous-oversight` | Reviews a repo with a panel of agents: a read-only report, or an unattended pass that fixes findings and opens PRs. Kotlin, Android, KMP. |
| [release-planning](plugins/release-planning) | `release-planning` | Prepares a release as tickets an unattended session can implement, with a runbook and launch prompt, then reviews how the run went. |
| [cmp-adaptive-layout](plugins/cmp-adaptive-layout) | `cmp-adaptive-layout` | Makes a Compose Multiplatform app adapt to phones, tablets, foldables and iPhone Duo, one screen at a time. Still changing. |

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
