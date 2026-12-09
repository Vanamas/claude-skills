# Ticket brief template

One file per ticket in `$SCRATCH/release-plan/tickets/<KEY>.md`. The front matter is
read by `scripts/check_plan.py` and `scripts/file_tickets.py`; the body becomes the
issue body (or the "<version> prep" comment on an existing issue).

Write headings and prose in the repo's language; the English below is only the
template's own. Two things stay in English regardless: `Closes #N` / `Refs #N` in PRs,
and the `Depends on:` line, because `check_plan.py` and the run parse it.

```markdown
---
key: NS1                       # symbolic, unique in this plan
title: "feat(sync): persist notification queue"   # repo's title convention
shape: auto-ok                 # auto-ok | needs-decision | epic | human
labels: [auto-ok]              # tracker labels to apply (shape label + area labels)
depends: []                    # keys, or existing issues as 123 / "#123" — an unquoted #123 is a YAML comment
files:                         # files the change is expected to touch — collision matrix
  - +core/database/src/commonMain/sqldelight/com/example/Queue.sq      # "+" = created by this ticket
  - core/notifications/src/commonMain/kotlin/com/example/NotificationSync.kt
existing: null                 # issue number when this brief updates an existing ticket
wave: 1
---

<one or two sentences of context: where this comes from — spec section, parent
ticket, user report, panel finding — with links>

## Decided (<who>, <YYYY-MM-DD>)
<every product decision the implementer needs, stated as fact, with its source.
If there is none, write "Nothing to decide — the brief is complete." — an absent
section reads as "forgot to check">

## Runbook exception
<only when the user granted one: exactly what (dependency coordinates, one
migration, one file under a protected path) and that it applies to this ticket
only. Omit the section otherwise.>

## What the code does today
<what the code does now, verified at origin/<base>: `path/File.kt:123` — short
quote or paraphrase. This is what the implementer re-verifies first.>

## What to do
1. <step — concrete, in order; name the reference PR or file to copy a pattern from>
2. ...

## Boundaries
- <what must NOT change — e.g. "`computeVerdict()` unchanged", "server API unchanged,
  old clients must keep working", "one language = one PR">

## Done when
- <test that fails on the old code and passes on the new — say what it asserts>
- <mutation: which value to swap for another *valid* value so the test goes red>
- <gates from the runbook — by name, not "all tests">
- <device / simulator check when UI or platform behaviour changes, or
  "no manual test" with the reason>
- <docs / changelog / translations the repo requires for this kind of change>

Depends on: {{S1}}, #123        <!-- or "—"; keep this exact line shape, the run parses it -->
```

## Shape-specific variants

**needs-decision** — replace "What to do" with:

```markdown
## What to decide
<the question in one sentence>

## Options
- **A — <name>**: <what changes, file:line evidence, cost, risk>
- **B — <name>**: ...

## Recommendation
<A or B and why. A question without a recommendation just hands the work back.>

## Output
Decision-PR: the question goes into <QUESTIONS.md / decisions dir>, no production code,
`Refs #N` (not `Closes`).
```

**epic / spec** — replace "What to do" with "What the spec must decide" (numbered
questions, each needing a recommendation), "Output" (where the spec file goes,
what index links it, `Refs #N`), and a boundary "no production code".

**human** — no brief; the item goes to the tracking ticket as a checklist line
("M1 — <what>, blocks #N").

## Readiness checklist

Walk this for every `auto-ok` ticket before filing. If any line fails, fix the
brief or change the shape — `needs-decision` is a legitimate outcome, a vague
`auto-ok` is not.

- [ ] No open question anywhere in the body. Words like "maybe", "consider",
      "possibly", "TBD", "?" (or their equivalents in the repo's language, e.g. Czech
      "možná", "zvážit", "případně") in instructions are open questions in disguise.
- [ ] Every path and symbol exists at `origin/<base>` (check_plan.py verifies paths).
- [ ] "What the code does today" is verified, with file:line.
- [ ] Every product decision is stated with the owner's name and date; Claude's own
      defaults go to the tracking ticket instead.
- [ ] Anything touching a hard boundary has a named exception granted by the user.
- [ ] Nothing safety-relevant (health, money, privacy, auth, data loss) is left to
      the implementer's judgment.
- [ ] "Done when" contains a test that would fail on the old code.
- [ ] Hardware the automation lacks (physical TV, real iPad with two windows) has a
      manual test in "Done when".
- [ ] Platform coverage matches the repo rule (e.g. Android *and* iOS).
- [ ] A date- or time-bound feature names its debug clock switch (both platforms) in
      "Done when"; nothing asks anyone to change a device's clock.
- [ ] A ticket gated on an owner's manual step offers a variant that doesn't depend on its result.
- [ ] `files:` is filled — an empty list hides collisions.
- [ ] `Depends on:` line present (with "—" if none).
- [ ] Size is S or M. An L `auto-ok` is a spec in disguise — split it or make it `epic`.
