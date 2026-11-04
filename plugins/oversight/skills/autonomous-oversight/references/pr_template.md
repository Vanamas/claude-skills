# PR body template

Title: the conventional-commit line of the branch's commit, in **English** (e.g. `fix(sync): capture last_sync_timestamp before push loop`) — the title is part of the repo's engineering namespace.

Body: prose in the repo's language, English by default (see the Language section of SKILL.md); commands, file paths, and code identifiers stay verbatim. The skeleton below is English: translate its headings and prose when the repo's language differs, and keep `Closes #<n>` and the footer as written. Fill every section; write `—` for genuinely empty ones. Keep the whole body scannable; the human should grasp the change in under a minute.

```markdown
## What and why

<2–4 sentences: the defect or deviation as the review panel found it, and what this PR changes.
Written for a reader who has NOT seen the oversight report.>

<Stacked PRs only: **Stacked on #<n>** — merge #<n> first; GitHub then retargets this PR to `<BASE>`.>
<Mode D only, as the very first line of the body: `Closes #<n>`.>

**Finding:** <severity> / <category> / confidence <level> — from autonomous-oversight run `<run_id>` (`docs/oversight/reports/<run_id>-autonomous.md`, finding <F-id>)

## Changes

- <file — one line on what changed in it>

## Verification

| Level | Command / flow | Result |
|---|---|---|
| unit | `<actual command>` | ✅ passed |
| KMP targets | `<compileTestKotlin… / iosSimulatorArm64Test>` | ✅ passed / ⏭ not a KMP module |
| compose-ui | `<test class>` | ✅ passed / ⏭ skipped — <reason> |
| e2e | `<maestro flow>` | ✅ passed / ⏭ skipped — <reason> |

Safety review: **approved** (<one sentence summarizing the reviewer's reasoning;
if a revision round happened, say what it fixed>)

## Where to look in review

- <one or two places the human should read most carefully — judgment
  calls, behavior changes, anything the implementer flagged in its notes>

---
🤖 Opened by the `autonomous-oversight` skill — implemented and independently
reviewed autonomously. Merge only after your own review.
```

Mechanics:

- `gh pr create --base <BASE> --title "..." --body-file <tmpfile> --label autonomous-oversight`
- Create the label on first use: `gh label create autonomous-oversight --color 8250df --description "PR opened by the autonomous-oversight skill" || true`
- If the repo has a PR template of its own (`.github/PULL_REQUEST_TEMPLATE*`), merge its required sections into this shape rather than ignoring it.
