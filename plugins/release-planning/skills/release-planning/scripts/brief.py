"""Shared loader for release-planning ticket briefs (front matter + markdown body)."""

from __future__ import annotations

import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

SHAPES = {"auto-ok", "needs-decision", "epic", "human"}
KEY_REF = re.compile(r"\{\{([A-Za-z0-9_-]+)\}\}")


@dataclass
class Brief:
    path: Path
    key: str
    title: str
    shape: str
    labels: list[str] = field(default_factory=list)
    depends: list[str] = field(default_factory=list)
    files: list[str] = field(default_factory=list)
    existing: int | None = None
    wave: int | None = None
    body: str = ""


def _parse_front_matter(text: str) -> dict:
    try:
        import yaml  # type: ignore

        return yaml.safe_load(text) or {}
    except ImportError:
        pass
    # Minimal fallback: `key: value`, `key: [a, b]`, and `- item` block lists.
    data: dict = {}
    current = None
    for raw in text.splitlines():
        line = raw.split(" #", 1)[0].rstrip()
        if not line.strip():
            continue
        if line.lstrip().startswith("- ") and current:
            data.setdefault(current, []).append(line.strip()[2:].strip().strip("\"'"))
            continue
        if ":" in line:
            k, v = line.split(":", 1)
            k, v = k.strip(), v.strip()
            current = k
            if v.startswith("[") and v.endswith("]"):
                data[k] = [x.strip().strip("\"'") for x in v[1:-1].split(",") if x.strip()]
            elif v in ("", "null", "~"):
                data[k] = [] if v == "" else None
            else:
                data[k] = int(v) if v.isdigit() else v.strip("\"'")
    return data


def load(path: Path) -> Brief:
    text = path.read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n?(.*)$", text, re.S)
    if not m:
        raise ValueError(f"{path.name}: missing front matter (--- ... ---)")
    fm = _parse_front_matter(m.group(1))
    missing = [k for k in ("key", "title", "shape") if not fm.get(k)]
    if missing:
        raise ValueError(f"{path.name}: front matter lacks {', '.join(missing)}")

    def as_list(v) -> list[str]:
        if v is None:
            return []
        if isinstance(v, (list, tuple)):
            return [str(x) for x in v if str(x).strip()]
        return [str(v)]

    return Brief(
        path=path,
        key=str(fm["key"]),
        title=str(fm["title"]),
        shape=str(fm["shape"]),
        labels=as_list(fm.get("labels")),
        depends=as_list(fm.get("depends")),
        files=as_list(fm.get("files")),
        existing=int(fm["existing"]) if fm.get("existing") not in (None, "", "null") else None,
        wave=int(fm["wave"]) if fm.get("wave") not in (None, "", "null") else None,
        body=m.group(2).strip() + "\n",
    )


def load_dir(directory: Path) -> list[Brief]:
    files = sorted(p for p in directory.glob("*.md") if not p.name.startswith("_"))
    if not files:
        sys.exit(f"no ticket briefs (*.md) in {directory}")
    briefs, errors = [], []
    for p in files:
        try:
            briefs.append(load(p))
        except ValueError as e:
            errors.append(str(e))
    if errors:
        sys.exit("\n".join(errors))
    return briefs


def is_external(dep: str) -> bool:
    """`#123` or `123` points at an existing ticket outside the plan."""
    return dep.lstrip("#").isdigit()


def topo_order(briefs: list[Brief]) -> tuple[list[Brief], list[list[str]]]:
    """Return briefs in dependency order and any cycles found (as key lists)."""
    by_key = {b.key: b for b in briefs}
    state: dict[str, int] = {}  # 0 visiting, 1 done
    order: list[Brief] = []
    cycles: list[list[str]] = []

    def visit(key: str, stack: list[str]) -> None:
        if state.get(key) == 1:
            return
        if state.get(key) == 0:
            cycles.append(stack[stack.index(key):] + [key])
            return
        state[key] = 0
        for dep in by_key[key].depends:
            if dep in by_key:
                visit(dep, stack + [key])
        state[key] = 1
        order.append(by_key[key])

    for b in briefs:
        visit(b.key, [])
    return order, cycles
