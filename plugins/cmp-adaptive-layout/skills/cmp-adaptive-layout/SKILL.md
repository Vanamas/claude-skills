---
name: cmp-adaptive-layout
description: Make a Compose Multiplatform app adapt to phones, tablets, foldables and iPhone Duo, one screen at a time. Audit first, then a shared foundation, then migrate screen by screen with a ledger, then the Duo store screenshots. Use whenever a KMP or CMP project needs adaptive layout, tablet support, landscape fixes, two-pane or list-detail work, foldable or iPhone Duo readiness, camera-column or hinge problems, or the April 2027 Duo screenshot requirement. Also in Czech "adaptivní layout", "podpora tabletu", "připrav appku na iPhone Duo", "skládací iPhone", "rozlož to na tablet", "migruj obrazovky po jedné", "jak to vypadá na Duu". Pure Android project: use Google's `adaptive` skill. Pure SwiftUI or UIKit: use Apple's `app-resizability`.
---

# Adaptive layout for Compose Multiplatform

Compose Multiplatform draws its own pixels on iOS. Apple's automatic Duo behaviour (bars moving sideways, controls avoiding the fold) does not reach it. Only the window size and the safe area do, and those arrive correctly. So the work is ordinary adaptive layout plus a few inset rules, and most screens need checking rather than rewriting.

The goal is every window a device can give the app: phones in both orientations, tablets of any size, resized windows, foldables. Duo is one more window size. Rules read the window, not the model, so a fix made for one device helps the others.

Work in this order and do not skip ahead. A foundation mistake repeated across twenty screens is the expensive failure.

1. **Audit**: read-only picture of the repo.
2. **Foundation**: one change that every screen then relies on.
3. **Screen loop**: one screen, one change, verified, recorded.
4. **Release**: Duo screenshots and store requirements.

A repo's own CLAUDE.md wins over this skill on architecture, naming, tests, commits and who may merge. If it has a size-class or inset convention, use that and say so.

`references/facts.md` holds the measured Duo numbers. They carry a date and a toolchain. If the project's Compose Multiplatform differs, or a newer Xcode or iOS is out, treat them as a starting point. Run the probe only when a decision rests on an exact number; otherwise pixels on the matrix answer the question.

## 1. Audit

```bash
python3 -X utf8 ${CLAUDE_SKILL_DIR}/scripts/audit.py <repo> > <scratchpad>/adaptive-audit.md
```

It reports versions, iOS prerequisites, Android manifest locks, targets beyond touch, code signals with file and line, a screen table, the shell, a short list of screens to open first, top bars and previews. All of it is lexical, so read each `idiom`, `orientation` and `bars-padding` hit before you believe it.

Read "Shell" and "Open these first" as a starting list, not as the defects. On one mature app that list named every real defect a device later confirmed. On the next it named none of the three: those were a shell losing state on rotation, a fixed pane width and a viewfinder, found through the shell, the fixed-pane signal and pixels. A line that says `scrolls via X` means something the screen calls scrolls: if X wraps the whole screen, the screen is fine.

Then read the code the script cannot judge:

- Where does the window size class come from? Is there one authority or several?
- Does the app have tabs? `references/options.md` says what that changes. An app without tabs has no use for a tab library.
- How is two-pane built, and which screens pair up? The script's archetype column does not see pairs, so correct it.
- Are Scaffolds nested? A screen Scaffold inside a shell Scaffold pads the system bars twice unless the shell consumes them. Check this on a phone first, because it is a bug today.
- Which forms have neither scrolling nor `imePadding`? In a short window the keyboard covers them.
- Is the app iPhone-only or portrait-only? Duo resizes it anyway, but iPad and landscape are the owner's decisions and they change the matrix.
- On Android, does `configChanges` absorb the fold (`smallestScreenSize`, `screenLayout`, `screenSize`)? If not, the activity is recreated and plain `remember` state, such as a selected tab, is lost. If it does, state can still be lost: see the shell in `references/foundation.md`.
- What can the test suite reach, and is there a way to open a screen directly (a screenshot mode, a deep link)? This decides how cheap verification will be.

Report to the owner: what already works, what is broken, which decisions are theirs. Stop there if they asked only for an assessment.

If the working tree has uncommitted edits in a screen you would touch, say so and ask before starting on it.

## 2. Foundation

One change, before any screen. `references/foundation.md` has the code. Take only the parts the audit and your reading showed are missing.

- **One size-class authority.** Every layout decision reads it. Thresholds elsewhere are debt to list, not to fix now. The numbers live in the authority itself: public breakpoint constants beside it are a second authority that screens keep importing. Only the shell reads the window; a screen beside a rail or pane reads its own container, or it picks a wide layout in a narrow slot. A window read derives the class (`derivedStateOf`), so its caller recomposes when the class changes and not on every resized pixel.
- **Shell state.** Bar and rail in separate branches rebuild everything below them on rotation. This is foundation, and it comes first.
- **Prerequisites.** Launch screen, UIScene lifecycle, four iPad orientations. Do not delete `UIRequiresFullScreen` on your own; ask.
- **Inset rules.** The Scaffold handles the normal case. Surfaces outside a Scaffold use `safeDrawing` or `systemBars`, not `navigationBars`.
- **Per-pane insets.** In a two-pane layout each pane consumes the safe-area side it does not touch. This is a real bug on Duo and on Android phones with a landscape cutout.
- **Split ratio.** Two panes split by window width: equal in the narrow band, where foldable hinges sit in the middle, list narrower on large tablets. No device check and no bridge.
- **Content margin helper.** One tested function so single-column screens stop stretching. A repo that caps width its own way, such as `widthIn(max)`, keeps its way. If the screens you picked do not need a margin, skip it and write the choice under Decisions in the ledger. Decide once whether the cap includes the gutter, and give the helper one meaning: a helper that returns gutter plus margin makes every screen with its own gutter subtract it again. A scrolling column gets its own helper that puts the scroll outside the cap; otherwise that modifier order is copied into every reading screen.
- **Test window.** One shared wrapper for "a window wider than the caps" (half density doubles the test window in dp on every host) and one for a low window, in the test-support module before the first screen test. Written per test file, they are eight copies by the end.
- **Previews.** Copy `assets/AdaptivePreviews.kt` into the shared UI module, so the owner can check any screen in the IDE without building for a device. Take only what this pass will use: without Duo work, leave out the Duo annotation and guide frame (unused code a review removes), and name the file after the one annotation that remains if the repo's lint wants file and declaration to match. Each module with previews needs `ui-tooling` on its runtime classpath, or they compile and fail to render. See `references/verification.md`.
- **Ledger.** `audit.py <repo> --write-ledger docs/adaptive-ledger.md`, then correct the archetypes by hand. It is what lets a later session continue.

**Fold awareness beyond the split ratio is a product decision, so ask the owner.** A fold through content is not a defect by Apple's guidance for continuous content, and the fold is hidden in the flat pose. The default is to leave single-pane screens alone. The options and their cost are in `references/foundation.md`.

Leave phones in portrait untouched: they must render the same before and after, which is what makes the migration safe to ship in slices. Phone landscape falls into a wider class and may legitimately change, so look at it rather than assume.

## 3. Screen loop

Before you pick a screen, walk the whole app once on a low window and a tablet (`references/verification.md`) and keep the shots as the baseline. Then take the next `todo` row: what the walk showed broken, the audit's list, then the most-used screens. For that one screen:

1. Read the screen and its ViewModel state. Confirm the archetype.
2. Look at it on the matrix first. If it already holds up, mark it `no change` with the poses you saw. That is a valid and common result, so do not invent work.
3. Otherwise apply the archetype's recipe from `references/recipes.md`. Reuse the foundation helpers. A new threshold goes into the size-class authority, not into the screen, and the owner hears about it.
4. Add a test for any logic you introduced, and for a screen that gained a scroll: put it in a window too low to fit and `performScrollTo` its last control, which fails with no scroll to act on. Follow the repo's rules on tags versus positions. Undo the fix once to see each test fail. Run the whole suite too: existing tests can pin a width-dependent layout, so when one breaks, say which requirement it still guards before you change it.
5. Give the screen's stateless composable `@PreviewAdaptiveWindows`, with sample state. A screen that takes a ViewModel and has no stateless overload gets one only if extracting it is small; otherwise preview its content composable, or write in the ledger why it has no preview. Verify on the matrix again and look at the pixels. Phone portrait must be unchanged. A preview shows the layout early, it does not replace this check.
6. Update the ledger row and the repo's living docs. Stage by explicit path and stop. Commit only if the owner asked.

One screen per change, even when the next one looks identical. The exception is one defect with one fix repeated on several screens, such as a FAB clearance, which reads better as a single commit. The reviewer has to be able to look at one before and one after. If a recipe would change a screen's content or hierarchy rather than its arrangement, that is a design decision: name it, propose one answer, wait.

When a session ends, the ledger says where to continue. Write what nothing verified under "Open risks".

### Sweep before the PR

The loop looks at one screen at a time, so what repeats across screens shows only at the end. Once no row is `todo`, read the whole diff once:

- The same modifier chain, margin arithmetic or test setup in three screens belongs in the foundation. Move it there before review does.
- Grep the old breakpoint and max-width constants and the library call the authority replaced. Shared components (a filter bar, a toolbar) are not ledger rows and keep a raw threshold the loop never visited. With no reader left, delete the constants and drop the dependency.
- Parameters the migration added with a default every caller overrides become required.
- An eager scrolling column replaced by a lazy list or grid now disposes off-screen items: check for state held in `remember` inside them, and that the margin still scrolls like on the other screens.
- Rerun every lane after the sweep. It moves shared code, so the earlier green runs no longer cover it.

## 4. Release

- From **April 2027** App Store submissions need iPhone Duo screenshots: inner 2007×2853 and outer 1398×2034 in portrait. Confirm against Apple's current list.
- `simctl io <udid> screenshot` without `--display` fails on Duo. See `references/verification.md`.
- The automatic behaviour depends on the SDK the app is built with, so the full picture only exists from an Xcode 27.1 or newer build.
- Device-specific layouts must not reach users as a Duo-only code path. Nothing here should branch on the model.

## Reporting

Separate what you saw on a device from what you only reasoned. Say which poses you checked, and who performed the pose if a person did. "Done" with an unverified pose is wrong; list the pose under open risks instead.

## Files

- `scripts/audit.py`: read-only audit, optional ledger.
- `scripts/duo-sim.sh`: find the Duo runtime, create the simulator, shoot both displays.
- `scripts/duo-watch.sh`: screenshot and log on every pose change.
- `scripts/tour.sh`: run a Maestro flow on one device, check the shots, build a contact sheet.
- `assets/maestro-tour.yaml`: flow template for `tour.sh`.
- `assets/AdaptiveProbe.kt`, `assets/AdaptiveProbeNative.swift`: temporary measuring probe. Never commit.
- `assets/AdaptivePreviews.kt`: preview annotations for every window, Duo sizes, Duo guide frame. Meant to be committed.
- `assets/ledger-template.md`: ledger skeleton.
- `references/facts.md`: measured values, Apple's rules, sources.
- `references/foundation.md`: size class, insets, panes, margins, fold options.
- `references/recipes.md`: what to do per archetype.
- `references/verification.md`: pose matrix, simulator traps.
- `references/options.md`: library and API comparison.
