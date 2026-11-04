# claude-skills

Skills for [Claude Code](https://code.claude.com). Each one is its own plugin, so you install only
what you need: every skill listed in a session costs context on every turn.

| Plugin | What it does |
|---|---|
| [context-diet](plugins/context-diet) | Shrinks what every session loads at start, and changes only what you approve |
| [test-review](plugins/test-review) | Decides whether each Kotlin, Android or KMP test earns its CI time, for a diff or a whole suite |
| [handoff](plugins/handoff) | Writes the prompt that carries a session's work into the next one, from hard state rather than recall |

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

## Layout

```text
.claude-plugin/marketplace.json     lists every plugin
plugins/<name>/
  .claude-plugin/plugin.json        name, version, description
  README.md                         what it does, what it needs
  skills/<name>/SKILL.md            the skill, with anything it bundles
  tests/                            tests for bundled scripts, where there are any
```

To add a skill, add its folder under `plugins/`, list it in `marketplace.json` and in the table above,
then run `claude plugin validate .` from the repo root.

## License

[MIT](LICENSE)
