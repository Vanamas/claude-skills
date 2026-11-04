# iPhone Duo: facts and measurements

Measured 2026-11-04 on Simulator runtime `iOS-27-2-iPhone19-4` (24B91016s), built with the iOS 27.2 SDK, Compose Multiplatform 1.12.0, Kotlin 2.3.20. A newer toolchain may differ.

## Dates and identifiers

- On sale 2026-10-23. Model `iPhone19,4`. Simulator device type `com.apple.CoreSimulator.SimDeviceType.iPhone-Duo`.
- Xcode 27.1 or newer is needed.
- App Store submissions need Duo screenshots from April 2027.

## What the app sees, by SDK (Apple)

| Built with | Behaviour on the inner display |
|---|---|
| iOS 26 SDK or older | No adaptation |
| iOS 27.0 SDK | Fills most of the inner display, stays clear of the status bar |
| iOS 27.1 SDK or newer | Edge to edge; UIKit bars arrange vertically |

Apple's rules that apply on Duo:

- Layout comes from size classes or window size, not orientation or idiom.
- The inner display ignores declared orientations. We saw upside-down portrait on an app that does not declare it.
- `UIRequiresFullScreen` does not prevent the resize.
- `UIScreen.main` is not a layout source.
- Safe areas are asymmetric.
- A launch screen is required (ITMS-90870) and the UIScene lifecycle is expected.

## Measured values

Points. Native values read from UIKit, Compose values read from `WindowInsets`. idiom = phone and scale = 3.0 in all poses.

| Pose | Window | UIKit h/v | Compose width/height class | Native safe area | Occlusion (x,y w×h) | Division |
|---|---|---|---|---|---|---|
| Closed portrait | 466×678 | compact/regular | Compact/Medium | R84 B34 | camera 399,29 37×37; column 382,0 84×174 | none |
| Closed landscape | 678×466 | compact/compact | Medium/Compact | R84 or L84 by side, B34 | 611,399 37×37; 594,384 84×82 | none |
| Open landscape | 951×669 | regular/regular | Expanded/Medium | R84 B34 | FaceTime 677,21 58×37 inactive; column 867,0 84×124 | 455,0 40×669 inactive, margins 20 |
| Open portrait | 669×951 | regular/regular | Medium/Expanded | T82 B34 | 611,677 37×58; 525,0 144×82 | 0,455 669×40 inactive |
| Half fold (book, 128°) | 951×669 | regular/regular | Expanded/Medium | R84 B34 | as open landscape | 455,0 40×669 **active** |

Compose size classes assume the common 600/840 and 480/900 breakpoints.

Compose inset readings, open landscape: `systemBars` L0 T16 R84 B34, `statusBars` T16, `navigationBars` B34, `displayCutout` R84, `safeDrawing` L0 T16 R84 B34.

## What this means for Compose

- Safe area and window size update correctly at every pose change. Back stack and state survive. Mid-transition values such as 930×689 appear briefly, so never cache them.
- `WindowInsets.systemBars` has all four sides on iOS. `navigationBars` is the bottom only, `statusBars` the top only, so they miss the 84 pt sideways inset. `displayCutout` has one side, chosen by orientation.
- Compose reports T16 where native reports T0 because it uses a corner-adapted safe area.
- The camera column occupies only part of its side. The whole side is inset, which is the safe answer and the one Scaffold takes.

## APIs that exist and what reaches Compose

- iOS 27.1 UIKit: `view.reservedRegions(kind: .division | .occlusion, options: .includeInactive)` with `frame`, `margins`, `isActive`, `kind`. `UIHingeInteraction` with `status` and `angle` in radians. Hinge status seen: 1 closed, 3 flat open, 2 half fold.
- Kotlin/Native 2.3.20 UIKit bindings have neither `UIViewReservedRegion` nor `UIHingeInteraction`, so reaching them needs a Swift bridge.
- The division is centred on the window (division centre 475, window centre 475.5). A plain 50/50 split therefore lands on it with no API, checked by pixels in the flat pose. An API is needed only to know the fold is half closed, or to move a control off it.
- Compose: `calculatePosture()` in material3-adaptive 1.3.0 returns the default posture outside Android, and iOS `windowPosture` is empty (checked in 1.13.0-beta01 sources). **No Compose API reports the Duo fold today.**

## Behaviour checked by using it

- Share sheet with a phone idiom and regular size classes: presents centered and does not crash when `sourceView` is left unset (`UIActivityViewController`, open landscape). Idiom-gated `popoverPresentationController` setup is therefore not a Duo crash. Other popover presentations are not checked.

## Seen on other toolchains

- Compose Multiplatform 1.13.0-beta01, Kotlin 2.4.21, closed portrait: a rail-and-bar app rendered clear of the camera column with no change. Pixels only, the values above were not re-measured.

## Not verified

- A real device. Everything above is the Simulator.
- Layouts under a half fold other than the book pose.
- Whether `FlexBox` and `Grid` are usable in CMP 1.12 (seen in 1.13-beta sources only).

## Sources

- Apple: developer.apple.com/iphone-duo/prepare, tech talks 111461, 111463, 111466.
- Apple skill: `xcrun mcpbridge run-agent skills export --output-dir <dir>`, then `app-resizability`.
- Compose Multiplatform sources: `WindowInsetsManager.ios.kt`, `IosUiMediaScope`.
- NavBarz: github.com/jipariz/NavBarz, `docs/ios.md`.
