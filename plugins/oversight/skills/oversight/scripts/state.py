"""Load, save, and update the oversight state file.

state.json shape (per-project, in docs/oversight/state.json):
  {
    "last_reviewed_sha": "abc123",
    "last_run_at": "2026-05-12T14:30:00Z",
    "rotation_pointer": 2,
    "rotation_history": [
      {"area": "composeApp/.../presentation/screen/library", "run_at": "..."}
    ]
  }

Usage as CLI (one-shot helpers for the orchestrator):
  python3 state.py load <path>
  python3 state.py save <path> '<json>'
  python3 state.py update <path> '<patch-json>'
"""
import json
import os
import sys
import tempfile
from pathlib import Path


def load(path):
    """Return parsed state dict, or None if the file does not exist."""
    p = Path(path)
    if not p.exists():
        return None
    with p.open("r", encoding="utf-8") as f:
        return json.load(f)


def save(path, data):
    """Atomically write state dict to path. Creates parent dirs as needed."""
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".state.", suffix=".tmp", dir=str(p.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
            f.write("\n")
        os.replace(tmp, p)
    except Exception:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def update(path, patch):
    """Shallow-merge patch into the existing state and save. Creates file if missing."""
    current = load(path) or {}
    current.update(patch)
    save(path, current)


def _cli():
    if len(sys.argv) < 3:
        print("usage: state.py {load|save|update} <path> [json]", file=sys.stderr)
        sys.exit(2)
    cmd, path = sys.argv[1], sys.argv[2]
    if cmd == "load":
        result = load(path)
        print(json.dumps(result) if result is not None else "null")
    elif cmd == "save":
        if len(sys.argv) < 4:
            print("usage: state.py save <path> <json>", file=sys.stderr)
            sys.exit(2)
        save(path, json.loads(sys.argv[3]))
    elif cmd == "update":
        if len(sys.argv) < 4:
            print("usage: state.py update <path> <patch-json>", file=sys.stderr)
            sys.exit(2)
        update(path, json.loads(sys.argv[3]))
    else:
        print(f"unknown command: {cmd}", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    _cli()
