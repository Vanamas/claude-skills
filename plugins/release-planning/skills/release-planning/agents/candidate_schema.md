# Candidate schema (shared by all panel agents)

Return ONLY a YAML document:

```yaml
candidates:
  - title: "Short imperative title"          # English, conventional-commit-ish
    kind: bug | debt | feature | ux | ops | deadline
    evidence:                                 # at least one; no evidence → no candidate
      - "path/to/File.kt:123 — what it shows"
      - "Crashlytics issue abc123 — 41 users / 7 d"
    user_benefit: "One sentence: what a user (or the owner) gets."
    wiring: "One sentence: how it fits the existing architecture."
    effort: S | M | L                         # unsure between M and L → L
    shape: auto-ok | needs-decision | epic | human
    open_question: null | "the choice a human must make"
    safety_relevant: false                    # health, money, privacy, auth, data loss
    touches: ["path/a.kt", "path/b.kt"]       # expected files, for collision checks
    duplicates: null | "#123"                 # existing ticket it overlaps, if any
```

`candidates: []` is a valid, honest answer. Five well-evidenced candidates beat
fifteen thin ones — the orchestrator will drop anything it cannot defend to the
user anyway.
