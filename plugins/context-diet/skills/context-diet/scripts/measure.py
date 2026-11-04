#!/usr/bin/env python3
"""Measure the instructions Claude Code loads at session start, per repo. Read-only.

Usage: measure.py [REPO ...]   (default: current directory)

Prints paths, sizes and flags, never file contents, so the output is safe to share.
The harness share (system prompt, tools, skill listing) is not visible here: use /context.
"""
import os
import re
import subprocess
import sys
from pathlib import Path

BYTES_PER_TOKEN = 3.5
MEMORY_MAX_LINES = 200
MEMORY_MAX_BYTES = 25 * 1024
CLAUDE_MD_TARGET_LINES = 200
MAX_IMPORT_HOPS = 4
MANAGED = [
    Path("/Library/Application Support/ClaudeCode/CLAUDE.md"),
    Path("/etc/claude-code/CLAUDE.md"),
]
HOME = Path.home() / ".claude"


def git(repo, *args):
    result = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)
    return result.stdout.strip() if result.returncode == 0 else ""


def read(path):
    return path.read_text(encoding="utf-8", errors="replace")


def loaded_bytes(text):
    # Block-level HTML comments are stripped before injection, so they cost nothing.
    return len(re.sub(r"(?ms)^<!--.*?-->[ \t]*$", "", text).encode("utf-8"))


def imports(path, seen, hops=0):
    """Files pulled in by @path. They load with their importer, so they cost the same."""
    if hops >= MAX_IMPORT_HOPS:
        return []
    text = re.sub(r"(?ms)^```.*?^```|`[^`\n]*`", "", read(path))
    found = []
    for raw in re.findall(r"(?:^|\s)@([~\w./-]+)", text):
        target = Path(raw).expanduser() if raw.startswith("~") else path.parent / raw
        target = target.resolve()
        if target.is_file() and target not in seen:
            seen.add(target)
            found.append(target)
            found += imports(target, seen, hops + 1)
    return found


def frontmatter(text):
    match = re.match(r"(?s)^---\n(.*?)\n---", text)
    return match.group(1) if match else ""


def path_globs(front):
    """The globs of a `paths:` key, as a one-line value or a YAML list."""
    match = re.search(r"(?m)^paths:[ \t]*(.*)$", front)
    if not match:
        return None
    if match.group(1).strip():
        return [g.strip(" '\"[]") for g in match.group(1).split(",") if g.strip(" '\"[]")]
    block = front[match.end():]
    return [g.strip(" '\"") for g in re.findall(r"(?m)^\s*-\s*(.+)$", block.split("\n\n")[0])]


def expand_braces(glob):
    match = re.search(r"\{([^{}]*)\}", glob)
    if not match:
        return [glob]
    return [
        expanded
        for option in match.group(1).split(",")
        for expanded in expand_braces(glob[: match.start()] + option + glob[match.end():])
    ]


def glob_regex(glob):
    out, i = "", 0
    while i < len(glob):
        if glob.startswith("**/", i):
            out, i = out + "(?:.*/)?", i + 3
        elif glob.startswith("**", i):
            out, i = out + ".*", i + 2
        elif glob[i] == "*":
            out, i = out + "[^/]*", i + 1
        elif glob[i] == "?":
            out, i = out + "[^/]", i + 1
        else:
            out, i = out + re.escape(glob[i]), i + 1
    return re.compile(out + r"\Z")


def matches_any(globs, tracked):
    patterns = [glob_regex(e) for g in globs for e in expand_braces(g)]
    return any(p.match(f) for p in patterns for f in tracked)


def memory_file(root):
    common = git(root, "rev-parse", "--path-format=absolute", "--git-common-dir")
    project = Path(common).parent if common else root
    return HOME / "projects" / re.sub(r"[^A-Za-z0-9]", "-", str(project)) / "memory" / "MEMORY.md"


def measure(repo):
    repo = Path(repo).expanduser().resolve()
    root = Path(git(repo, "rev-parse", "--show-toplevel") or repo)
    tracked = git(root, "ls-files").splitlines()
    rows = []
    seen = set()

    def add(path, scope, flags=()):
        path = Path(path).resolve()
        if path in seen or not path.is_file():
            return
        seen.add(path)
        text = read(path)
        notes = list(flags)
        if text.count("\n") > CLAUDE_MD_TARGET_LINES:
            notes.append(f"over {CLAUDE_MD_TARGET_LINES} lines")
        rows.append((path, loaded_bytes(text), scope, notes))
        for imported in imports(path, seen):
            imported_text = read(imported)
            rows.append((imported, loaded_bytes(imported_text), scope, [f"imported by {path.name}"]))

    def add_rule(path):
        front = frontmatter(read(path))
        globs = path_globs(front)
        flags = []
        if re.search(r"(?m)^globs:", front):
            flags.append("`globs:` is ignored, the key is `paths:`")
        if globs is None:
            if front:
                flags.append("frontmatter without `paths:`")
            add(path, "always", flags)
            return
        if tracked and not matches_any(globs, tracked):
            flags.append("`paths:` matches no tracked file")
        add(path, "path-scoped", flags)

    for managed in MANAGED:
        add(managed, "always", ["managed, not yours to change"])
    add(HOME / "CLAUDE.md", "always")
    for rule in sorted((HOME / "rules").rglob("*.md")):
        add_rule(rule)

    chain = [*reversed(repo.parents), repo]
    names = ["CLAUDE.md", "CLAUDE.local.md", ".claude/CLAUDE.md"]
    instruction_files = [d / n for d in chain for n in names if (d / n).is_file()]
    if not instruction_files:
        instruction_files = [d / "AGENTS.md" for d in chain if (d / "AGENTS.md").is_file()]
    for path in instruction_files:
        if path.resolve() != (HOME / "CLAUDE.md").resolve():
            add(path, "always")
    for rule in sorted((root / ".claude" / "rules").rglob("*.md")):
        add_rule(rule)

    memory = memory_file(root)
    if memory.is_file():
        text = read(memory)
        lines = text.splitlines(keepends=True)
        kept = "".join(lines[:MEMORY_MAX_LINES]).encode("utf-8")[:MEMORY_MAX_BYTES]
        flags = []
        if len(kept) < len(text.encode("utf-8")):
            flags.append(f"cut off: only the first {MEMORY_MAX_LINES} lines / 25KB load")
        seen.add(memory.resolve())
        rows.append((memory, len(kept), "always", flags))

    for name in tracked:
        if Path(name).name in ("CLAUDE.md", "CLAUDE.local.md") and "/" in name:
            if not name.startswith(".claude/"):
                add(root / name, "on demand")

    print(f"\n## {root}\n")
    print(f"{'bytes':>8}  {'~tokens':>7}  {'scope':<11}  file")
    for path, size, scope, notes in sorted(rows, key=lambda r: (r[2] != "always", -r[1])):
        shown = str(path).replace(str(Path.home()), "~")
        suffix = f"  <- {'; '.join(notes)}" if notes else ""
        print(f"{size:>8}  {round(size / BYTES_PER_TOKEN):>7}  {scope:<11}  {shown}{suffix}")
    always = sum(r[1] for r in rows if r[2] == "always")
    print(f"\nAlways loaded: {always} bytes, about {round(always / BYTES_PER_TOKEN)} tokens")
    if not memory.is_file():
        print(f"No MEMORY.md at {str(memory).replace(str(Path.home()), '~')} (autoMemoryDirectory may move it).")


if __name__ == "__main__":
    for target in sys.argv[1:] or [os.getcwd()]:
        measure(target)
