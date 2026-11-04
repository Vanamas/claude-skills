# context-diet

Makes a fresh Claude Code session start lighter without losing a rule that carries a decision. It
reports first, changes only what you approve, and backs up whatever it changes outside git.

## What it does

1. **Measures** what loads at start, per repo, with a read-only script.
2. **Finds the waste:** rules without `paths:`, rules written for another repo, duplicates, stale
   permissions, instructions a setting could enforce.
3. **Moves things where they belong:** a scoped rule, a skill, a hook, a setting.
4. **Sets plugins per repo**, based on where each one is really used.
5. **Prunes memory:** resolved entries in `MEMORY.md`, sorted into delete and verify.
6. **Verifies:** it measures again and reports before and after.

It works on one repo or on all of them.

Sample output of the measuring script:

```text
## ~/code/my-app

   bytes  ~tokens  scope        file
   17922     5121  always       ~/code/my-app/CLAUDE.md  <- over 200 lines
    2836      810  always       ~/.claude/rules/other-project.md
    4965     1419  path-scoped  ~/code/my-app/.claude/rules/presentation.md
    1047      299  path-scoped  ~/code/my-app/.claude/rules/old.md  <- `paths:` matches no tracked file

Always loaded: 20758 bytes, about 5931 tokens
```

The script prints paths and sizes, never file contents.

## Use

Run `/context-diet:context-diet` when installed as a plugin, or `/context-diet` when copied to
`~/.claude/skills/`. See the [main README](../../README.md#install) for installing.

The skill only runs when you call it. It sets `disable-model-invocation: true`, so it adds nothing to
the context of your sessions until then.

Requires Python 3.9 or newer and git. Tested on macOS; written for Linux too.

## How it relates to built-in commands

Start with `/context`, `/doctor` and `/skill-doctor`. They show the real totals and propose
`CLAUDE.md` trims, and this skill uses their findings instead of repeating them. It adds scoping
rules, moving content out of instructions, per-repo plugins, memory pruning, several repos at once,
and one approval step for all of it.

Sizes from the script are estimates, and the harness share (system prompt, tools, skill listing) is
visible only in `/context`.

## Keeping it accurate

Loading details change between Claude Code releases. The facts in the skill match the
[docs](https://code.claude.com/docs/en/memory.md) as of November 2026. If you find one that has
changed, please open an issue or a pull request.

Run the tests from the repo root:

```bash
python3 -m unittest discover -s plugins/context-diet/tests
```
