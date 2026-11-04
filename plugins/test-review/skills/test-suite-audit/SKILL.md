---
name: test-suite-audit
description: >
  Use for a periodic look at a whole test suite (about monthly) in any Kotlin, Android or
  Kotlin/Compose Multiplatform repo, or when asked which tests are not worth their CI time, where
  the suite duplicates itself across layers or platforms, or which critical paths have no test.
  Also in Czech: "audit testů", "projdi celou test suitu", "které testy jsou zbytečné", "kolik nás
  stojí testy na CI". A repo-local test-audit skill wins over this one.
---

# Auditing the whole suite

The same judgement as `test-value-review`, over every test instead of a diff. Read
`test-value-review` (in this same plugin) first - its layer map (step 0), its four questions and its verdicts are the
criteria here; this skill only adds how to cover hundreds of tests and what the report holds.

Read-only. The audit edits no code and deletes no test; it ends in a report and proposed tickets.

## 1. Inventory and what CI pays for

- **Count** tests per source set, using the finder from `test-value-review` step 0 so worktrees and
  build output don't count, by every annotation that makes one - `@Test`, `@kotlin.test.Test`,
  `@org.junit.jupiter.api.Test`, `@ParameterizedTest` - or classes fall out of every slice.
- **Price** each lane from the latest green CI runs: per-test times from the JUnit XML artifacts
  (`gh run download` on GitHub Actions; on Gitea, GitLab or other CI, its own artifact API or UI), the runner (Linux, macOS, emulator), and which events run it. A lane with no
  artifact: its step duration over its test count, marked as an estimate. A device test costs more
  than its XML time (install, app start); spread the rest of the step over its tests.
- **Name the lanes nothing runs** - tests that guard their risk only on manual runs.

## 2. Slice by feature, not by layer

A duplicate lives in two layers or two platforms - a ViewModel test and the UI test of the same
screen, or the same test in `androidTest` and `iosTest` - so a reviewer that sees one layer never
finds it. Cut the suite into feature slices, each holding every layer's and platform's tests for
that feature, and the shared infrastructure (DI, networking, database, design system) as a slice
of its own.

Under about 100 tests, review the slices yourself. Above that, give each slice to a read-only
subagent with `test-value-review`, the slice's file list and its CI times. Save each slice's findings
as `build/test-audit/findings-<slice>.md`. Verdicts are on existing tests only - the audit proposes,
never applies. Then:

- If subagents reviewed the slices, spot-check two verdicts per slice yourself against the code.
- Cross the slices: a test one slice merges into, or names as coverage, must not be one another
  slice deletes. Resolve each pair in the report.

## 3. Gaps on critical paths

Ask the owner, or read the README, for the app's two or three critical paths (the purchase, the
sync, the core screen). For each, list the regressions that would hurt and find the test that
catches each at its lowest layer - on every platform that runs the code. One without a test is a
gap, written as the risk and the layer it belongs in, not as a test.

## 4. Report

`build/test-audit/<yyyy-mm-dd>.md` (or the repo's ignored build dir), in this order:

1. **Summary** - tests per layer and platform, findings per verdict, CI minutes per run saved if
   every verdict were applied, by runner.
2. **Findings across tests** - lanes nothing runs, the same test on two platforms, classes that
   start the app once per assertion, cross-slice conflicts and how they were resolved.
3. **Findings** - per slice, `test-value-review`'s columns plus **CI s/run** (or the slice files).
4. **Gaps** - risk, where its test belongs.
5. **Proposed tickets** - as few as the work allows: group findings into what one PR can close.

Show the owner the summary and the tickets; filing them and attaching the report wait for a yes,
in the repo's tracker and its conventions. Open questions about undecided behaviour go to the owner
with one proposed answer each.
