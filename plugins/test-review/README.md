# test-review

Two skills for deciding whether a test earns its place, for Kotlin, Android and Kotlin/Compose
Multiplatform repos. A test costs CI time and maintenance every day, and a passing one can still catch
nothing.

| | `test-value-review` | `test-suite-audit` |
|---|---|---|
| Looks at | A plan or a diff: a ticket's planned tests, a PR, tests a subagent wrote | The whole suite |
| When | Before adding tests or after writing them | About monthly |
| Result | A verdict per test | Where CI time goes, duplication, missing coverage |

## test-value-review

Run `/test-review:test-value-review`, or ask "does this test make sense?". For each test it answers
**keep**, **merge**, **move down** or **delete**, naming the risk the test catches and what already covers
it. Typical catches:

- a test of what the compiler or a mock already guarantees
- a near-copy of a test at another layer, or on another platform
- a device or simulator test for logic a ViewModel decides
- one UI test per screen state

## test-suite-audit

Run `/test-review:test-suite-audit`. It applies the same judgement to the whole suite: it prices CI lanes,
slices tests by feature to find duplication across layers and platforms, and looks for critical paths with
no test. It needs `test-value-review`, so install the plugin rather than copying this one skill alone.

## Good to know

Both propose and don't delete existing tests. A repo-local test-review skill wins over these. Pricing CI
lanes is easiest with GitHub Actions and `gh`; with another CI, use its artifacts instead.
