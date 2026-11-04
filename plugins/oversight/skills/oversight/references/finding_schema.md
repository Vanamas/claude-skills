# Finding schema (v1)

All subagents MUST return findings as a YAML document matching this schema. The orchestrator parses the YAML, dedupes, and merges into the report.

## Schema

```yaml
- id: f1                    # local per-run, integer or short string
  category: bug | convention | architecture | compose-perf | coverage | feature-idea
  severity: high | medium | low
  title: "Short title (≤80 chars)"
  location:
    - file: feature/players/src/.../PlayerListViewModel.kt
      lines: "42-58"        # or single line "42"
  description: |
    What is wrong (or, for feature-idea, what's missing) and why it matters.
    2–4 sentences. Plain prose, no code blocks.
  suggested_fix: |
    Short remediation sketch (1–3 sentences). NO diff — the diff is generated
    later when a plan is created from this finding. For feature-idea, describe
    the proposed feature/improvement in the same shape.
  confidence: high | medium | low
```

## Rules

1. `category` MUST match exactly one of the six enum values.
2. `severity` rubric:
   - `high` — likely correctness bug, data loss risk, security issue, major UX break, **or** a feature gap that's clearly hurting users today.
   - `medium` — convention drift, refactoring opportunity with measurable upside, missing test on non-trivial logic, **or** a feature idea with a clear concrete user benefit.
   - `low` — cosmetic, stylistic, marginal improvement, **or** speculative feature idea.
3. `location.file` MUST be a real path relative to repo root. For feature-idea findings that are not tied to a specific file, point to the most relevant existing file (e.g. the screen the idea touches) rather than fabricating a path.
4. `location.lines` is a string — `"42"`, `"42-58"`, or comma-separated `"42, 58, 71"`. For feature-idea you may use `"-"` if no line range applies.
5. `confidence` reflects your certainty. If you can't see enough context to be sure (e.g. a function is called but not shown), use `medium` or `low`.
6. NEVER fabricate a file path or line range. If you can't pin down the location, omit the finding.

## Output format

Return ONLY a YAML document with a single top-level key `findings:` containing the list. No prose around it, no markdown fences. Example:

```yaml
findings:
  - id: f1
    category: bug
    severity: high
    title: "Swallowed error in PlayerRepository.refresh()"
    location:
      - file: data/src/.../PlayerRepositoryImpl.kt
        lines: "84-92"
    description: |
      The catch returns Result.success(emptyList()) instead of Result.failure(e).
      The UI sees an empty list as a legitimate state, so the user gets no error
      surfacing.
    suggested_fix: |
      Return Result.failure(e) and let the ViewModel decide via the project's
      error-to-UiText helper.
    confidence: high
```

If you have nothing to report, return:

```yaml
findings: []
```
