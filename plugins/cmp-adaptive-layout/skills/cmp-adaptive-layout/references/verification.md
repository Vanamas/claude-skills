# Verification

## The matrix

Check each screen in these, in this order. The first three catch nearly everything and need no special device.

| # | Target | What it catches |
|---|---|---|
| 1 | Phone portrait (repo's usual device) | Regression. Must look unchanged |
| 2 | Phone landscape | Short height, sideways inset |
| 3 | Tablet (iPad, or Android tablet), the smallest and the largest the repo targets, both orientations | Stretched content, two-pane appearing and leaving on rotation, width caps |
| 4 | Duo open landscape, 951×669 | Camera column on the right, fold through content |
| 5 | Duo closed portrait, 466×678 | Sideways inset in a narrow window |
| 6 | Duo closed landscape, 678×466 | Tightest height, inset can sit on either side |
| 7 | Duo open portrait, 669×951 | Top inset, unusual orientation |
| 8 | Duo half fold | Controls across the crease, only if the owner chose fold work |
| 9 | Android with a landscape cutout | Same per-pane bug as Duo |

Also: dark mode once per screen, RTL once per archetype if the repo ships a right-to-left locale, the longest locale if the repo has one, and font scale 2.0 once per archetype on the smallest phone.

Once per form and once per list, change state and then rotate: fill a field, scroll, open the detail of a two-pane pair. All of it must still be there. State goes in two ways, and a clean audit rules out neither. An activity whose `configChanges` does not absorb the change is recreated, which loses plain `remember`; the `plain-remember-text` signal names the likely places. Any branch whose two sides hold the content, a bar and rail shell or a two-pane gate, rebuilds it with the manifest absorbing everything. iOS recreates nothing, so a pass there proves nothing about Android.

Do this on a device. A Compose test of a selection across a resize stayed green here while the device lost the selection, because the test did not cross the shell's branch. Once a device has shown the bug, write the test so it fails the same way.

## Android windows without another emulator

On your own emulator, not on a phone someone uses:

```bash
adb -s <serial> shell wm size 1600x2560 && adb -s <serial> shell wm density 320   # 800x1280 dp
adb -s <serial> shell wm size reset && adb -s <serial> shell wm density reset
adb -s <serial> shell cmd overlay enable com.android.internal.display.cutout.emulation.tall
adb -s <serial> shell cmd overlay disable com.android.internal.display.cutout.emulation.tall
adb -s <serial> shell cmd overlay enable-exclusive --category com.android.internal.systemui.navbar.threebutton
adb -s <serial> shell cmd overlay enable-exclusive --category com.android.internal.systemui.navbar.gestural
```

`wm size` applied while the app runs is also the live resize test, the cheapest way across a two-pane gate and a bar and rail branch. It stands in for a tablet's window, not for a tablet's camera or hardware. After a run, put these back along with font scale and `cmd uimode night`. In zsh, `A="adb -s x"; $A shell ...` does not split into words and the command silently fails, so use an array or write it out.

RTL, needing a fresh process each time (seen on an API 36 emulator, with `android:supportsRtl`). Either of these mirrored the app, rail included. Undo with `0` and with `--locales ""`:

```bash
adb -s <serial> shell settings put global debug.force_rtl 1 && adb -s <serial> shell setprop debug.force_rtl 1
adb -s <serial> shell cmd locale set-app-locales <package> --locales ar
adb -s <serial> shell am force-stop <package> && adb -s <serial> shell am start -W -n <package>/<activity>
```

A process already running stays as it was, and that looks like the setting having no effect. If the repo ships no right-to-left locale, RTL is not a target: skip it and say so.

The smallest phone matters more than the newest one. A 360x800 dp Android phone held sideways with Gboard open leaves about 30 dp above the keyboard, so a field cannot fully fit whatever the layout does. An iPhone 17 shows the same form whole.

## Previews

The owner gets a look at every window from the IDE, with no build and no device. `assets/AdaptivePreviews.kt` holds two annotations, for one stateless screen composable per screen:

- `@PreviewAdaptiveWindows`: phone, phone landscape, small phone landscape, tablet in both orientations, dark, font 200 %.
- `@PreviewDuoWindows`: the four flat Duo window sizes from `facts.md`, with `DuoPreviewFrame` around the content to mark the camera column and the fold.

The stock `@PreviewScreenSizes`, `@PreviewLightDark` and `@PreviewFontScale` are in `commonMain` of `ui-tooling-preview` (seen in CMP 1.13.0-beta01, check older versions). Use them where they fit. The own set exists because the stock sizes have no small phone in landscape, the window where things break, and no Duo.

Limits, so nobody trusts a preview too far:

- **There is no Duo device in Android Studio.** The sizes and the frame show geometry only.
- **Previews render on the host,** not with Compose on iOS. They do not show iOS insets, per-pane inset bugs, the keyboard, or scrolling. Insets cannot be faked, which is why the frame pads the content.
- **Compiling proves nothing about rendering.** `ui-tooling-preview` gives the annotations, `ui-tooling` gives the renderer, and a module with only the first compiles and then fails in the IDE with `ClassNotFoundException: androidx.compose.ui.tooling.ComposeViewAdapter`. That module's own runtime classpath needs it: `androidRuntimeClasspath(libs.compose.uiTooling)` with the KMP Android library plugin, `debugImplementation` with a plain Android module. Having it in the app module does not help a feature module. Check before you hand a preview over, and confirm it stays out of release:

  ```bash
  ./gradlew :<module>:dependencies --configuration androidRuntimeClasspath | grep ui-tooling-android
  ./gradlew :<app>:dependencies --configuration releaseRuntimeClasspath | grep ui-tooling-android
  ```

  The first must print a line and the second none. Sync the project in the IDE afterwards.
- **Open one preview in the IDE before you promise anything to the owner.** The set rendered in Android Studio on one KMP feature module once `ui-tooling` was in place (CMP 1.13.0-beta01, reported by the owner). Other module setups are unchecked.
- A screen with a ViewModel needs its stateless overload. Each annotated entry renders once, so do not put these on every component.
- The template passed compose-rules in detekt and ktlint on two repos. Set the package, and rename its private vals if the repo names constants differently.
- A private preview under the annotation can fail detekt's `UnusedPrivateMember`, because `ignoreAnnotated: Preview` matches the name on the function, not a meta-annotation. Adding `PreviewAdaptiveWindows` to that list is a repo-wide lint change, so tell the owner.

## Walking the app with Maestro

Maestro 2.3.0 drives Android and the iOS Simulator with one flow and reaches Compose `testTag`s by `id:`, on Android when the root sets `testTagsAsResourceId`. A flow that visits each screen and takes a screenshot is the cheapest way through the matrix, before and after. No taps by hand, and no debug entry point needed if the app can reach a demo state.

Start from `assets/maestro-tour.yaml` and run it on each device:

```bash
"<this skill's directory>"/scripts/tour.sh <flow.yaml> <out-dir> <adb serial or udid> LANDSCAPE_LEFT
```

It warns about a leftover font scale and a screenshot in the wrong orientation, turns iOS shots upright, and joins everything into `<out-dir>/sheet.png`. Keep one `<out-dir>` per device, and one before and one after a change. A tour of 14 screens took about 2 minutes, so run several in the background rather than in one shell call with a timeout.

Traps:

- **`setOrientation` rejects `${VARIABLE}`** with a syntax error. `tour.sh` fills the value into a copy of the flow for that reason.
- **Check the device first.** `adb shell settings get system font_scale`: a reused AVD kept 2.0 here, and the truncation it caused looked like a layout bug. Do not use `-read-only` emulators' old app data either: `pm clear` the app on your own emulator, then seed it.
- **Android orientation does not stay.** Maestro puts the device back in portrait across runs and across `launchApp`, whatever `user_rotation` says. Put `setOrientation: LANDSCAPE_LEFT` after every `launchApp`, and check each screenshot's dimensions.
- **iOS screenshots come back unrotated.** Rotate them by the device's orientation before you look. The simulator can also be upside down.
- **`scrollUntilVisible` stops at the first visible pixel,** which can leave the element under the gesture bar so the tap lands elsewhere. Add `centerElement: true` when you tap it next. On a last row, which cannot centre, it failed once and passed later, and on iOS it sometimes never settles: use a plain scroll or a `swipe`.
- **A flow that passes in portrait can fail in landscape for two different reasons.** A wait on something now below the fold is a flow problem: wait on a tag near the top. A tap on a button under the keyboard is a finding: look at it before you edit the flow.
- **Screenshots taken right after a tap catch the previous screen.** Wait first. `waitForAnimationToEnd` is not enough after a navigation; an `extendedWaitUntil` on a tag of the next screen is.
- **`hideKeyboard` did not close the iOS keyboard.** Start from a fresh launch rather than rely on it.

## Duo Simulator

Maestro's `setOrientation: LANDSCAPE_LEFT` turned the closed Duo to closed landscape, with no Device Hub. Seen once, on Settings and a running app. Open and half-fold poses still need Device Hub. In that pose Maestro's screenshot was the outer display.

```bash
"<this skill's directory>"/scripts/duo-sim.sh setup          # finds or creates the simulator, prints the udid
"<this skill's directory>"/scripts/duo-sim.sh shot <udid> <dir>
```

Traps, each of which cost real time:

- **The generic iOS 27.2 runtime refuses Duo** ("Incompatible device", `unsupportedDeviceTypes`). It runs on the dedicated `iOS-27-2-iPhone19-4` runtime or on `iOS-27-1`. `xcodebuild -downloadPlatform iOS -architectureVariant arm64` may fetch both 27.2 images, about 8 GB each. Check disk space first and do not fetch 27.1 unless it is missing.
- **`simctl io <udid> screenshot` without `--display` fails** with "Invalid argument". Use `--display=primary` (outer, 1398×2034) and `--display=primary-1` (inner, 2007×2853).
- **Poses cannot be set from a script with public tools.** They are set in the Device Hub GUI (`/Applications/Xcode.app/Contents/Applications/DeviceHub.app`). Ask a person: name the exact pose, wait, confirm with the probe. Appium reaches them through private XPC (`@appium/coresim` 1.14+, driver 12.17+); that is external code using a private API, so it needs the owner's explicit consent.
- **Trust `simctl` screenshots and the probe, not the Device Hub window.** Its preview can stay black or show a spinner while the simulator is rendering correctly. People will report this as broken. Check before believing it, and do not power displays off to "reset" them.
- **Launching by hand kills the watched process.** Tell the person not to tap the icon while `duo-watch.sh` runs.
- **Open portrait may appear upside down.** That is the device (orient=2), not a bug in the app.
- **`simctl launch --stdout=` did not create the file.** Use `--console-pty` with a shell redirect.
- **Other screenshot tools** do not let you pick the display. For a specific one use `simctl`.

## Building for it

- Build the same way you would for release, so the SDK behaviour matches.
- Kotlin/Native under a sandboxed shell fails; run the build unsandboxed.
- A CocoaPods KMP project needs `pod install` before the first build and again after a real build, otherwise resources are missing at launch.
- Use an isolated `-derivedDataPath` so you do not disturb other work, and delete it after.

## Probe

Only when a value is in doubt or a new toolchain appears:

1. Copy `assets/AdaptiveProbe.kt` into a common source set and put `AdaptiveProbe()` next to the root composable. Fix the package and the size-class import.
2. Copy `assets/AdaptiveProbeNative.swift` into the iOS app and call `AdaptiveProbeNative.attach(to: vc)` where the Compose controller is created.
3. Run `scripts/duo-watch.sh <udid> <bundle-id> <outdir> <seconds> [launch args]` and ask a person to go through the poses. Each pose gives a log line and two screenshots.
4. **Remove all of it** and confirm with `git status`. The probe prints to stderr and has no place in a commit.

## Direct entry to a screen

Without a way to open a screen by argument, each check means walking the app. If the repo has none, propose a debug-only launch argument, kept out of release builds.
