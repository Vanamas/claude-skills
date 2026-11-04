#!/usr/bin/env python3
"""Read-only adaptive-layout audit of a Compose Multiplatform repo.

Prints Markdown to stdout; never writes into the repo unless --write-ledger is given.
Everything here is a lexical hint. A hit is a place to look at, not a verdict.

Usage: audit.py [REPO] [--write-ledger docs/adaptive-ledger.md]
"""
import argparse
import contextlib
import io
import os
import plistlib
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

SKIP_DIRS = {"build", ".gradle", ".git", "Pods", ".claude", "node_modules", "DerivedData",
             ".idea", ".kotlin", "generated", "fastlane", "supabase"}
TEST_PARTS = ("commonTest", "androidTest", "androidTestMock", "iosTest", "jvmTest", "androidUnitTest",
              "androidHostTest", "test")

# (id, what it means, regex, which sources: kt / swift / both)
SIGNALS = [
    ("idiom", "Device idiom decides behaviour. On iPhone Duo the idiom stays phone while size classes "
              "are regular, so an idiom branch used for layout picks the wrong side.",
     r"userInterfaceIdiom|UIUserInterfaceIdiomPad", "both"),
    ("uiscreen", "UIScreen as layout source. It reports the wrong size in a resized scene; Apple rejects it "
                 "as an input for layout on Duo.",
     r"UIScreen\.(main|mainScreen)", "both"),
    ("orientation", "Orientation as a layout input. The Duo inner display ignores supported orientations; "
                    "use the window size.",
     r"interfaceOrientation|statusBarOrientation|UIDeviceOrientation|UIDevice\.current\.orientation|"
     r"LocalConfiguration\.current\.orientation|ORIENTATION_LANDSCAPE|ORIENTATION_PORTRAIT|"
     r"maxWidth\s*>\s*maxHeight|maxHeight\s*>\s*maxWidth|isLandscape", "both"),
    ("screen-size", "Display size instead of window size.",
     r"screenWidthDp|screenHeightDp|LocalWindowInfo\.current\.containerSize|displayMetrics", "kt"),
    ("raw-threshold", "Width or height threshold outside the size-class authority.",
     r"(maxWidth|maxHeight|screenWidth|screenHeight|widthDp|heightDp|\bwidth\b|\bheight\b)\s*(<=|>=|<|>)\s*\d+(\.\d+)?\.dp",
     "kt"),
    ("named-threshold", "Layout gate on a named constant. Check what it reads: below a header or beside a rail, "
                        "maxWidth and maxHeight are not the window's.",
     r"\b(maxWidth|maxHeight)\s*(<=|>=|<|>)\s*[A-Za-z]", "kt"),
    ("fixed-pane", "Pane with a fixed width. The other pane takes what is left, however little that is.",
     r"\.(width|requiredWidth)\([^)]*[Pp]ane", "kt"),
    ("bars-padding", "Single-side bar padding. navigationBars/statusBars do not contain the sideways camera "
                     "inset, so a Scaffold-free surface runs under it.",
     r"navigationBarsPadding|statusBarsPadding|WindowInsets\.(navigationBars|statusBars)\b", "kt"),
    ("consume-insets", "Inset consumption. Fine, but a place where a pane can consume the wrong side.",
     r"consumeWindowInsets|contentWindowInsets", "kt"),
    ("two-pane", "Hand-rolled or library two-pane layout: check the per-pane inset rule.",
     r"class \w*ListDetail\w*|ListDetailPaneScaffold\(|SupportingPaneScaffold\(|allowTwoPanes\(|\b(val|var) (twoPane|isTwoPane|showTwoPanes?)\b", "kt"),
    ("nav-chrome", "Navigation chrome: decides whether a tab or rail recipe applies at all.",
     r"\bNavigationBar\(|NavigationRail\(|NavigationSuiteScaffold|PermanentNavigationDrawer|"
     r"ModalNavigationDrawer|AdaptiveNavigationScaffold|navBarzTabBarController|UITabBarController|\bTabView\b",
     "both"),
    ("fixed-grid", "Fixed column count: a mechanical candidate for a size-class-driven count.",
     r"GridCells\.Fixed|StaggeredGridCells\.Fixed", "kt"),
    ("dialog-surface", "Custom dialog or popup has its own inset story and bypasses the Scaffold.",
     r"(?<![A-Za-z])Dialog\(|Popup\(|DialogProperties\(", "kt"),
    ("fold-api", "Fold or posture API. On iOS these stay empty; see references/facts.md.",
     r"windowPosture|calculatePosture|FoldingFeature|reservedRegions|UIHingeInteraction", "both"),
    ("plain-remember-text", "Text state in plain remember. It is lost when an Android activity is recreated, so "
                            "check configChanges above, then rotate with the field filled in.",
     r"by remember\s*\{\s*mutableStateOf\(\s*\"", "kt"),
]

APP_BAR_CALL = re.compile(r"(?<![A-Za-z])(Center\w*|Medium\w*|Large\w*)?TopAppBar\(")
OWN_BAR = re.compile(r"\bfun\s+(\w*(?:TopBar|AppBar))\s*\(")
CALL = re.compile(r"(?<![.\w])([A-Z]\w+)\s*[({]")
FOLLOW_DEPTH = 2
MAX_SAME_NAME = 2

SCREEN_FEATURES = {
    "scaffold": r"\bScaffold\s*[({]",
    "ime": r"imePadding|imeNestedScroll|WindowInsets\.ime\b",
    "sizeClass": r"WindowSizeClass|windowSizeClass|currentWindowAdaptiveInfo|calculateWindowSizeClass|mediaQuery",
    "widthCap": r"widthIn\(|maxWidth\s*-|\.width\(\s*min\(",
    "textField": r"TextField\(",
    "lazyList": r"LazyColumn\(|LazyRow\(",
    "lazyGrid": r"LazyVerticalGrid\(|LazyHorizontalGrid\(|LazyVerticalStaggeredGrid\(",
    "canvas": r"\bCanvas\(|drawBehind|pointerInput\(",
    "pager": r"HorizontalPager\(|VerticalPager\(",
    "scrollable": r"verticalScroll\(",
    "fab": r"FloatingActionButton\(",
    "contentPadding": r"contentPadding\s*=",
    "twoPane": r"ListDetail|TwoPane|twoPane|DetailPane\(",
}


def iter_sources(root, suffixes):
    stack = [root]
    while stack:
        current = stack.pop()
        try:
            children = sorted(current.iterdir())
        except OSError:
            continue
        for child in children:
            if child.is_dir():
                if child.name not in SKIP_DIRS:
                    stack.append(child)
            elif child.suffix in suffixes:
                yield child


def is_test(path):
    return any(part in TEST_PARTS for part in path.parts)


def read(path):
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def versions(root):
    wanted = re.compile(r"^\s*([\w.-]*(compose|kotlin|material3|navigation|nav3|adaptive|navbarz)[\w.-]*)\s*=\s*\"([^\"]+)\"",
                        re.I)
    found = {}
    for toml in root.glob("**/libs.versions.toml"):
        if any(part in SKIP_DIRS for part in toml.relative_to(root).parts):
            continue
        for line in read(toml).splitlines():
            match = wanted.match(line)
            if match:
                found[match.group(1)] = match.group(3)
    return found


def ios_checks(root):
    """Prerequisites Apple states for a resizable app, read from plists and the Xcode project."""
    rows = []
    pbx = [p for p in root.glob("**/*.xcodeproj/project.pbxproj")
           if not any(part in SKIP_DIRS for part in p.relative_to(root).parts)]
    plists = [p for p in root.glob("**/Info.plist")
              if not any(part in SKIP_DIRS for part in p.relative_to(root).parts) and "Test" not in p.parent.name]
    if not pbx and not plists:
        return None
    pbx_text = "\n".join(read(p) for p in pbx)
    merged = {}
    for plist in plists:
        try:
            merged.update(plistlib.loads(plist.read_bytes()))
        except Exception:
            rows.append(("Info.plist parse", "CHECK BY HAND", str(plist.relative_to(root))))

    has_launch = ("UILaunchScreen" in merged or "UILaunchStoryboardName" in merged
                  or re.search(r"INFOPLIST_KEY_UILaunch(Screen|StoryboardName)", pbx_text) is not None)
    rows.append(("Launch screen (ITMS-90870 otherwise)", "ok" if has_launch else "MISSING", ""))

    full_screen = merged.get("UIRequiresFullScreen") or "UIRequiresFullScreen = YES" in pbx_text
    rows.append(("UIRequiresFullScreen", "SET: does not stop Duo resize, do not delete without asking"
                 if full_screen else "absent (good)", ""))

    families = set(re.findall(r"TARGETED_DEVICE_FAMILY = \"?([\d,]+)\"?", pbx_text))
    iphone_only = bool(families) and not any("2" in family for family in families)
    rows.append(("Device family", "iPhone only: ask whether iPad is wanted; Duo resizes regardless"
                 if iphone_only else ", ".join(sorted(families)) or "?", ""))
    ipad = merged.get("UISupportedInterfaceOrientations~ipad")
    if ipad is None:
        match = re.search(r"INFOPLIST_KEY_UISupportedInterfaceOrientations_iPad\s*=\s*\"([^\"]+)\"", pbx_text)
        ipad = match.group(1).split() if match else None
    if iphone_only:
        pass
    elif ipad is None:
        rows.append(("iPad orientations", "NOT FOUND: check by hand", ""))
    else:
        rows.append(("iPad orientations", "ok (4)" if len(ipad) == 4 else f"ONLY {len(ipad)}: needs all 4", ""))
    iphone = merged.get("UISupportedInterfaceOrientations")
    if iphone is not None and len(iphone) == 1:
        rows.append(("iPhone orientations", "portrait only: the Duo inner display ignores this; landscape is the owner's call", ""))

    swift = list(iter_sources(root, {".swift"}))
    swift_text = "\n".join(read(p) for p in swift)
    scene_based = ("UIApplicationSceneManifest" in merged or "WindowGroup" in swift_text
                   or "UIWindowSceneDelegate" in swift_text)
    rows.append(("UIScene lifecycle", "ok" if scene_based else "NOT FOUND: AppDelegate-only window is required to move",
                 ""))
    targets = sorted(set(re.findall(r"IPHONEOS_DEPLOYMENT_TARGET = ([\d.]+)", pbx_text)))
    rows.append(("Deployment target", ", ".join(targets) or "?", ""))
    return rows


def manifest_checks(root):
    rows = []
    for manifest in root.glob("**/src/*/AndroidManifest.xml"):
        rel = manifest.relative_to(root)
        if any(part in SKIP_DIRS for part in rel.parts) or is_test(rel):
            continue
        text = read(manifest)
        # Per element, because a lock on a TV activity says nothing about the phone one.
        for element in re.finditer(r"<(activity|application)\b[^>]*>", text):
            name = re.search(r'android:name="([^"]+)"', element.group(0))
            owner = name.group(1) if name else element.group(1)
            for label, pattern in (("screenOrientation", r'android:screenOrientation="(\w+)"'),
                                   ("resizeableActivity", r'android:resizeableActivity="(\w+)"'),
                                   ("configChanges", r'android:configChanges="([^"]+)"')):
                for value in re.findall(pattern, element.group(0)):
                    rows.append((label, f"{value} on {owner}", str(rel)))
    return rows


def archetype(features):
    """A first guess only. It cannot see list-detail pairs; the agent confirms after reading the screen."""
    if features["canvas"]:
        return "canvas"
    if features["twoPane"]:
        return "list-detail"
    if features["pager"]:
        return "pager"
    # A list with a text field in a dialog is still a list, so containers win over fields.
    if features["lazyGrid"]:
        return "grid"
    if features["lazyList"]:
        return "list"
    if features["textField"]:
        return "form"
    if features["scrollable"]:
        return "reading"
    return "other"


def composables(root):
    """Name of each project composable to its source, cut at the closing brace in the first column."""
    declared = defaultdict(list)
    for path in iter_sources(root, {".kt"}):
        if is_test(path.relative_to(root)):
            continue
        text = read(path)
        if "@Composable" not in text:
            continue
        for match in re.finditer(r"^(?:[a-z]+ )*fun\s+(?:\w+\.)?([A-Z]\w+)\s*\(", text, re.M):
            if match.group(1).endswith("Preview") or match.group(1).startswith("Preview"):
                continue
            end = text.find("\n}", match.end())
            declared[match.group(1)].append(text[match.start():end if end >= 0 else len(text)])
    return declared


def called(text, declared):
    """Project composables a screen reaches within FOLLOW_DEPTH calls, name to text of its declaring files."""
    seen, reached, frontier = set(), {}, [text]
    for _ in range(FOLLOW_DEPTH):
        following = []
        for current in frontier:
            for name in sorted(set(CALL.findall(current)) - seen):
                seen.add(name)
                # A name declared all over, such as a private Content, cannot be resolved by name alone.
                if 0 < len(declared.get(name, [])) <= MAX_SAME_NAME:
                    reached[name] = "\n".join(declared[name])
                    following += declared[name]
        frontier = following
    return reached


def scrolls_via(reached):
    """Called composables that scroll. Only a hint: one that wraps the screen fixes it, one row of it does not."""
    rx = "|".join((SCREEN_FEATURES["scrollable"], SCREEN_FEATURES["lazyList"], SCREEN_FEATURES["lazyGrid"]))
    names = [name for name, text in reached.items() if re.search(rx, text)]
    return sorted(names, key=lambda name: not re.search(r"Scaffold|Content|Layout|Body|Form", name))


def screens(root):
    declared = composables(root)
    rows = []
    for path in iter_sources(root, {".kt"}):
        rel = path.relative_to(root)
        if is_test(rel) or not path.stem.endswith("Screen") or "Main" not in str(rel):
            continue
        text = read(path)
        if "@Composable" not in text:
            continue
        rows.append((path.stem, rel, text))
    out = []
    for stem, rel, text in sorted(rows, key=lambda row: str(row[1])):
        features = {key: bool(re.search(rx, text)) for key, rx in SCREEN_FEATURES.items()}
        reached = called(text, declared)
        features["via"] = scrolls_via(reached)
        guess = archetype(features)
        if guess == "other" and reached:
            # Content in another file. A canvas somewhere below does not make the screen one.
            whole = "\n".join(reached.values())
            below = {key: bool(re.search(rx, whole)) for key, rx in SCREEN_FEATURES.items()}
            guess = archetype({**below, "canvas": False, "twoPane": False, "pager": False})
        features["guess"] = guess
        out.append((stem, rel, len(text.splitlines()), features))
    return out


def call_arguments(text, open_paren):
    """Text of a call's arguments, from the index of its opening parenthesis. Strings are not parsed."""
    depth = 0
    for index in range(open_paren, len(text)):
        if text[index] == "(":
            depth += 1
        elif text[index] == ")":
            depth -= 1
            if depth == 0:
                return text[open_paren:index]
    return text[open_paren:]


def app_bars(sources, root):
    """Each top app bar call, and whether it has anything a low window would lose by dropping it."""
    bars, own = [], []
    for path in sources:
        text = read(path)
        rel = path.relative_to(root)
        for match in APP_BAR_CALL.finditer(text):
            line = text.count("\n", 0, match.start()) + 1
            if text[text.rfind("\n", 0, match.start()) + 1:match.start()].strip().startswith(("//", "*")):
                continue
            arguments = call_arguments(text, match.end() - 1)
            bars.append((rel, line, bool(re.search(r"\bactions\s*=", arguments)),
                         bool(re.search(r"\bnavigationIcon\s*=", arguments)),
                         bool(re.search(r"\bscrollBehavior\s*=", arguments))))
        own += [(rel, name) for name in OWN_BAR.findall(text)]
    return bars, own


def other_targets(root):
    """Targets where pointer, keyboard or D-pad input matter. A jvm() target alone often only runs tests."""
    builds = [p for p in root.glob("**/build.gradle.kts")
              if not any(part in SKIP_DIRS for part in p.relative_to(root).parts)]
    text = "\n".join(read(p) for p in builds)
    manifests = "\n".join(read(p) for p in root.glob("**/src/*/AndroidManifest.xml")
                          if not any(part in SKIP_DIRS for part in p.relative_to(root).parts))
    found = []
    if re.search(r"\bwasmJs\s*[({]|\bjs\s*\(?\s*(IR)?\s*\)?\s*\{", text):
        found.append("web")
    if "nativeDistributions" in text:
        found.append("desktop")
    if "LEANBACK_LAUNCHER" in manifests:
        found.append("Android TV")
    return found


def navigation_pairs(root):
    pairs = set()
    for path in iter_sources(root, {".kt"}):
        rel = path.relative_to(root)
        if is_test(rel):
            continue
        if re.search(r"\bfun\s+\w*(TwoPane|ListDetail)\w*\s*\(|\b(listPane|detailPane)\(|\bListDetailPaneScaffold\(",
                     read(path)):
            pairs.add(str(rel))
    return sorted(pairs)


def shell_branches(sources, root):
    """Hand-written bar and rail in one file: two call sites, so crossing them rebuilds what is below."""
    found = []
    for path in sources:
        text = read(path)
        if (re.search(r"(?<![A-Za-z])NavigationRail\(", text) and re.search(r"(?<![A-Za-z])NavigationBar\(", text)
                and len(re.findall(r"\bScaffold\s*\(", text)) >= 2):
            found.append((path.relative_to(root), "movableContentOf" in text))
    return found


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", nargs="?", default=".")
    parser.add_argument("--write-ledger", metavar="PATH", help="create a ledger; refuses to overwrite")
    parser.add_argument("--hits", type=int, default=12, help="hits listed per signal")
    args = parser.parse_args()
    root = Path(args.repo).resolve()
    if args.write_ledger:
        with contextlib.redirect_stdout(io.StringIO()):
            return report(root, args)
    return report(root, args)


def ledger_path_problem(root, target):
    if not target.resolve().is_relative_to(root):
        return "path is outside the repo"
    path = target
    while path != root and path != path.parent:
        if path.is_symlink():
            return "path goes through a symlink"
        path = path.parent
    return None


def table_cell(text):
    return re.sub(r"[\r\n|]+", " ", text)


def report(root, args):
    print(f"# Adaptive audit: {root.name}\n")

    vs = versions(root)
    print("## Versions\n")
    if vs:
        for key in sorted(vs):
            print(f"- `{key}` = {vs[key]}")
    else:
        print("- no libs.versions.toml found: read the build files by hand")
    print()

    rows = ios_checks(root)
    print("## iOS prerequisites\n")
    if rows is None:
        print("- no Xcode project or Info.plist: Android or JVM only, skip the Duo parts of the skill")
    else:
        for name, value, where in rows:
            print(f"- {name}: **{value}**{f' ({where})' if where else ''}")
    print()

    rows = manifest_checks(root)
    print("## Android manifest\n")
    print("\n".join(f"- `{a}` = {b} in {c}" for a, b, c in rows) or "- no orientation, resizeable or configChanges entries")
    print()

    # The preview template's own window checks are not the app's.
    kt = [p for p in iter_sources(root, {".kt"}) if not is_test(p.relative_to(root)) and p.name != "AdaptivePreviews.kt"]
    swift = [p for p in iter_sources(root, {".swift"}) if not is_test(p.relative_to(root))]
    targets = other_targets(root)
    print("## Targets beyond touch\n")
    print(f"- {', '.join(targets)}: pointer, keyboard or D-pad input apply, see the recipe in references/recipes.md"
          if targets else "- none found: phones and tablets only, check by hand if that looks wrong")
    print()

    print("## Signals\n")
    print("Lexical hits in production code. Read each one before believing it.\n")
    for key, meaning, pattern, scope in SIGNALS:
        rx = re.compile(pattern)
        sources = {"kt": kt, "swift": swift, "both": kt + swift}[scope]
        hits = []
        for path in sources:
            for number, line in enumerate(read(path).splitlines(), 1):
                stripped = line.strip()
                if stripped.startswith(("//", "*", "/*", "import ")):
                    continue
                if rx.search(line):
                    hits.append((path.relative_to(root), number, stripped[:110]))
        print(f"### {key}: {len(hits)}\n\n{meaning}\n")
        for rel, number, text in hits[:args.hits]:
            print(f"- `{rel}:{number}` {text}")
        if len(hits) > args.hits:
            by_file = Counter(str(rel) for rel, _, _ in hits[args.hits:])
            print(f"- ... {len(hits) - args.hits} more in {len(by_file)} files")
        print()

    pairs = navigation_pairs(root)
    found = screens(root)
    print("## Screens\n")
    print("Blank Scaffold: the screen needs its own insets, or sits inside a parent Scaffold. Text field "
          "with neither scroll nor ime: the keyboard covers it in a short window. Scrolls `via`: only something "
          "it calls scrolls.\n")
    print("| Screen | Lines | First guess | Scaffold | Size class | Width cap | Text field | Scrolls | Ime | File |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    for stem, rel, lines, features in found:
        print(f"| {stem} | {lines} | {features['guess']} | {'y' if features['scaffold'] else ''} | "
              f"{'y' if features['sizeClass'] else ''} | {'y' if features['widthCap'] else ''} | "
              f"{'y' if features['textField'] else ''} | "
              f"{'y' if features['scrollable'] or features['lazyList'] or features['lazyGrid'] else 'via' if features['via'] else ''} | "
              f"{'y' if features['ime'] else ''} | `{rel}` |")
    print(f"\n{len(found)} screens. Two-pane declarations live in: {', '.join(f'`{p}`' for p in pairs) or 'none'}\n")

    shells = shell_branches(kt, root)
    print("## Shell\n")
    if shells:
        for rel, movable in shells:
            print(f"- `{rel}`: bar and rail are separate branches, "
                  + ("and it uses movableContentOf. Check that the content goes through it."
                     if movable else "with no movableContentOf. Crossing them rebuilds everything below, so scroll "
                     "and selection are lost on rotation even when the manifest absorbs the change. Foundation fix."))
    else:
        print("- no hand-written bar and rail branch found")
    print()

    print("## Open these first\n")
    print("A starting list, not the defect list: on one app it named every real defect, on another none. Walk the "
          "app on a low window and a tablet too. Where a called composable scrolls it is named: if it wraps the whole "
          "screen, that screen is fine, so read it before you count a bug.\n")
    fixed = [f"`{path.relative_to(root)}:{number}`" for path in kt
             for number, line in enumerate(read(path).splitlines(), 1)
             if re.search(dict((signal[0], signal[2]) for signal in SIGNALS)["fixed-pane"], line)]
    print(f"- Pane with a fixed width, so the other can end up too narrow: {', '.join(fixed) or 'none'}")
    for title, hit in (
        ("Text field with neither scroll nor ime: the keyboard covers it",
         lambda f: f["textField"] and not (f["scrollable"] or f["lazyList"] or f["ime"])),
        ("Nothing scrolls: what does not fit is unreachable",
         lambda f: not (f["textField"] or f["scrollable"] or f["lazyList"] or f["lazyGrid"] or f["canvas"]
                        or f["pager"])),
        ("FAB over a list with no contentPadding: it covers the end of the last row",
         lambda f: f["fab"] and (f["lazyList"] or f["lazyGrid"]) and not f["contentPadding"]),
    ):
        names = [stem + (f" (scrolls via {', '.join(features['via'][:3])})" if features["via"] else "")
                 for stem, _, _, features in found if hit(features)]
        print(f"- {title}: {', '.join(names) or 'none'}")
    print()

    bars, own_bars = app_bars(kt, root)
    print("## Top bars in a low window\n")
    print("See \"Chrome in a low window\" in references/recipes.md. What to do is the owner's decision.\n")
    print(f"- {len(bars)} top app bars in {len({rel for rel, *_ in bars})} files, "
          f"{sum(1 for bar in bars if bar[4])} with a scrollBehavior")
    title_only = [f"`{rel}:{line}`" for rel, line, actions, back, scroll in bars if not (actions or back or scroll)]
    print(f"- Title only, so nothing is lost if a tab root drops it: {', '.join(title_only) or 'none'}")
    if own_bars:
        print(f"- Own bar composables, not counted above, read by hand: "
              f"{', '.join(sorted({name for _, name in own_bars}))}")
    print()

    previews = [p for p in kt if "@Preview" in read(p)]
    multi = [p.name for p in kt if re.search(r"@(PreviewScreenSizes|PreviewAdaptiveWindows)\b", read(p))]
    print("## Previews\n")
    print(f"- {len(previews)} files with `@Preview`. Using window-size previews: {', '.join(sorted(set(multi))) or 'none'}")
    print()

    if args.write_ledger:
        target = root / args.write_ledger
        problem = ledger_path_problem(root, target)
        if problem:
            print(f"ledger not written: {problem}: {target}", file=sys.stderr)
            return 1
        if target.exists():
            print(f"ledger exists, left untouched: {target}", file=sys.stderr)
            return 1
        template = Path(__file__).resolve().parent.parent / "assets" / "ledger-template.md"
        table = "\n".join(
            f"| {table_cell(stem)} | {features['guess']} | todo | | |"
            for stem, _, _, features in found
        )
        target.parent.mkdir(parents=True, exist_ok=True)
        content = template.read_text(encoding="utf-8").replace("{{SCREENS}}", table)
        # O_EXCL and O_NOFOLLOW: a repo under audit must not redirect this write through a symlink.
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW
        try:
            descriptor = os.open(target, flags, 0o644)
        except OSError as error:
            print(f"ledger not written: {error}", file=sys.stderr)
            return 1
        with os.fdopen(descriptor, "w", encoding="utf-8") as ledger:
            ledger.write(content)
        print(f"ledger written: {target}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
