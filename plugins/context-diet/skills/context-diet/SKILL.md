---
name: context-diet
description: Shrink what every Claude Code session loads at start, in one repo or across all your repos. Measures the always-loaded instructions, path-scopes rules that only matter in one area, merges duplicates, moves procedures and enforcement out of instructions, sets plugins per repo and prunes resolved memories, then applies only what you approve. Run it when a fresh session already burns a large share of the context.
disable-model-invocation: true
---

# context-diet

Make a fresh session start lighter without losing a rule that carries a decision. Report first,
change after approval, back up whatever is changed outside git.

Fewer tokens is not a goal on its own: the aim is that what loads every turn earns its place.

Scope: the repo in the current directory, unless the user names others or asks for all of them.
To list repos: `ls -td ~/.claude/projects/*/ | grep -v worktrees` (one directory per worktree
otherwise, which makes a loop slow).

## Step 1: Measure

Two sources, and neither replaces the other:

1. **Instructions:** run `python3 "<this skill's directory>/scripts/measure.py" [repo ...]`. Read-only.
   It lists every file with its size and scope, and flags the traps in Step 2. Keep the output as
   the "before" figure. Sizes are estimates (about 3.5 bytes per token in English, fewer in
   languages with many non-ASCII characters).
2. **Harness:** you cannot see this share from here. Ask the user to run `/context` in a fresh
   interactive session and paste the result, and don't guess a total without it. If they also run
   `/skills` (press `t` to sort by tokens) and `/skill-doctor`, use that too.

Then ask them to run `/doctor`, or run its findings past them if already done: it proposes CLAUDE.md
trims and estimates listing costs, and `/doctor prompt-audit` checks instructions for staleness and
conflicts. Don't redo that work. This skill adds what they don't do: scoping rules, moving things to
where they belong, per-repo plugins, memory pruning, and several repos at once. These commands need a
recent Claude Code; if one is missing, say so and carry on.

### What loads when

| Loads at start, every session | Loads on demand |
|---|---|
| Managed, `~/.claude/CLAUDE.md`, `CLAUDE.md` / `CLAUDE.local.md` in the working directory **and every parent**, `.claude/CLAUDE.md` | `CLAUDE.md` in a subdirectory, when a file there is touched |
| `~/.claude/rules/` and `.claude/rules/` files without `paths:` | Rules with `paths:`, when a matching file is read or edited |
| Anything pulled in by `@import` from the above: an import organises, it does not save | Full body of a skill, when invoked |
| First 200 lines or 25KB of `MEMORY.md` | Memory topic files |
| Skill names and descriptions, MCP tool names and server instructions | MCP tool schemas (deferred by default) |

Block-level HTML comments are stripped before loading, so maintainer notes in them are free.

## Step 2: Find the waste

- **Broken scoping.** `paths:` is the only key a rule reads: `globs:` is silently ignored, and a rule
  whose YAML fails to parse loads always. A glob matching no file means a rule that never loads. Also
  check that an index in `CLAUDE.md` describes the scope the files really have.
- **Missing `paths:`.** A rule that only concerns one area (backend tests, release notes, a domain
  glossary) but loads everywhere.
- **Rules for another repo.** A rule in `~/.claude/` written for one project loads in all of them.
  Move it into that repo: `.claude/rules/` if the team shares it, otherwise a gitignored
  `CLAUDE.local.md`, which exists only in that one worktree, so a personal rule used across worktrees
  needs an `@~/...` import.
- **Duplicates.** The same command list or rule in two files, or a memory restating a rule file.
- **Instructions a setting already enforces, or could.** For example
  `"attribution": { "commit": "" }` removes co-author lines, deterministically.
- **Restated defaults and shouting.** Lines that only repeat what current models do anyway, and
  emphasis like "IMPORTANT", "MUST", "Be concise!" ×3. One calm statement is enough.
- **Stale or contradicting.** Permissions for tasks that no longer exist, a rule forbidding a tool
  that settings allow, plan files or session transcripts tracked under `.claude/`.
- **Costly skills.** The listing is capped (1% of the context window by default,
  `skillListingBudgetFraction`); over the cap, descriptions of the least-used skills are dropped, so
  too many skills hurt triggering and not only size. A skill only ever run by hand can take
  `disable-model-invocation: true`, which removes it from the listing. For skills you don't own, use
  `skillOverrides` (`"name-only"`, `"user-invocable-only"`, `"off"`); plugin skills ignore it.
- **MCP upfront.** If `ENABLE_TOOL_SEARCH` is set to `false` or `auto`, schemas may load at start.
  Unset, only names and server instructions do, so removing a server saves less than old advice says.

### Where each thing belongs

| It is | Put it in |
|---|---|
| A fact needed in every session | `CLAUDE.md`, short |
| About one area of the code | A rule with `paths:`, or that subdirectory's `CLAUDE.md` |
| A long procedure used now and then | A skill |
| Something that must always happen | A hook or a setting: instructions can be ignored |
| A note for maintainers, not for Claude | An HTML comment, or a doc nothing loads |

### What to keep

The script's "over 200 lines" flag on a `CLAUDE.md` is the docs' size target, not a load limit: that file loads whole. Only `MEMORY.md` is cut off.

Keep anything that records an owner decision, an invariant the code doesn't show, or a lesson from an
incident, even when it is long. Size alone is not waste.

Don't path-scope a rule that has to apply before a file is touched: a scoped rule loads only once a
matching file is read. Git and PR rules, boundaries of what the agent may do, and anything that
shapes a plan stay always-loaded.

## Step 3: Plugins per repo

1. Read `enabledPlugins` in `~/.claude/settings.json` and in each repo's `.claude/settings*.json`.
   Local beats project, project beats user.
2. For each plugin with tools or hooks, find where it is really used: dependency manifests for SDK
   plugins, `git remote get-url origin` for a forge plugin (GitHub, GitLab), config files for
   scanners, source file types for LSP plugins. Plugins with no match are candidates.
3. Choose the narrowest change:
   - useful in few repos: off in `~/.claude/settings.json`, `true` in those repos;
   - useless in one repo: `false` there;
   - personal choice: `.claude/settings.local.json`, after checking it is gitignored
     (`git check-ignore .claude/settings.local.json`);
   - team choice: `.claude/settings.json`, committed, as a decision for the team to make.
4. Plugin bundles installed from the desktop app or claude.ai may not appear in
   `installed_plugins.json`. Only the user can turn them off, in the app. Name them and say so.

## Step 4: Memory

Memory lives in `~/.claude/projects/<project>/memory/`; `/memory` shows the real location. If the repo has no memory, say so and skip this step. Only the
start of `MEMORY.md` loads, which has two consequences: anything past 200 lines or 25KB is invisible
at start, so a long index loses its tail, and deleting a topic file saves only its index line. Prune
the index first.

Find entries that are only history: marked resolved, fixed, done, shipped or merged (also in the
user's language), release states of shipped versions, past deadlines. Sort them into:

- **delete:** fully resolved, no lesson left, or the lesson is already enforced (a lint rule, a hook,
  `CLAUDE.md`);
- **verify:** the state depends on a PR or ticket you can't see from memory; list it, don't delete.

Before deleting, list which other memories link to it (by name or filename). A dangling link is
allowed, but mention it.

## Step 5: Gate and apply

Show one report: measurements, then proposed changes per file, per repo and per memory, with the
expected saving, each labelled **personal** (affects only this user) or **shared** (affects the
team). Change nothing before the user agrees; they may pick only some parts.

Memory and personal rules can be private. Report them to the user only, and don't copy their content
into a commit, a PR or anything shared.

When applying:

- **Shared files in a repo:** a small branch and the repo's usual review process, because this
  changes what teammates' sessions load. Follow the repo's own rules on staging, commits and PRs; by
  default, stage by explicit path and commit only when told to. Add pointers rather than splitting a
  source of truth: a scoped rule links to the shared doc, it does not copy it.
- **Outside git** (`~/.claude/settings.json`, `settings.local.json`, `~/.claude/rules/`, memory):
  copy to the scratchpad first, or a temporary directory when there is none. Edit JSON with a script
  that loads and rewrites the whole object, so other keys survive, then validate it.
- **Shell:** zsh doesn't word-split `$VAR` in `for f in $F`, so use Python or an array for file lists.

## Step 6: Verify and report

Run `measure.py` again and check its flags are gone. For each newly scoped rule, confirm the globs
match the files meant (the script flags those matching nothing).

Report before and after numbers, what changed where (commit hash, files), where the backups are, and
what is left to the user: app plugin bundles, entries to verify, and a fresh session with `/context`
and `/memory` to confirm the saving and that nothing needed stopped loading. The instruction-file
numbers are measured; the total comes only from `/context`. Don't claim a saving you haven't seen.

## When this disagrees with Claude Code

Loading details change between releases. These match the docs as of November 2026: if `/context` or
the docs say otherwise, trust them and say so in the report.
[Memory](https://code.claude.com/docs/en/memory.md) ·
[Skills](https://code.claude.com/docs/en/skills.md) ·
[MCP](https://code.claude.com/docs/en/mcp.md) ·
[Settings](https://code.claude.com/docs/en/settings-reference.md)
