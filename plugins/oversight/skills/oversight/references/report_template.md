# Report template

The orchestrator fills in the placeholders (`{{ ... }}`) when writing the final report to `docs/oversight/reports/YYYY-MM-DD-HHMM.md`.

## Top-level template

```markdown
# Oversight report — {{run_timestamp}}

**Mode:** {{mode_letter}} ({{mode_label}})
**Scope:** {{scope_summary}}
**Stack:** {{stack}}
**Panel:** {{agents_run}} (skipped: {{agents_skipped_with_reason}})
**Duration:** {{duration}}

---

## TL;DR
- {{n_high}} high, {{n_medium}} medium, {{n_low}} low ({{n_total}} total)
{{tldr_lines}}

---

## Findings

{{findings_block}}

---

## What's next

{{whats_next_block}}

---

## State

- `state.json`: {{state_change_summary}}
- Rotation pointer: {{rotation_change_summary}}
- Report path: `docs/oversight/reports/{{run_filename}}` (not staged, and possibly ignored)
```

## List formats

`{{tldr_lines}}`: one line per high finding, at most 5, or `- No high findings.`

```markdown
- F1: {{title}} (`{{file_basename}}:{{lines}}`)
```

`{{checklist_lines}}`: one line per finding, in report order.

```markdown
- [ ] F1 · {{severity}} · {{category}} · {{title}}
```

## Per-finding block format

```markdown
### [F{{id}}] {{severity}} · {{category}} · {{file_basename}}:{{lines}}
**{{title}}**

{{description}}

**Confidence:** {{confidence}}
**Suggested fix:** {{suggested_fix}}

---
```

## "What's next" block — interactive mode

```markdown
Pick the findings that should get a plan (write e.g. "F1, F3, F5"):

{{checklist_lines}}

Shortcuts:
- "all high" → {{all_high_ids}}
- "all bugs" → {{all_bug_ids}}
- "skip" → no plans, just record the run
```

## "What's next" block — nobody to answer (headless run)

```markdown
To create plans from this report, run:

Run this skill with `--plans-from={{run_id}}`.
```
