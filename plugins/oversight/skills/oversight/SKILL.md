---
name: oversight
description: "Read-only multi-agent review of a Kotlin Multiplatform or native Android project: audit, daily review, health check, \"zkontroluj projekt\", \"co bych mohl zlepšit\", feature ideas. Detects the stack, sizes the specialist panel to the scope, writes a markdown report without staging it, then plans for the findings the user picks. Never edits, stages or commits. Not for: executing a backlog (autopilot); auditing docs or .claude setup; fixing and opening PRs (autonomous-oversight). A repo-local *-oversight skill wins."
---

# oversight

A periodic review pass over the current repository: a report, then a plan per finding the user picks.

If the repo has its own review skill under `.claude/skills/` (for example `kmp-oversight`), say so in one line and use that one. It is tuned for the repo and shares this skill's `docs/oversight/` state.

## Boundaries

Never edit, stage or commit source code. Writes go only to:

- `docs/oversight/state.json`: state, uncommitted.
- `docs/oversight/rotation.md`: user-editable, generated if missing, never regenerated.
- `docs/oversight/reports/YYYY-MM-DD-HHMM.md`: one per run, local time.
- `docs/oversight/plans/YYYY-MM-DD-<slug>.md`: one per picked finding, after the gate.

Reports and state are not staged, and `docs/oversight/` is possibly ignored by git. No PRs, no messages, one repo per run.

## Arguments

- A path under the repo: Mode C (targeted).
- `--rotate`: Mode B even if there are new commits.
- `--since=<sha>`: Mode A from that baseline.
- `--plans-from=<report-id>`: skip the review (see the last section).
- `--ideate`: run the feature-ideator with a wider scope; aim for 4-8 anchored ideas instead of 1-3.

```bash
python3 ${CLAUDE_SKILL_DIR}/scripts/parse_args.py "$ARGUMENTS"
```

An `error` key in the JSON: show it and stop.

## Step 1: Repo, stack, state

```bash
git rev-parse --show-toplevel
python3 ${CLAUDE_SKILL_DIR}/scripts/scope.py detect-stack .
python3 ${CLAUDE_SKILL_DIR}/scripts/state.py load docs/oversight/state.json
```

`detect-stack` prints `kmp` when any module has `commonMain`, else `android`. It selects `references/stack-<stack>.md`.

**Not a git repo:** tell the user once that Mode A is unavailable and only Modes B and C run. If they asked for `--since`, say so and stop. State still tracks the rotation pointer; `last_reviewed_sha` stays unset. Neighboring files fall back to alphabetical siblings.

**State is `null` (first run):** ask once, dropping the options that need git in a non-git repo:

> No oversight state in this repo. Pick a baseline: **(a)** `HEAD~10`, **(b)** a specific SHA, **(c)** no diff, start rotation at area 1.

Treat (a) and (b) as `--since`, and (c) as Mode B. If nobody can answer (a headless run), don't ask: use Mode B at area 1.

## Step 2: Rotation file

If `docs/oversight/rotation.md` is missing, write it from `scope.py default-rotation .` using `references/rotation_default_template.md`, and tell the user the path and area count. If it parses to no areas later, tell the user and stop.

## Step 3: Mode

```
if args.area              → C
elif state is None        → A if args.since else B
elif args.rotate          → B
elif new commits          → A
else                      → B
```

New commits: `scope.py git-log-since . "$LAST_SHA" .` returns a non-empty list. Never true without git.

## Step 4: Scope and context

- Conventions: `scope.py detect-conventions .`
- **Mode A:** `scope.py git-diff-since . "$LAST_SHA" .` into a file in your scratchpad, plus `git diff --name-only "$LAST_SHA"..HEAD`.
- **Mode B:** `scope.py parse-rotation docs/oversight/rotation.md`, then the area at `rotation_pointer % len(areas)`.
- **Mode C:** the path must exist; in git it must also be tracked. Otherwise fail with a clear error.
- **Neighbors, 2-3 files for conventions:** Mode A, siblings of the most-touched files. Modes B/C, `scope.py recent-screens . 30 <scope>` returns directories with recently changed Kotlin files: take one Kotlin file from each of 2-3 of them. If it returns none, use alphabetical siblings.

## Step 5: Size the panel

Run only the specialists the scope can give work to:

| Agent | Runs when |
|---|---|
| bug-hunter | The scope has Kotlin source |
| convention-keeper | Convention files exist |
| architecture-reviewer | Mode B/C, or the diff spans modules, adds or moves files, or touches Gradle files |
| compose-and-coverage | Mode B/C, or the diff changes composables or non-trivial logic |
| feature-ideator | Mode B/C when the scope has `@Composable` screens, `--ideate`, or the user asked for ideas. On an area with no screens (wiring, DI, build logic), skip it unless asked; if asked, tell it to read the navigation graph and the screens that use the area |

A small Mode A diff (roughly under 200 changed lines in one module) needs no subagents: review it yourself using the applicable agent files and the addendum. If the user asks for a full audit, run all five. The report states who ran and why the others did not.

For each selected agent, dispatch one `Agent` call in a single message. Pass the skill's files by absolute path, not pasted; the agent reads them first. Omit the `Diff:` line in Modes B and C:

```
Read first: <skill dir>/agents/<name>.md, <skill dir>/references/stack-<stack>.md (the part for your role), <skill dir>/references/finding_schema.md

## Per-run context
Mode: <A|B|C>
Repo root: <absolute path>
Scope paths: <list>
Convention files: <list>
Neighboring files: <list>
Diff: <inline if under 100 KB, else the file path>

Report what you find outside the scope paths too, with "[outside area] " at the start of its title.
Return only a YAML document with a top-level `findings:` key.
```

With `--ideate`, tell the ideator to aim for 4-8 anchored ideas across the whole module.

Malformed YAML: save the raw output to `docs/oversight/reports/<run_id>.raw.<agent>.txt`, continue, and note it in the TL;DR.

## Step 6: Merge and report

1. Drop findings with missing fields or nonexistent files.
2. Dedupe by `file:lines`: keep the higher severity. Different categories: join descriptions with `[bug] ...` prefixes. Same category: keep the longer.
3. Over 25 findings: drop `confidence: low`.
4. Keep findings outside the assigned area, with their `[outside area]` title prefix.
5. Sort by severity (high, medium, low), then category, then file. Number F1, F2, ... The numbers are stored in the report and never change, so `--plans-from` refers to the same findings.

Render with `references/report_template.md`, creating the directory if needed.

## Step 7: State

```bash
python3 ${CLAUDE_SKILL_DIR}/scripts/state.py update docs/oversight/state.json '<patch-json>'
```

- Mode A: `last_reviewed_sha` = HEAD, `last_run_at` = now.
- Mode B: `rotation_pointer` = next, append `{area, run_at}` to `rotation_history`, `last_run_at` = now.
- Mode C: no change.

## Step 8: Gate

Show the findings and "What's next". If nobody can answer (a headless run), print the report path and stop; plans can come later with `--plans-from`.

| Reply | Action |
|---|---|
| `F1, F3` or `1, 3` | Plans for those |
| `all high` / `all bugs` / `all` | Plans for that set |
| `F2 no, others yes` | Inverse selection |
| `F1 sketch only` | Heading and 2-3 bullets, not a full plan |
| `skip` or empty | No plans, stop |

Ambiguous reply: ask one question.

## Step 9: Plans

For each pick, read the location, 1-2 neighbors and the convention files, then write: goal, files to change, test-first steps, verification commands. Slug: kebab-case title, at most 60 chars. A `feature-idea` plan describes how to build the feature.

End with the report path, the plan paths, and a reminder that nothing was staged or committed.

## Plans from an existing report

`--plans-from=<run_id>`: read `docs/oversight/reports/<run_id>.md` (missing: list the reports and stop), show its findings with the Step 8 gate, run Step 9. State does not change.

## Git failures

Surface the exact error and offer Mode B.
