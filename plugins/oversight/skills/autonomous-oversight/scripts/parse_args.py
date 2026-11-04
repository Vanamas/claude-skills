"""Parse the /autonomous-oversight slash-command argument string.

Supported forms:
  ""                        → no flags
  "--rotate"                → rotate=True
  "--since=5583e977"        → since="5583e977"
  "--max-prs=3"             → max_prs=3 (size of the open-PR queue, default 10)
  "--dry-run"               → dry_run=True (review + triage + report, no code)
  "--no-ideate"             → ideate=False (feature-ideator runs by default)
  "--ideate"                → ideate=True (accepted for old invocations; already the default)
  "--issues"                → issues=True (Mode D: open GitHub issues are the source)
  "core/data"               → area="core/data" (positional, targeted Mode C)
  combinations are allowed; positional path always becomes area.

Usage as CLI:
  python3 parse_args.py "<args string>"   # prints JSON
"""
import json
import shlex
import sys

DEFAULT_MAX_PRS = 10


def parse(arg_string):
    """Return a normalized dict of args, or raise ValueError on unknown input."""
    out = {
        "area": None,
        "rotate": False,
        "since": None,
        "max_prs": DEFAULT_MAX_PRS,
        "dry_run": False,
        "ideate": True,
        "issues": False,
    }
    if not arg_string or not arg_string.strip():
        return out

    for tok in shlex.split(arg_string):
        if tok == "--rotate":
            out["rotate"] = True
        elif tok == "--dry-run":
            out["dry_run"] = True
        elif tok == "--ideate":
            out["ideate"] = True
        elif tok == "--no-ideate":
            out["ideate"] = False
        elif tok == "--issues":
            out["issues"] = True
        elif tok.startswith("--since="):
            out["since"] = tok[len("--since="):]
        elif tok.startswith("--max-prs="):
            raw = tok[len("--max-prs="):]
            try:
                out["max_prs"] = int(raw)
            except ValueError:
                raise ValueError(f"--max-prs expects an integer, got '{raw}'")
            if out["max_prs"] < 1:
                raise ValueError("--max-prs must be >= 1")
        elif tok.startswith("--"):
            raise ValueError(f"unknown flag: {tok}")
        else:
            if out["area"] is not None:
                raise ValueError(
                    f"only one positional path allowed; got '{out['area']}' and '{tok}'"
                )
            out["area"] = tok

    if out["issues"] and (out["area"] or out["since"] or out["rotate"]):
        raise ValueError("--issues cannot be combined with a path, --since or --rotate")
    return out


if __name__ == "__main__":
    arg = " ".join(sys.argv[1:])
    try:
        print(json.dumps(parse(arg)))
    except ValueError as e:
        print(json.dumps({"error": str(e)}))
        sys.exit(2)
