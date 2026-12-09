# docs-and-setup-audit

Checks whether a repo's living docs still describe the code that exists today, and whether its Claude agent setup has rotted: rules
about renamed classes, contradictions between rules and `CLAUDE.md`, skills whose descriptions overlap. On request it also scouts
marketplaces for skills or plugins that would help this project. It reports first and changes only what you approve.

Docs drift slowly: a build command renamed, a module removed, a rule that still describes a dead code path and teaches every future session
something false. The built-ins check general hygiene; this skill verifies docs against the code under the project's own conventions and
merges everything into one report you can act on in a single pass.

## How it works

1. **Recon.** A read-only script collects the facts once: every tracked markdown file with how many code commits landed since it was last
   touched, the project and user `.claude` trees, registered marketplaces and their catalogs, and a diff against the previous audit.
2. **Living or frozen.** It settles which docs may be edited. A rule in the repo wins; otherwise convention (`CLAUDE.md`, `README.md`,
   architecture docs and `CHANGELOG.md` are living; ADRs, dated audits, plans, specs and append-only logs are frozen). If the layout is
   ambiguous, it asks before auditing anything, since editing a point-in-time record corrupts history.
3. **Audits in parallel**, one read-only subagent per area:

   | Area | Question it answers |
   |---|---|
   | `docs` | Do the living docs still describe the code that exists today? |
   | `setup` | Is the agent environment healthy, consistent, and free of dead weight? |
   | `ecosystem` | What has become available since last time that would actually help here? (opt-in) |

4. **Writes one report** to a new dated file, `audit-docs-and-setup-<date>.md`, in the repo's audit folder, ending with a snapshot that the
   next run diffs against. It also names the built-ins left to you: `/doctor`, `/doctor prompt-audit`, `/skill-doctor`.
5. **Asks** which findings to apply, as a numbered list grouped by area, with a quick default: all `docs` findings, and `setup` and
   `ecosystem` only as printed commands.
6. **Applies** what you picked: surgical edits to living docs in their own language, edits to this repo's `.claude/` after approval, and
   exact commands for anything user-level.

If the repo has its own audit skill for the same purpose, for example `.claude/skills/docs-and-setup-audit/`, this one defers to it and stops.

## What it never does

- Edit source code, or review it for bugs; that's a code-review skill's job.
- Edit frozen docs. A superseded ADR gets a new file instead.
- Install a plugin, run `npx skills add`, or write to `~/.claude` or `settings.json`. You get the exact command.
- Edit an earlier audit report. Each run writes a new one.
- Stage or commit.

## Use

Run `/docs-and-setup-audit:docs-and-setup-audit`, or just ask: "check the docs", "is CLAUDE.md up to date", "review my Claude setup".

| Option | Effect |
|---|---|
| `--docs`, `--setup`, `--ecosystem` | Run only those areas (combinable). The default is `docs` and `setup`. |
| `--since=<ref>` | Only drift introduced after this git ref. Default: the commit of the previous audit, else the last 60 days. |

## Requires

Python 3.9 or newer and git; outside a git repo, drift detection is degraded and the skill says so. The `ecosystem` area uses web access
when available and falls back to local marketplace catalogs.
