# cmp-adaptive-layout

Makes a Compose Multiplatform app work in every window a device can give it: phones in both orientations,
tablets, resized windows, foldables and iPhone Duo.

Compose Multiplatform draws its own pixels on iOS, so Apple's automatic Duo behaviour doesn't reach it.
What does arrive correctly is the window size and the safe area. The work is therefore ordinary adaptive
layout plus a few inset rules, and most screens need checking rather than rewriting.

This skill is still changing, and its measured Duo numbers carry a date and a toolchain: treat them as a
starting point on newer versions.

## What it does

It works in this order, because a foundation mistake repeated across twenty screens is the expensive
failure.

1. **Audit.** A read-only script reports versions, iOS prerequisites, Android manifest locks, a screen
   table and the screens to open first. You get what works, what is broken, and which decisions are yours.
   It can stop here if you only want an assessment.
2. **Foundation.** One change every screen relies on, taking only what the audit showed is missing: one
   size-class authority, shell state that survives rotation, per-pane insets, split ratio, preview
   annotations and a ledger of screens.
3. **Screen loop.** One screen at a time: look at it on the device matrix, apply the recipe for its
   archetype or mark it `no change`, test any new logic, update the ledger. The ledger lets a later session
   continue.
4. **Release.** Duo store screenshots and requirements. Check the dates against Apple's current list.

Phones in portrait must render the same before and after, so the migration can ship in slices. Nothing
branches on the device model. Whether to go further with fold awareness is left to you as a product
decision.

It stages by explicit path and commits only if you ask. Your repo's `CLAUDE.md` wins on architecture,
naming, tests and commits.

## Use

Run `/cmp-adaptive-layout:cmp-adaptive-layout`, or ask for tablet support, landscape fixes, two-pane
layouts or Duo readiness. For a pure Android project use Google's `adaptive` skill; for pure SwiftUI or
UIKit, use Apple's guidance.

## Requires

Python 3 for the audit. Verifying on devices needs what you'd expect: Android tools, Xcode and the iOS
Simulator, and for Duo Xcode 27.1 or newer with its runtime. [Maestro](https://maestro.dev) is optional
and makes walking the screens much cheaper.
