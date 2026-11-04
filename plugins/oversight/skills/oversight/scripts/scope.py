"""Scope, mode resolution, project detection, and git helpers for the oversight skill.

This is the only "smart" Python module — it knows how to:
  - resolve which mode to run (A=diff, B=rotate, C=targeted)
  - parse the user's rotation.md
  - find Gradle modules (KMP, Android app/library, JVM), their source roots and the repo's stack
  - locate CLAUDE.md / AGENTS.md files for the convention-keeper subagent
  - run "git log" / "git diff" filtered to scope

All git/subprocess errors are surfaced as exceptions — the orchestrator catches them.

Usage as CLI (one-shot helpers; orchestrator pipes JSON):
  python3 scope.py detect-modules <repo_root>
  python3 scope.py detect-stack <repo_root>
  python3 scope.py detect-conventions <repo_root>
  python3 scope.py default-rotation <repo_root>
  python3 scope.py parse-rotation <rotation_md_path>
  python3 scope.py git-log-since <repo_root> <sha> <pathspec>
  python3 scope.py git-diff-since <repo_root> <sha> <pathspec>
  python3 scope.py recent-screens <repo_root> <days> <pathspec>
"""
import json
import re
import subprocess
import sys
from pathlib import Path

ROTATION_LINE_RE = re.compile(r"^\d+\.\s+(.+?)\s*$")
NON_CODE_DIRS = {"res", "resources", "composeResources", "assets", "build"}

KOTLIN_SOURCE_ROOT_HINTS = (
    "src/commonMain/kotlin",
    "src/main/kotlin",
    "src/main/java",
    "src/androidMain/kotlin",
    "src/iosMain/kotlin",
    "src/desktopMain/kotlin",
    "src/jvmMain/kotlin",
)


def resolve_mode(args, state, has_new_commits):
    """Return "A", "B", or "C" per the spec's mode-resolution logic.

    args dict keys: area, rotate, since, plans_from, ideate.
    state is a dict (loaded state.json) or None.
    has_new_commits is True iff git log <last_reviewed_sha>..HEAD in scope is non-empty.
    """
    if args.get("area"):
        return "C"
    if state is None:
        return "A" if args.get("since") else "B"
    if args.get("rotate"):
        return "B"
    return "A" if has_new_commits else "B"


def parse_rotation(text):
    """Return ordered list of area paths parsed from rotation.md text."""
    out = []
    for line in text.splitlines():
        m = ROTATION_LINE_RE.match(line)
        if m:
            out.append(m.group(1))
    return out


def pick_next_area(areas, pointer):
    """Return (area_at_pointer, new_pointer) wrapping at end."""
    if not areas:
        raise ValueError("rotation areas list is empty")
    idx = pointer % len(areas)
    return areas[idx], (idx + 1) % len(areas)


def detect_modules(repo_root):
    """Find Gradle modules by walking for build.gradle(.kts) (depth ≤ 3).

    Returns a list of dicts: [{name, path, kind, source_roots: [paths]}, ...]
    where kind ∈ {"android-app", "android-lib", "kmp", "jvm", "unknown"}.
    """
    root = Path(repo_root).resolve()
    modules = []

    # Top-level may or may not itself be a module — skip the root if settings.gradle.kts is there
    # but still scan children. We do NOT recurse below depth 3 because Gradle modules in real
    # projects are at depth 1 or 2 (settings.gradle.kts include("foo:bar") style).
    candidates = []
    for depth in (1, 2, 3):
        for build_file in root.glob("/".join(["*"] * depth) + "/build.gradle.kts"):
            candidates.append(build_file.parent)
        for build_file in root.glob("/".join(["*"] * depth) + "/build.gradle"):
            candidates.append(build_file.parent)
    candidates = sorted(set(candidates))

    for mod_path in candidates:
        # Skip if the path is itself the root (we don't treat the root as a module here)
        if mod_path == root:
            continue
        # Skip build outputs and hidden dirs
        if any(part.startswith(".") or part in ("build", "buildSrc-generated") for part in mod_path.relative_to(root).parts):
            continue

        source_roots = []
        for hint in KOTLIN_SOURCE_ROOT_HINTS:
            sr = mod_path / hint
            if sr.is_dir():
                source_roots.append(str(sr.relative_to(root)))

        kind = _classify_module(mod_path, source_roots)
        modules.append({
            "name": str(mod_path.relative_to(root)),
            "path": str(mod_path.relative_to(root)),
            "kind": kind,
            "source_roots": source_roots,
        })

    return modules


def _read_build_file(mod_path):
    for name in ("build.gradle.kts", "build.gradle"):
        p = mod_path / name
        if p.is_file():
            try:
                return p.read_text(encoding="utf-8", errors="replace")
            except OSError:
                return ""
    return ""


def _classify_module(mod_path, source_roots):
    """Best-effort classification from the build file + source-root layout.

    Android plugin detection works for both literal plugin ids
    (`id("com.android.library")`) and version-catalog aliases
    (`alias(libs.plugins.android.library)`) — both contain the substring
    "android.application" / "android.library". Manifest presence is only a
    fallback: since AGP 8, library modules often have no AndroidManifest.xml.
    """
    if any("commonMain" in sr for sr in source_roots):
        return "kmp"
    build_text = _read_build_file(mod_path)
    if "android.application" in build_text:
        return "android-app"
    if "android.library" in build_text:
        return "android-lib"
    if (mod_path / "src/main/AndroidManifest.xml").exists():
        # Manifest but no recognizable plugin line — assume app if it declares
        # an <application>, library otherwise.
        try:
            manifest = (mod_path / "src/main/AndroidManifest.xml").read_text(encoding="utf-8", errors="replace")
        except OSError:
            manifest = ""
        return "android-app" if "<application" in manifest else "android-lib"
    if any(sr.endswith(("/main/kotlin", "/main/java")) for sr in source_roots):
        return "jvm"
    return "unknown"


def detect_convention_files(repo_root):
    """Find CLAUDE.md / AGENTS.md / .cursorrules anywhere in the repo (depth ≤ 4).

    Returns list of paths relative to repo_root, sorted (root first, then deeper).
    """
    root = Path(repo_root).resolve()
    names = ("CLAUDE.md", "AGENTS.md", ".cursorrules", "GEMINI.md")
    found = set()
    # Root-level files first
    for n in names:
        p = root / n
        if p.is_file():
            found.add(p)
    # Per-module
    for depth in (1, 2, 3, 4):
        for n in names:
            for p in root.glob("/".join(["*"] * depth) + "/" + n):
                # Skip files under .git, build/, node_modules/, .gradle/, .idea/
                parts = p.relative_to(root).parts
                if any(part.startswith(".") and part not in (".cursorrules",) for part in parts):
                    continue
                if any(part in ("build", "node_modules", "dist", "out") for part in parts):
                    continue
                found.add(p)
    result = sorted(found, key=lambda p: (len(p.relative_to(root).parts), str(p)))
    return [str(p.relative_to(root)) for p in result]


def detect_stack(modules):
    """Return "kmp" if any module has a commonMain source set, else "android"."""
    return "kmp" if any(mod["kind"] == "kmp" for mod in modules) else "android"


def generate_default_rotation(modules):
    """Return one rotation area per Gradle module, in detect_modules order.

    Rotation stops at module level on purpose: per-package entries gave 280 areas
    on a 59-module app, a cycle no periodic review would ever finish. To split one
    big module, the user edits rotation.md by hand. With no modules detected the
    only area is the repo root.
    """
    return [mod["path"] for mod in modules] or ["."]


def git_log_since(repo_root, sha, pathspec):
    """Return the list of commit SHAs from sha..HEAD touching pathspec."""
    result = subprocess.run(
        ["git", "log", "--format=%H", f"{sha}..HEAD", "--", pathspec],
        cwd=str(repo_root),
        capture_output=True,
        text=True,
        check=True,
    )
    return [line for line in result.stdout.splitlines() if line]


def git_diff_since(repo_root, sha, pathspec):
    """Return the unified diff text for sha..HEAD constrained to pathspec."""
    result = subprocess.run(
        ["git", "diff", f"{sha}..HEAD", "--", pathspec],
        cwd=str(repo_root),
        capture_output=True,
        text=True,
        check=True,
    )
    return result.stdout


def recent_screens(repo_root, days, pathspec):
    """Return directories with Kotlin files touched in the last N days under pathspec.

    Resource and build dirs are excluded. The orchestrator picks directories from
    this list and one Kotlin file from each as convention context.
    """
    result = subprocess.run(
        ["git", "log", f"--since={days}.days", "--name-only", "--format=", "--", pathspec],
        cwd=str(repo_root),
        capture_output=True,
        text=True,
        check=True,
    )
    files = [
        line for line in result.stdout.splitlines()
        if line.endswith(".kt") and not NON_CODE_DIRS.intersection(Path(line).parts)
    ]
    # Dedupe to screen-directory granularity (drop filename, keep directory)
    dirs = set()
    for f in files:
        p = Path(f)
        # Walk up until we hit a path component literally named "screen" (heuristic)
        # If none, fall back to the file's parent directory.
        parts = p.parts
        if "screen" in parts:
            idx = parts.index("screen")
            if idx + 1 < len(parts):
                dirs.add(str(Path(*parts[: idx + 2])))
            else:
                dirs.add(str(p.parent))
        else:
            dirs.add(str(p.parent))
    return sorted(dirs)


def _cli():
    if len(sys.argv) < 2:
        print("usage: scope.py <command> [args...]", file=sys.stderr)
        sys.exit(2)
    cmd = sys.argv[1]
    try:
        if cmd == "detect-modules":
            print(json.dumps(detect_modules(sys.argv[2])))
        elif cmd == "detect-stack":
            print(json.dumps(detect_stack(detect_modules(sys.argv[2]))))
        elif cmd == "detect-conventions":
            print(json.dumps(detect_convention_files(sys.argv[2])))
        elif cmd == "default-rotation":
            modules = detect_modules(sys.argv[2])
            print(json.dumps(generate_default_rotation(modules)))
        elif cmd == "parse-rotation":
            with open(sys.argv[2], "r", encoding="utf-8") as f:
                print(json.dumps(parse_rotation(f.read())))
        elif cmd == "git-log-since":
            print(json.dumps(git_log_since(sys.argv[2], sys.argv[3], sys.argv[4])))
        elif cmd == "git-diff-since":
            # diff can be large — print raw, not JSON-wrapped
            sys.stdout.write(git_diff_since(sys.argv[2], sys.argv[3], sys.argv[4]))
        elif cmd == "recent-screens":
            print(json.dumps(recent_screens(sys.argv[2], int(sys.argv[3]), sys.argv[4])))
        else:
            print(f"unknown command: {cmd}", file=sys.stderr)
            sys.exit(2)
    except subprocess.CalledProcessError as e:
        print(f"git failed: {e.stderr}", file=sys.stderr)
        sys.exit(3)


if __name__ == "__main__":
    _cli()
