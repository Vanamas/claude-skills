---
name: docs-and-setup-audit
description: "Audit living docs (CLAUDE.md, README, architecture docs, CHANGELOG) for drift against the code and fix after approval; review the agent setup (.claude/ rules, skills, hooks) for staleness and contradictions; on request, scout marketplaces for new skills/plugins. \"check the docs\", \"is CLAUDE.md up to date\", \"review my Claude setup\". Also in Czech: \"zkontroluj dokumentaci\", \"je CLAUDE.md aktuální\", \"projdi nastavení Clauda\". Not source-code review. A repo's own docs-and-setup-audit skill wins."
---

# docs-and-setup-audit

A thin orchestrator. What it adds: verifying docs against the code under *this*
project's own conventions, checking what has already rotted in the agent setup
(not just what is missing), and merging the results into one report you can act
on in a single pass. General setup hygiene belongs to the built-ins; the report
points the user at them (Step 4).

## Scope (hard boundary)

Touches only documentation and agent configuration. It **never** edits source
code, **never** stages, **never** commits, and **never** installs a plugin or
edits `settings.json` on its own — those are handed to the user as exact
commands to run.

Up to three areas, each with its own subagent:

| Area | Question it answers |
|------|--------------------|
| `docs` | Do the living docs still describe the code that exists today? |
| `setup` | Is the agent environment healthy, consistent, and free of dead weight? |
| `ecosystem` | What has become available since last time that would actually help here? |

## Inputs

The default run is `docs` and `setup`. `ecosystem` is opt-in: run it only with
`--ecosystem` or when the user asks about new skills or plugins.

- `--docs` / `--setup` / `--ecosystem` — run only that area (combinable)
- `--since=<ref>` — only consider drift introduced after this git ref
  (default: the commit the previous audit report was written at, else the
  last 60 days)

## Flow

### Step 1: Recon

Run the inventory script from the repo root and save the output in your
scratchpad. It is the single source of facts for the whole run, and it is large
(70 KB on a repo with many plugins), so do not read it whole or pass it whole:

```bash
python3 ${CLAUDE_SKILL_DIR}/scripts/inventory.py > <scratchpad>/inventory.json
python3 ${CLAUDE_SKILL_DIR}/scripts/slice_inventory.py <scratchpad>/inventory.json meta
```

`meta` gives you `audit_dir`, the repo facts and the previous audit's path.

It reports: every tracked markdown file with staleness signals, the project and
user `.claude` trees, all registered marketplaces with their full plugin
catalogs, and a diff against the previous audit's snapshot.

The field that matters most for docs is `code_commits_since` — how many
non-markdown commits landed after a doc was last touched. A doc describing the
build with 300 code commits behind it is drift waiting to be found; a doc
untouched for a year that describes a stable convention is fine. Staleness is a
prior, not a verdict.

### Step 2: Establish which docs are living vs frozen

This is the decision everything else depends on, and it is project-specific.
Editing a point-in-time record — an ADR, a dated audit, an append-only log —
corrupts history rather than fixing drift, so getting this wrong is worse than
finding nothing.

Resolve it in this order:

1. **An explicit rule in the repo.** Look for `.claude/rules/keep-docs-current.md`
   or a similarly named rule, a `docs/README.md`, or a section in `CLAUDE.md`
   that classifies documentation. If one exists it is authoritative — follow it
   and do not second-guess it.
2. **Convention.** Absent a rule: living usually means `CLAUDE.md`,
   `README.md`, `CONTRIBUTING.md`, architecture/overview docs, and `CHANGELOG.md`.
   Frozen usually means anything dated in its filename or path, anything under
   `decisions/` or `adr/`, plus plans, specs, and append-only logs.
3. **Ask.** If the repo's layout is genuinely ambiguous, show the user your
   proposed classification and let them correct it before you audit anything.
   One question now beats a report full of edits to files that should never
   change.

Carry the resulting classification into every subagent prompt.

### Step 3: Dispatch subagents in parallel

Send all applicable subagents in a single message so they run concurrently.
Each one gets:

1. Its slice: `slice_inventory.py <file> docs|setup|ecosystem`
2. The living/frozen classification from Step 2
3. The repo's `CLAUDE.md` (and `AGENTS.md` if present)
4. Its own instruction file, read from `${CLAUDE_SKILL_DIR}/agents/`:
   - `agents/docs-auditor.md`
   - `agents/setup-auditor.md`
   - `agents/ecosystem-scout.md`

Each returns YAML findings per `${CLAUDE_SKILL_DIR}/references/finding_schema.md` — nothing else.
Subagents are read-only; they propose, they never write.

### Step 4: Merge and write the report

Dedupe across subagents (the same stale module list can surface from both the
docs and setup passes — keep the one with better evidence, mention the other
area in its body). Sort by severity, then by area.

Write to `<audit_dir>/audit-docs-and-setup-<YYYY-MM-DD>.md`, where `audit_dir`
comes from the inventory JSON, using `${CLAUDE_SKILL_DIR}/references/report_template.md`. Always a
**new** file — audit reports are history, never edited in place. Leave it
unstaged.

Write the report in whatever language the project's other docs use; talk to the
user in theirs.

End the report with the inventory snapshot block described in the template,
even when `ecosystem` did not run (`slice_inventory.py <file> snapshot` prints its
JSON). The next run diffs against it — that is the only way "new since last
time" works, so it is not optional.

Also tell the user, in the report and the summary, to run the built-ins this
skill leaves to them: `/doctor` (installation, unused extensions and context
cost, CLAUDE.md duplicates, permissions), `/doctor prompt-audit` (outdated or
conflicting instructions), `/skill-doctor` (what each skill costs and how often
it is used).

### Step 5: Gate

Show the user a compact numbered list, grouped by area, each line carrying
severity and the one-line proposed change. Then ask which to apply.

This gate exists because the three areas carry very different risk. A CLAUDE.md
correction is cheap and reversible; installing a plugin or rewriting
`settings.json` changes how every future session behaves. Do not blur them
together into one "apply everything?" question.

Offer a sensible default so the user can say yes quickly — typically "all `docs`
findings, and `setup`/`ecosystem` only as printed commands".

### Step 6: Apply what was picked

- **docs findings** — edit the living docs directly with `Edit`. Match each
  doc's existing structure and language; a doc written in the user's native
  language stays in it. Surgical edits only: fix what is wrong, do not
  restructure or "improve" neighbouring prose.
- **setup findings** — for anything under `.claude/` in *this repo* (rules,
  project skills, hooks), edit after approval. For user-level `~/.claude` or
  `settings.json` changes, print the exact change and let the user apply it —
  it affects every project, not just this one.
- **ecosystem findings** — never install anything. Print the exact
  `/plugin install <name>@<marketplace>` command with a one-line rationale.

If the project keeps a CHANGELOG and your edits warrant an entry, follow that
project's changelog conventions rather than inventing your own.

Finish by telling the user what changed, what was deliberately left alone, and
where the report is. Never commit.

## What this skill does NOT do

- Review source code for bugs, architecture, or coverage — that is a
  code-review skill's job
- Maintain a project's roadmap / health / activity logs — if the repo has a
  planning skill that owns those, read them for context and leave them alone
- Edit frozen docs (ADRs, dated audits, plans, specs, append-only logs) —
  supersede with a new file instead
- Install plugins, run `npx skills add`, or write to `~/.claude`
- Stage or commit

## Failure handling

- **A subagent returns malformed YAML** — retry once with an explicit reminder
  of the schema. If it fails again, include its raw output in an appendix and
  flag the area as incomplete.
- **No web access** for the ecosystem scout — fall back to the local marketplace
  catalogs, and say in the report that the web-trend half did not run.
- **First run** (`since_last_audit.first_run` is true) — there is no baseline, so
  "newly available" is meaningless. Say so, and instead judge the *whole*
  catalog for fit. Do not fabricate a delta.
- **Not a git repo** — the staleness signals all come from git history, so say
  plainly that drift detection is degraded and lean on reading the docs against
  the code directly.

## Relationship to a project-local copy

Some repos carry their own tuned audit skill, for example
`.claude/skills/docs-and-setup-audit/`. This plugin's skill is namespaced
(`docs-and-setup-audit:docs-and-setup-audit`), so it does not shadow that one —
both are offered side by side in such a repo. The local copy encodes project
specifics this generic one deliberately avoids: the repo's own living/frozen
authority, its build system's verification tactics, its skill names.

**If a repo has one, defer to it and stop.** Say so in one line and hand over —
running the generic pass there produces a strictly worse audit and a second
report file. This one is for repos with no local copy.

`scripts/inventory.py` is stack-agnostic, so a local copy can reuse it
unchanged. The `setup-auditor` treats such a pair as known siblings and reports
divergence that would change behaviour.
