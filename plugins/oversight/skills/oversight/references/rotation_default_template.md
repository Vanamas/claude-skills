# Default rotation (template)

Used when `docs/oversight/rotation.md` does not exist. `scope.py default-rotation` returns an unnumbered JSON array with one path per Gradle module; write each as a numbered line under this header. An existing `rotation.md` is never regenerated, whatever its granularity.

```markdown
# Oversight rotation areas

Paths are relative to the repo root. Edit freely: only `^\d+\.\s+(.+)$` lines are parsed.
One entry per Gradle module by default. To split a big module, replace its line with its packages.

After each Mode B run the pointer advances and wraps at the end.

1. app
2. core/network
3. data
4. domain
5. feature/players
```

With no modules detected, the list is `1. .`, and the user should edit it before the next Mode B run.
