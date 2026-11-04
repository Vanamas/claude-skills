# context-diet

Makes a fresh Claude Code session start lighter without losing a rule that carries a decision. It
reports first, changes only what you approve, and backs up whatever it changes outside git.

## When to use it

Use it when a fresh session already burns a large share of the context, when instructions have grown over months, or when plugins and rules
written for one project load in all of them. It isn't about the fewest tokens: the aim is that what loads every turn earns its place. Rules that
record an owner decision, an invariant the code doesn't show or a lesson from an incident stay, even when they're long.

## What it does

1. **Measures** what loads at start, per repo, with a read-only script.
2. **Finds the waste:** rules without `paths:`, rules written for another repo, duplicates, stale
   permissions, instructions a setting could enforce.
3. **Moves things where they belong:** a scoped rule, a skill, a hook, a setting.
4. **Sets plugins per repo**, based on where each one is really used.
5. **Prunes memory:** resolved entries in `MEMORY.md`, sorted into delete and verify.
6. **Verifies:** it measures again and reports before and after.

It works on one repo or on all of them.

Everything goes into one report first, with the expected saving per change, each marked **personal** or **shared**. You can pick only some parts.
Changes to shared files go through a small branch and your repo's review process, since they change what teammates' sessions load. Files outside git
get backed up first.

| It is | It belongs in |
|---|---|
| A fact needed in every session | `CLAUDE.md`, short |
| About one area of the code | A rule with `paths:`, or that subdirectory's `CLAUDE.md` |
| A long procedure used now and then | A skill |
| Something that must always happen | A hook or a setting |
| A note for maintainers | An HTML comment, or a doc nothing loads |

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
