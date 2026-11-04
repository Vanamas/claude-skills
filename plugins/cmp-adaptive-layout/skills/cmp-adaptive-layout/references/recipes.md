# Screen recipes

Find the archetype, check the matrix, apply only what fails. Keep phone portrait unchanged, and when a recipe does nothing visible, record `no change` and move on.

## Form

Stretched text fields and full-width buttons.

- Content margin as `contentPadding` of the scroll container.
- It must scroll and have `imePadding`. A centered `fillMaxSize` column has neither: make it `verticalScroll` plus `imePadding` first. Check the save action stays reachable with the keyboard up in the shortest window the app allows (closed landscape is 466 pt tall).
- Do not split a form into two columns unless the owner asks. That is a design change.

## Stacked dashboard

A plain `Column` of cards that fit on the phone it was built on. Nothing tells you it is cut off: there is no scroll, so the actions below the edge simply cannot be reached. This is the commonest real defect, and portrait hides it.

- Add `verticalScroll` to the column. Order matters: Scaffold padding, then scroll, then content padding.
- First check that nothing inside asks for `weight` or `fillMaxHeight`, which a scrolling column does not allow.

## Multi-column text

Splitting by line count alone can leave a heading at the foot of a column, away from what it introduces. A tablet in landscape shows it first. Count a heading together with what follows it.

## Chrome in a low window

Measure before you decide. On a 360 dp high phone held sideways the status bar and a 64 dp top app bar took 88 dp, and with a bottom control bar a song had 51 % of the window left. Portrait never shows this.

Standard answers, cheapest first:

| Answer | How | Keeps back and actions |
|---|---|---|
| Hide while scrolling | `TopAppBarDefaults.enterAlwaysScrollBehavior`, connected with `nestedScroll`, chosen only at compact height | Yes, they return on the first pull down |
| Hide on compact height, tap to return | UIKit's `hidesBarsWhenVerticallyCompact` does this. Compose has to build it | Only after a tap |
| Drop the bar | Fine on a tab root with only a title, because the rail already names the tab | There is nothing to keep |
| Lower bar | `expandedHeight` on `TopAppBar` | Yes, saves little |

Removing a bar everywhere is not one of them: a detail screen still needs its back button, and actions need a new home. This changes what the user sees, so it is the owner's decision. Name the option and propose one. Read the height from the window, in the same place as the rest of the size-class rules. A `BoxWithConstraints` below a header reports what is left under it, not the window, so move it above the Scaffold if a rule needs the real height.

## Reading or settings

Long text lines at Expanded width.

- Content margin. Same as a form.
- Check sticky headers or section backgrounds still line up with the content.

## List

- Single-column: content margin.
- Dense cards at Expanded width: adaptive column count, `GridCells.Adaptive(minSize)` first. Fixed counts only when items have a designed layout. Sorted lists stay one column if order must read top to bottom.
- Keep the FAB in the Scaffold slot so it follows the inset, and give the list a bottom `contentPadding` that clears it (56 dp, 16 dp margin, a little air). Without it the FAB sits on the last row's trailing control even at the end of the scroll. A short phone window shows this first, but any window with enough rows has it.

## Grid

- Count from the available width, not the device.
- Check the count on all five poses, since 466, 669 and 867 pt are all real widths.
- Even counts leave a gutter that can meet the crease. Only worth doing if the owner chose fold awareness.

## List-detail

- Relies on the foundation's per-pane insets. Check the inner edges first.
- Back: a single arrow, on the list side. In one pane the detail shows its arrow.
- Selection survives closing the device (two panes to one) and reopening. Test it: select, close, back, open. `if (twoPanes) A() else B()` is two call sites, so state saved inside either branch goes when the window crosses the gate. Keep the selection above the branch.
- A placeholder shows when nothing is selected in two panes.
- A list with a fixed width leaves the detail whatever is left. Use the split ratio and the gate in `foundation.md`.
- Check the narrowest two-pane window and the widest one: a list row can wrap in a 40 % pane on a tablet in portrait, and labels can break mid-word in a narrow detail.

## Canvas or game

Custom layout with its own thresholds.

- Replace aspect-ratio checks with the width and height classes where it changes nothing for phones.
- Tap targets near the fold matter more here than anywhere else, but move them only if the owner chose fold awareness.
- Closed landscape is the tightest: 466 pt tall with 84 pt to one side.
- A drawn frame tied to logic, such as a scanner reticle and its decode window: both read one function, or capping the drawing leaves the logic acting on what the user cannot see. Changing it can change how the feature works, so test the feature itself on a real device and tell the owner if you could not.
- Full-width actions over a viewfinder or a canvas need a width cap in a wide window.

## Pager or onboarding

- Cap the content width. Pages stretched to 951 pt read badly.
- Check the illustration's aspect ratio and the bottom action.

## Dialogs and sheets

Bypass the Scaffold, so they are where inset bugs hide.

- Platform `AlertDialog` is centered and safe.
- Custom bottom-anchored surface: use `safeDrawing` on the sides as well.
- Keep width bounded: a sheet at 951 pt looks broken. Material's bottom sheet caps itself; a custom one does not.
- Native presentations (share sheet) follow the OS.

## Pointer, keyboard and D-pad

Applies where the audit's "Targets beyond touch" names a target, and on any tablet with a keyboard. Not yet tried on a project with this skill, so treat it as a checklist, not as findings.

- Walk one flow with Tab and arrow keys only. Every action must take focus and show it. On a TV this is the only input.
- Custom `pointerInput` and `clickable` on bare layouts get no hover state on their own; Material components do.
- Drag and swipe need a second way in, because a mouse has no swipe.
- Wide windows on these targets are often resized live. Layout must follow the window with no restart.

The Android `adaptive` skill covers the Android side in depth, including its own APIs. Check that any API it names exists in `commonMain` before using it here.

## Navigation chrome

- Tabs: see `options.md` first for the library route. By hand it is one branch at the shell, with the content in `movableContentOf`: the code is in `foundation.md`, and without it rotation loses all state below the shell. Keep the selected tab outside the branch too, in `rememberSaveable` or the ViewModel. The rail pads the leading safe area itself, and needs the same inner-edge inset care as a pane. Moving from bar to rail is visible to users, so confirm with the owner.
- A tab bar and a drawer together: decide what each holds before moving either, because a rail can absorb both. That is the owner's call.
- Drawer plus stack, no tabs: permanent drawer on the root screen at Expanded width, modal below. Nothing Duo-specific is needed.
