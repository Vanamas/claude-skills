# Foundation

Take only what the audit showed is missing. Examples use a project's own `LocalWindowSizeClass`; substitute whatever authority the repo has.

## One size-class authority

Pick one source and read it everywhere. A small enum-based class fed by `BoxWithConstraints` at the root works on every target and has no alpha dependency:

```kotlin
enum class WindowWidthClass { Compact, Medium, Expanded }   // <600, <840, else
enum class WindowHeightClass { Compact, Medium, Expanded }  // <480, <900, else
```

Measure the window from constraints at the root, not from a display API. On Duo this gives the classes in `facts.md` with no extra work. Other choices are in `options.md`.

Do not branch on `maxWidth > maxHeight`. Open portrait is 669×951 and closed landscape 678×466, and they need different layouts for reasons the aspect ratio does not say. Height class says whether vertical chrome fits.

## Shell: state across bar and rail

A hand-written shell has two branches, so the content has two call sites. Crossing them, which is what turning a phone does, rebuilds everything below: the NavHost, scroll positions, selections, every `rememberSaveable`. It happens with the manifest absorbing the change and no plain `remember` in sight, so nothing in the code looks wrong. Run on a project, the fix is one composition held across both branches:

```kotlin
val currentContent by rememberUpdatedState(content)
val movableContent = remember { movableContentOf<PaddingValues> { padding -> currentContent(padding) } }
BoxWithConstraints(Modifier.fillMaxSize()) {
    if (maxWidth >= railMinWidth) {
        Row {
            NavigationRail { items() }
            Scaffold(Modifier.weight(1f)) { padding -> movableContent(padding) }
        }
    } else {
        Scaffold(bottomBar = { NavigationBar { items() } }) { padding -> movableContent(padding) }
    }
}
```

`NavigationSuiteScaffold` has one content slot and does not have this problem. Check it the way `verification.md` says: scroll, rotate, look. The test has to cross the bar and the rail, or it passes either way.

## Inset rules

1. A `Scaffold` with the default `contentWindowInsets` and a `TopAppBar` handles all four sides. Keep it. Do not add your own padding on top.
2. Scaffold content must apply `innerPadding`. For a list, pass it as `contentPadding` so items scroll under the bars.
3. A surface outside a Scaffold (custom `Dialog`, full-screen overlay, bottom bar placed by hand) uses `WindowInsets.safeDrawing` or `systemBars`.
4. `navigationBarsPadding()` alone is right only for a surface that stays clear of the sides. If it stretches edge to edge on the outer display, it goes into the camera column's inset.
5. `imePadding()` on scrollable forms, and after `consumeWindowInsets(innerPadding)` so the bottom inset is not counted twice.
6. A Scaffold inside a Scaffold: the shell applies `consumeWindowInsets(innerPadding)` next to `padding(innerPadding)`, otherwise the inner one pads for the bars again.

## Per-pane insets in a two-pane layout

Each pane has its own Scaffold, and each Scaffold pads for every edge of the safe area, including an edge the pane does not touch. On Duo the list pane gets 84 pt of blank space in the middle of the split. An Android phone with a landscape cutout gets the same gap.

Consume the side facing the other pane. `Start`/`End` keeps it right in RTL.

```kotlin
Row {
    Column(
        Modifier
            .weight(listWeight)
            .consumeWindowInsets(WindowInsets.safeDrawing.only(WindowInsetsSides.End)),
    ) { list() }
    Column(
        Modifier
            .weight(detailWeight)
            .consumeWindowInsets(WindowInsets.safeDrawing.only(WindowInsetsSides.Start)),
    ) { detail() }
}
```

`safeDrawing` covers both `systemBars` and `displayCutout`, so this works on both platforms. A library scaffold such as `ListDetailPaneScaffold` needs the same check by eye.

## When two panes are allowed

Two conditions, and neither is a device:

- **Each pane holds what a phone screen holds.** Find the narrowest width at which the detail still reads, in pixels, and allow two panes from twice that. On the app where this was tried, a 319 dp detail broke labels mid-word and 350 dp held, so the gate became 700 dp. Expanded (840) is the safe default for a new layout.
- **Height is not Compact.** A phone held sideways gets one full-width pane: two panes under a status bar and a header leave a slit each.

Read the width the panes really get, after the rail, not the window. A repo's existing gate is the owner's: raising it takes two panes away from a device someone uses, such as a tablet in portrait, and lowering it gives narrower panes. Show what each option does to the matrix, propose one, and put the number in the size-class authority.

## Split ratio in a two-pane layout

Decide the split from the width of the window, never from the device. Equal panes below about 1000 dp, list narrower than detail above that (40/60 is a sound start):

```kotlin
fun listPaneFraction(available: Dp): Float = if (available < 1000.dp) 0.5f else 0.4f
```

Why that band: a 40 % list is cramped at 840 to 1000 dp, and the open foldables live there. Their hinge runs down the middle of the window, so 50/50 lands on it with no platform API and no bridge. On open Duo the boundary is at 475.5 pt and the division centre at 475. A large tablet keeps the room for the detail.

Measure `available` on the Row that holds the panes, before any pane consumes an inset. The hinge is centred on the window, not on what the camera column leaves.

Beside a rail the Row is narrower than the window, so the split no longer lands on the hinge. By arithmetic, an 80 dp rail on open Duo puts the boundary at 515 against a hinge at 475. Not looked at on a Duo. The panes still work, so write it under "Open risks". To land on the hinge, make the list `window / 2 - rail` wide.

Measured costs on open Duo: the detail pane keeps 391 of its 475 pt, because the camera column takes 84 from it. Pane content with a 16 pt margin reaches 4 pt into each side of the 40 pt division. That is a screen edge in the flat pose and close to the crease in the half fold.

## Content margin

Single-column screens should grow margins, not content. Apply the margin as `contentPadding` of the scrolling list, so that dragging beside the content still scrolls.

```kotlin
fun contentSideMargin(width: WindowWidthClass, available: Dp): Dp = when (width) {
    Compact -> 16.dp
    Medium -> 24.dp
    Expanded -> (available - 840.dp).coerceAtLeast(0.dp) / 2 + 32.dp
}
```

Pass the width the screen actually got (`BoxWithConstraints.maxWidth` inside the Scaffold), not the window. Unit test it. The Compact value must equal what the screens already use.

Replace only the horizontal part of what the screen has now. If it uses `Modifier.padding(16.dp)` around the list, keep the vertical part where it is, otherwise the top and bottom clipping changes on phones too.

Measured: the 840 cap does little on open Duo. 867 pt of usable width gives 45 pt margins and still 776 pt fields, because it is closer to a small tablet than a large one. It starts to matter on an iPad. A lower cap for forms is a design choice for the owner.

A phone in landscape can reach Expanded (844 pt gives 34 instead of 16). That is intended.

## Fold handling: the owner's decision

Apple's position: continuous scrolling content may run through the fold, discrete controls should avoid it. The division is inactive when the device lies flat, so nothing is wrong visually until the half-fold pose. A two-pane layout already avoids the crease through the split ratio above, which needs no bridge. What is left is single-pane screens. Offer these, recommending the first:

| Option | Cost | Gain |
|---|---|---|
| **Do nothing more** | none | Works. On a single-pane screen a control can sit across the crease in the half-fold pose |
| **Full fold awareness** | Swift bridge, a `CompositionLocal`, layouts that read it, a pose in every review | Single-pane screens can avoid the crease, and layouts can react to the half fold, such as a tabletop pose |

Sketch of the bridge, not yet run end to end. The Swift read side is proven by the probe, the Kotlin side is not:

- Swift: read `view.reservedRegions(kind: .division, options: .includeInactive)` on `viewDidLayoutSubviews` and from a `UIHingeInteraction`, then pass rects to Kotlin.
- Kotlin: a `MutableStateFlow<List<FoldRegion>>` set from Swift, exposed through a `CompositionLocal`, always empty on Android and older iOS.
- Availability check `#available(iOS 27.1, *)`, and do not read the model.

Convert to the `Rect` the Compose root sees. Use the region for layout only when `isActive`.

## Tests

- Pure functions (size class, margins, column counts) get JVM tests.
- Do not assert on-screen positions unless the repo allows it. Most layout proof comes from looking at the matrix.
- Keep tablet-gated tests running in CI if the repo has them. Inset changes must not regress them.
