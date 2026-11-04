# Options

Checked 2026-11. These change quickly, so check versions before you rely on the details.

| Option | Good for | Limits |
|---|---|---|
| Own size class from `BoxWithConstraints` | Any project. No dependency, trivially testable | You maintain small helpers |
| `material3-adaptive` (`currentWindowAdaptiveInfo`, `ListDetailPaneScaffold`, `NavigationSuiteScaffold`) | Projects already on Material 3 that want stock behaviour | Posture is default outside Android. Scaffolds still need the per-pane inset check. Alpha or beta in some versions |
| Navigation 3 `Scene` with a custom strategy | Precise control over pairing and back behaviour | More code. Needs a metadata convention |
| `MediaQuery` (`@ExperimentalMediaQueryApi`) | Reading pointer, keyboard and size in one place | Experimental. iOS `windowPosture` is empty. Do not use for the fold |
| `Grid` / `FlexBox` | Reflowing dashboards | Seen in 1.13-beta sources. Confirm in the repo's version |
| NavBarz (`dev.parez.navbarz:navbarz`, Apache-2.0, 0.1.0) | **Apps with tabs** that want a real iOS tab bar | Early, very small user base. Details below |

## NavBarz in more detail

`AdaptiveNavigationScaffold` gives a bar below 600 dp, a rail from 600, a permanent drawer from 1200, and no rail or drawer below 480 height.

iOS tiers:

- `IosChrome.ComposeGlass` and `IosChrome.NativeTabBar` (default) do **not** move on Duo.
- `navBarzTabBarController` uses a real `UITabBarController`, so it moves to the side on Duo and iPad like any native app. It replaces the root view controller, each tab becomes a separate Compose composition, and shared state must live outside composition. The side strip arrives as a horizontal inset, read with `WindowInsets.safeDrawing.asPaddingValues()`.

It does nothing for a stack-and-drawer app with no tabs. Adopting the top tier is an architecture change, so it is the owner's decision.

## Related skills

- `adaptive` (Google): Android-only recipes for MediaQuery, Nav3 scenes, Grid. Good recipes, but its APIs must be checked against CMP.
- `edge-to-edge` (Google): Android inset troubleshooting.
- `navigation-3`: Nav3 setup and list-detail.
- Apple's `app-resizability`: authoritative for UIKit and SwiftUI. Read its `safe-area` and `idiom-task` references for the Swift shell. Exported with `xcrun mcpbridge run-agent skills export --output-dir <dir>`.
