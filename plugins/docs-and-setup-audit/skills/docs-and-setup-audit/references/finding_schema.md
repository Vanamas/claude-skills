# Finding schema (v1)

Every subagent returns a YAML document matching this schema and nothing else —
no prose around it, no markdown fences. The orchestrator parses it, dedupes
across areas, and merges into the report.

## Schema

```yaml
findings:
  - id: d1                  # <area-initial><n>: d1, s1, e1
    area: docs | setup | ecosystem
    severity: high | medium | low
    scope: project | user    # setup findings only — where the change lands
    title: "Short title (≤80 chars)"
    target: CLAUDE.md        # file to change, or the plugin/skill name for ecosystem
    description: |
      What is wrong (or missing) and why it matters here. 2–4 sentences,
      plain prose. For ecosystem findings, name the recurring task it improves.
    evidence: |
      What proves it: file:line, a grep result, a commit sha, a quoted
      contradiction, catalog entry. Without this the finding is speculation.
    proposed_change: |
      For docs/setup: a concrete diff or replacement text, applyable as-is.
      For ecosystem: the exact install command.
    confidence: high | medium | low
```

## Rules

1. `area` must match the subagent that produced it.
2. Severity rubric:
   - `high` — actively misleads a future session (a documented command that
     fails, a rule describing a dead code path, a contradiction between two
     authorities), or automates significant recurring manual work.
   - `medium` — real gap or drift with measurable cost, but nothing currently
     breaks because of it.
   - `low` — cosmetic, marginal, or safely ignorable.
3. `target` must be a real path relative to repo root, or a real plugin/skill
   name. Never fabricate one.
4. `proposed_change` must be concrete enough to apply without further research.
   "Update the module list" fails this; the replacement list passes.
5. `evidence` is mandatory. A finding you cannot evidence is one you drop.
6. `scope` is required on `setup` findings and ignored elsewhere. It decides
   whether the orchestrator may edit the file or must hand the change to the
   user.
7. Docs classified as frozen in the orchestrator's Step 2 are never a valid
   `target`.

## Empty result

```yaml
findings: []
```

This is a legitimate and useful outcome — say it plainly rather than padding the
report with marginal findings.
