---
name: test-value-review
description: >
  Use before adding tests or after writing them, in any Kotlin, Android or Kotlin/Compose
  Multiplatform repo - a ticket's planned tests, the other cases a UI-test flow offers, tests a
  subagent wrote, the tests in a PR under review - to decide whether each test earns its place and
  its CI time. Symptoms: a test of what the compiler or a mock already guarantees, a near-copy at
  another layer, a device or simulator test for logic a ViewModel decides, one UI test per screen
  state, the same test written for Android and iOS. Also in Czech: "zkontroluj testy", "má ten test
  smysl", "nejsou ty testy zbytečné", "review testů". A repo-local test-review skill wins over this one.
---

# Does this test earn its place?

Every test is paid twice: in CI minutes and in upkeep each time a change touches what it covers.
It earns that only by catching a regression no cheaper test catches.

This skill decides, per test: **keep / merge / move down / delete** ("move down" = to a cheaper
layer). It does not write tests.
Review the *plan* when you can: a test never written costs nothing to delete.

## 0. Map the repo's layers and what CI pays for

Once per repo, before the first verdict - from `CLAUDE.md`/`AGENTS.md`, the CI workflows and the
test source sets, found without worktrees or build output:

```bash
find . -type d \( -name '.?*' -o -name build -o -name DerivedData -o -name Pods -o -name node_modules \) -prune \
  -o -type d \( -path '*/src/*Test' -o -path '*/src/test' -o -name '*Tests' \) -print -prune
```

| Layer, cheapest first | Typical source set | Where it runs |
|---|---|---|
| shared unit | `commonTest` | every target the module has - JVM/Android host, iOS simulator, JS/Wasm |
| platform unit | `test`, `jvmTest`, `androidHostTest`/`androidUnitTest`, `iosTest`, `webTest` | that platform only |
| Compose UI on the JVM | `runComposeUiTest` in `commonTest`/`desktopTest`/`jvmTest`, Robolectric | no device |
| device or simulator | `androidDeviceTest`/`androidInstrumentedTest`, XCTest/XCUITest | emulator, simulator |
| end-to-end | Maestro flows, mock-backend suites, real backend | device + app build |

Then read which lanes CI runs on a PR, which only after merge, on release or by hand - from each
workflow's trigger (`on:`) - and on what runner (`runs-on`). On `self-hosted` runners there is no
per-minute bill: the cost is wall time and queueing, and an iOS lane's time is mostly building and
linking the test binary, not running methods - one more method in an existing class costs
milliseconds, a new test binary or a new device flow costs minutes. On GitHub-hosted runners a macOS
minute costs about ten times a Linux one, so every test on an iOS target - a `commonTest` test
included - is the expensive kind. A test on a lane CI
never runs guards its risk only when someone runs it by hand - and a lane that runs a curated list
of classes never runs a new class until someone adds it there.

## 1-4. Per test, in order - the first "no" decides

1. **Name the risk.** One sentence in user or contract terms ("a signed-out change is reported as
   unsynced"). None, or it is the compiler's or a library's job (a getter, data-class equality, a
   mock returning its stub, DI resolving, a constant equal to itself, a stdlib call) → **delete**.
2. **Search for it at every layer** - by the class under test, the endpoint, the string resource,
   the screen - across every source set from step 0. Open every candidate and read its assertions:
   a name is not evidence, a test of the same screen that checks something else covers nothing, and
   a capture with no assertion covers nothing. Same risk, same layer → **delete**; it asserts one
   thing more → **merge** that assertion into the existing test.
3. **Lowest layer that catches it.** What decides the outcome?
   - Pure logic (ViewModel, use case, repository, mapper, parser) → shared unit test. The same test
     in two platform sets → one `commonTest` test, unless the code under test is platform code.
   - What a composable draws for a state → Compose UI test on the JVM, no device.
   - Device, simulator or end-to-end only for what nothing cheaper sees: navigation and back stack,
     a real request reaching a screen, platform APIs (camera, storage, keyboard), several screens
     together.
   A higher-layer test that asserts only what a lower one decides → **move down**; when the lower
   test exists → **delete**.
4. **UI tests are flows.** One happy-path flow per user goal; screen states (loading, error, empty)
   go below the device. Before adding a device/E2E test, ask whether it is a step of a flow that
   exists - Back from the last screen, a failed load then Retry - and extend that flow: every
   device test is another app start. A flow that grows is renamed and its comment says what it now
   checks.

**Multiplatform:** code shared by both platforms is tested where both run it (`commonTest`), not
twice; a fix to platform code (`iosMain`, `androidMain`, an `expect`/`actual`) is tested on that
platform. Before calling shared logic covered on a platform, trace that platform's path into it - an
`iosMain` input filter or an `androidMain` mapper can drop what the shared parser's tests feed it, and
then the fix never reaches that platform's users. A test that guards shared code on one platform only,
or a platform path no test reaches, is a finding, not a verdict - say so.

On a tie, the cheaper test wins: shared unit, platform unit, JVM UI test, a step in an existing
flow, a new device test.

## Output

One row per test, in the conversation's language (illustrative rows, invented names):

| Test | Risk it catches | Already covered by | Verdict | Why |
|---|---|---|---|---|
| `SyncScreenTest.shows_offline_banner` | offline shows no banner | `SyncViewModelTest.offline_state` | delete | the ViewModel decides it; no wiring added |
| `ScoreInputAndroidTest.arabic_digits` | non-Latin digits rejected | - (searched: `parseScore`, `ScoreInput*`) | move down | the parser decides → `commonTest`, runs on both platforms |

"Already covered by" names `file::test`, or `-` with what was searched. It counts only a test that
asserts the same behaviour, not one whose path merely passes through it.

Then stop. Apply verdicts only to tests written in this session; deleting, moving or merging an
existing test is the owner's call - the table is the proposal. Before proposing deletes, look for
the repo's own guards on the suite - a minimum test count per module, a coverage floor, a list of
classes a lane runs - and say which a delete would trip. Such a floor guards against tests that
silently stopped running, not against deleting them: a cleanup PR lowers it in the same commit as the
deletion, by the number deleted and with the reason, and the owner approves that line. A move down: write the cheaper test,
see it fail on a broken implementation, then remove the expensive one.

A case whose expected outcome nobody has decided (a double tap, a screen with no loading state)
gets no verdict: ask the owner in chat, with one proposed answer, and never leave it in a PR body.

## Mistakes

| Thought | Reality |
|---|---|
| "A unit test exists for that class" | For *this* path? Read its assertions. |
| "It was hard to write, keep it" | Cost already paid is no reason to keep paying. |
| Moving a navigation test to a unit test | A unit test that mocks the wiring tests the mock. |
