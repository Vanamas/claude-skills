# cmp-adaptive-layout

Makes a Compose Multiplatform app work in every window a device can give it: phones in both orientations, tablets
of any size, resized windows, foldables and iPhone Duo.

Compose Multiplatform draws its own pixels on iOS, so Apple's automatic Duo behaviour doesn't reach it: bars don't
move sideways and controls don't avoid the fold. The window size and the safe area do arrive correctly. The work is
therefore ordinary adaptive layout plus a few inset rules, and most screens need checking rather than rewriting.

This skill is still changing. Its measured Duo numbers carry a date and a toolchain, so on newer versions treat them
as a starting point.

## When to use it

Use it for tablet support, landscape fixes, two-pane or list-detail layouts, foldable or Duo readiness, camera-column
or hinge problems, or the Duo store screenshots. If you only want an assessment, it can stop after the audit.

For a pure Android project use Google's `adaptive` skill. For pure SwiftUI or UIKit, use Apple's guidance.

## How it works

The order is fixed, because a foundation mistake repeated across twenty screens is the expensive failure.

### 1. Audit

A read-only script reports versions, iOS prerequisites, Android manifest locks, code signals with file and line, a screen
table, the app shell and the screens to open first. Its hits are lexical, so they are places to look rather than verdicts.
The skill then reads what the script can't judge: where the window size class comes from, nested Scaffolds, forms the
keyboard would cover, and state lost on rotation.

You get what works, what's broken, and which decisions are yours.

### 2. Foundation

One change that every screen then relies on, taking only what the audit showed is missing:

| Part | Purpose |
|---|---|
| Size-class authority | Every layout decision reads the same source |
| Shell state | Switching between bar and rail no longer rebuilds everything below it on rotation |
| Prerequisites | Launch screen, UIScene lifecycle, iPad orientations |
| Inset rules | Surfaces outside a Scaffold use the right insets |
| Per-pane insets | Each pane handles the safe-area side it touches; a real bug on Duo and on Android cutouts |
| Split ratio | Two panes split by window width, with no device checks |
| Content margins | Single-column screens stop stretching |
| Test windows | One shared wide and one low test window, instead of a copy per test file |
| Previews | Annotations for every window, so you can check a screen in the IDE |
| Ledger | A record of every screen that lets a later session continue |

### 3. Screen loop

One screen per change:

1. Read the screen and confirm its archetype.
2. Look at it on the device matrix. If it holds up, mark it `no change`, which is a valid and common result.
3. Otherwise apply the archetype's recipe.
4. Test any new logic, and add previews.
5. Update the ledger, stage by explicit path and stop.

The checks go in this order. The first three catch nearly everything and need no special device:

| Target | Catches |
|---|---|
| Phone portrait | Regressions; it must look unchanged |
| Phone landscape | Short height, sideways insets |
| Tablet, smallest and largest, both orientations | Stretched content, two panes appearing on rotation |
| Duo poses: open and closed, portrait and landscape | Camera column, fold through content, tight heights |
| Android with a landscape cutout | The same per-pane bug as Duo |

Screens also get dark mode, font scale, right-to-left where the repo ships it, and a check that state survives rotation.

Once every screen is done, one sweep over the whole diff moves repeated code into the foundation, deletes the old
breakpoint constants nothing reads any more, and reruns every test lane.

### 4. Release

Duo store screenshots: from April 2027 the App Store requires them, per the skill's facts file. Check the dates and sizes against
Apple's current list.

## What it won't do on its own

- Change phones in portrait: they must render the same before and after, so the migration can ship in slices.
- Branch on the device model. Rules read the window, so a fix for one device helps the others.
- Decide fold awareness beyond the split ratio, whether to support iPad or landscape, or remove `UIRequiresFullScreen`. It asks.
- Commit, unless you ask. Your `CLAUDE.md` wins on architecture, naming, tests and commits.
- Call something done without having seen it: a pose nobody verified goes under "Open risks" in the ledger.

## Scripts and files

| File | Purpose |
|---|---|
| `scripts/audit.py` | The audit; with `--write-ledger`, also creates the ledger inside the repo |
| `scripts/tour.sh` | Runs a Maestro flow on a device, checks the shots, builds a contact sheet |
| `scripts/duo-sim.sh` | Finds the Duo runtime, creates the simulator, shoots both displays |
| `scripts/duo-watch.sh` | Takes a screenshot and a log on every pose change |
| `assets/AdaptivePreviews.kt` | Preview annotations, meant to be committed |
| `assets/AdaptiveProbe.kt`, `assets/AdaptiveProbeNative.swift` | A temporary measuring probe, never committed |
| `references/` | Measured facts, foundation code, recipes per archetype, the device matrix and library options |

## Use

Run `/cmp-adaptive-layout:cmp-adaptive-layout`, or just ask, for example "add tablet support" or "get this app ready for iPhone Duo".

## Requires

- Python 3 for the audit.
- Android tools, Xcode and the iOS Simulator to check on devices.
- For Duo: Xcode 27.1 or newer with its runtime.
- Optional: [Maestro](https://maestro.dev), which makes walking the screens much cheaper.
