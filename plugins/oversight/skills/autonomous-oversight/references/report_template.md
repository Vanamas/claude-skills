# Run report template

Save as `docs/oversight/reports/YYYY-MM-DD-HHMM-autonomous.md`. Never staged, never committed. The report's job is to let the user audit every decision the run made — what shipped is visible in the PRs; the report's real value is the negative space (what did NOT ship, and why).

The report is written in the user's language (see the Language section of SKILL.md). The skeleton below is English: translate its headings and prose when the user's language differs, and keep commands, file paths, code identifiers, finding IDs, and finding titles verbatim. On a `--dry-run`, replace the shipped/filed sections with a single triage table annotating every finding with the decision it *would* get (implement / plan+issue / deferred / report-only).

```markdown
# autonomous-oversight — <YYYY-MM-DD HH:MM>

Mode: <A (diff since `<sha>`) | B (rotation area "<area>") | C (targeted `<path>`) | D (open issues)>
Panel: <kmp | android | — (Mode D: source = open issues)> · Findings: <n> after merging, from <k> agents<, 1 agent failed (raw output saved)>
PR queue: <o> open of limit <max> → <free> free slots<; queue full → nothing implemented>
Baseline: `origin/<BASE>` = `<sha>` → <n> tests green (`--rerun-tasks`) <| RED — <task>; implementation skipped>
<On a first run: "First run — baseline defaulted to HEAD~10; for wider coverage rerun with --since=<sha>.">

Sum check: <implement> + <issue> + <deferred> + <report-only> = <n> (must match the finding count above; a tidy-up bundle counts per finding)

## Limits of this run (degradations)

- <explicitly everything the run could NOT do: no remote → local branches only;
  gh not authenticated → no issues; emulator unavailable → E2E skipped;
  first-run baseline assumption. If nothing, write "none".>

## Shipped (PRs / local branches)

| PR | Finding | Sev. | Verification | Notes |
|---|---|---|---|---|
| [#74](<url>) | F1 — <title> | high | unit ✅ · ui ✅ · e2e ⏭ | <e.g. "1 revision round: scope trimmed"> |

### Suggested merge order

<Only when >1 branch shipped: they all share the same base, so give the
suggested order and expected conflicts (branches touching the same files).
Omit this section for a single branch.>

## Filed as issues (large / hard-boundary)

| Issue | Finding | Why not implemented | Plan |
|---|---|---|---|
| [#75](<url>) | F4 — <title> | effort L — cross-module | `docs/oversight/plans/<file>.md` (local copy; the issue body carries the plan) |

## Not shipped

| Finding | Sev. | Outcome | Why |
|---|---|---|---|
| F2 — <title> | med | rejected-by-review | <gist of the reviewer's reasoning> |
| F6 — <title> | med | attempted-failed | <reason from the implementer> |
| F7 — <title> | low | report-only | confidence low |
| F8 — <title> | med | deferred | PR queue full / waiting on #<n>; candidate for the next run |
| F9 — <title> | high | not-on-base | the flagged code is not on origin/<BASE> yet |

## Ideas (feature-ideator)

<Findings of category feature-idea, sorted by priority. For each: the user benefit, how it could be
wired in, the file/screen it touches, and any issue it extends. None of these is implemented or
filed. If the ideator returned nothing, write "nothing new — everything substantial is already in the backlog". With
`--no-ideate`, omit this section.>

## Report-only findings (full detail)

<For every finding not implemented: all schema fields — category,
severity, title, location, description, suggested_fix, confidence — so the
report alone is enough to act on later, without another panel run.>

## Run health

- Verification command set used: <commands>
- Agent failures / raw dumps: <list or "none">
- Open PRs from earlier runs still unmerged: <list of numbers — they took that many slots>
- State updated: <what changed in autonomous-state.json; on --dry-run "nothing (dry-run)">
```
