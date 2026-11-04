# test-review

Two skills for deciding whether a test earns its place, for Kotlin, Android and Kotlin/Compose Multiplatform repos.

Every test is paid for twice: in CI minutes, and in upkeep each time a change touches what it covers. It earns that only by catching a
regression no cheaper test catches.

| | `test-value-review` | `test-suite-audit` |
|---|---|---|
| Looks at | A plan or a diff: a ticket's planned tests, a PR, tests a subagent wrote | The whole suite |
| When | Before adding tests, or right after writing them | About monthly |
| Result | A verdict per test | A report: CI costs, duplication, gaps and proposed tickets |

Neither writes new tests or deletes existing ones. A repo-local test-review skill wins over these.

## test-value-review

Run `/test-review:test-value-review`, or ask "does this test make sense?". Reviewing the plan works best: a test never written costs nothing to delete.

### How it decides

First, once per repo, it maps the test layers and reads which CI lanes run them, when, and on what runner. A lane CI never runs guards its risk only when
someone runs it by hand.

| Layer, cheapest first | Typical source set |
|---|---|
| Shared unit | `commonTest` |
| Platform unit | `test`, `jvmTest`, `androidHostTest`, `iosTest` |
| Compose UI on the JVM | `runComposeUiTest`, Robolectric |
| Device or simulator | `androidDeviceTest`, XCTest |
| End-to-end | Maestro flows, mock or real backend |

Then it asks for each test, in order, and the first "no" decides:

1. **What's the risk?** One sentence in user or contract terms. None, or it's the compiler's or a library's job → **delete**.
2. **Is it already covered?** It searches every layer and reads the assertions, since a name isn't evidence. Same risk at the same layer → **delete**. One
   more assertion → **merge** it into the existing test.
3. **What's the lowest layer that catches it?** Logic belongs in a shared unit test, and what a composable draws in a JVM UI test. A device is only for what nothing
   cheaper sees: navigation, a real request reaching a screen, platform APIs. Otherwise → **move down**.
4. **Is it a flow?** One happy-path flow per user goal. Before adding a device test, it checks whether this could be a step in a flow that already exists.

On multiplatform code it tests shared code where both platforms run it, and platform code on that platform. It also traces each platform's path into shared logic,
because an `iosMain` filter can drop what the shared parser's tests feed it.

### What you get

The skill's own example rows, with invented names:

| Test | Risk it catches | Already covered by | Verdict | Why |
|---|---|---|---|---|
| `SyncScreenTest.shows_offline_banner` | offline shows no banner | `SyncViewModelTest.offline_state` | delete | the ViewModel decides it; no wiring added |
| `ScoreInputAndroidTest.arabic_digits` | non-Latin digits rejected | none (searched: `parseScore`, `ScoreInput*`) | move down | the parser decides → `commonTest`, runs on both platforms |

It applies verdicts only to tests written in the same session. For existing tests the table is a proposal, and it says whether a delete would trip a guard in the repo,
such as a minimum test count. A case whose expected outcome nobody has decided gets no verdict: it asks you, with one proposed answer.

## test-suite-audit

Run `/test-review:test-suite-audit`. It's read-only and applies the same judgement to every test.

1. **Inventory and cost.** It counts tests per source set and prices each CI lane from the JUnit XML of recent green runs, marking estimates. It also names lanes nothing runs.
2. **Slices by feature, not by layer.** A duplicate lives in two layers or on two platforms, so a reviewer who sees one layer never finds it. Above about 100 tests each slice goes to
   a read-only subagent, and two verdicts per slice get spot-checked.
3. **Crosses the slices.** A test that one slice names as coverage must not be one another slice deletes.
4. **Looks for gaps.** It asks you, or reads the README, for the two or three critical paths, such as the purchase or the sync, then lists the regressions that would hurt and looks for a test that catches
   each one, on every platform that runs the code.
5. **Writes the report** to `build/test-audit/<yyyy-mm-dd>.md`: a summary with the CI minutes per run you'd save, findings across tests, verdicts per slice, gaps, and as few proposed tickets as
   the work allows. Filing them waits for your yes.

It needs `test-value-review`, so install the plugin rather than copying this skill alone.

## Requires

A Kotlin, Android or KMP repo. Pricing CI lanes is easiest with GitHub Actions and `gh`. With Gitea, GitLab or other CI, use its artifact API or UI.
