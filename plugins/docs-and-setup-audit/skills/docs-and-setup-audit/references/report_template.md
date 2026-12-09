# Report template

Write to `<audit_dir>/audit-docs-and-setup-<YYYY-MM-DD>.md`, taking `audit_dir`
from the inventory JSON. Always a new file — audit reports are history, and
editing one rewrites the past instead of recording the present.

Write the body in whatever language the project's other docs use. Talk to the
user in theirs; the artifact follows the repo.

Drop any section with no findings rather than printing "none" — a short report
that says what it found beats a long one padded with empty headings.

---

```markdown
# Docs & Setup Audit — <YYYY-MM-DD>

Branch `<branch>` @ `<head>`. Range audited: `<since>..HEAD` (<n> commits).
Areas run: <areas>. <Note any area that ran degraded and why.>

## Summary

<3–5 sentences. What state are the docs in, what state is the agent
environment in, and what is the single most important thing to fix. If the web
was unreachable or an area did not run, say so here — a reader must be able to
tell what this audit did not cover. Name the built-ins left to the user:
`/doctor`, `/doctor prompt-audit`, `/skill-doctor`.>

| Area | High | Medium | Low |
|------|------|--------|-----|
| docs | | | |
| setup | | | |
| ecosystem | | | |

## Docs

### [D1] <title> — `<severity>`

**Target:** `<path>`

<description>

**Evidence:** <what proves it>

**Proposed change:**

```diff
<applyable diff>
```

<repeat per finding>

## Setup

### [S1] <title> — `<severity>` · `<scope>`

<same shape. For scope: user findings, make clear the user applies this
themselves and print the exact change.>

## Ecosystem

### [E1] <name> — `<severity>`

<description naming the recurring task it improves>

**Install:** `/plugin install <name>@<marketplace>`

## Not changed

<Findings deliberately left alone, and why. This section is what makes the
report trustworthy on re-read: it distinguishes "we looked and decided no"
from "we never looked".>

## Inventory snapshot

Consumed by the next run to compute what is new. Do not hand-edit.

<!-- inventory-snapshot -->
```json
{
  "ecosystem": {
    "marketplaces": { },
    "installed_plugins": [ ],
    "available_plugins": { }
  }
}
```
```

---

## Snapshot rules

The block must contain the `ecosystem` object from the inventory JSON verbatim,
under the `<!-- inventory-snapshot -->` marker in a ```json fence. The script
locates it by that marker, so both the marker and the fence are load-bearing.

Omit `catalog_paths` — those are absolute local paths and would go stale.

If you skip the snapshot, the next run cannot tell what is new and will report
`first_run` again, silently losing the delta.
