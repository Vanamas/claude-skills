"""Parse the /oversight slash-command argument string.

Supported forms:
  ""                              → no flags
  "--rotate"                      → rotate=True
  "--since=5583e977"              → since="5583e977"
  "--plans-from=2026-05-12-1430"  → plans_from="2026-05-12-1430"
  "--ideate"                      → ideate=True  (force-include feature-ideator with bigger budget)
  "feature/players/src/main"      → area="..." (positional, forces Mode C)
  combinations are allowed; positional path always becomes area.

Usage as CLI:
  python3 parse_args.py "<args string>"   # prints JSON
"""
import json
import shlex
import sys


def parse(arg_string):
    """Return a normalized dict of args, or raise ValueError on unknown input."""
    out = {
        "area": None,
        "rotate": False,
        "since": None,
        "plans_from": None,
        "ideate": False,
    }
    if not arg_string or not arg_string.strip():
        return out

    tokens = shlex.split(arg_string)
    for tok in tokens:
        if tok == "--rotate":
            out["rotate"] = True
        elif tok == "--ideate":
            out["ideate"] = True
        elif tok.startswith("--since="):
            out["since"] = tok[len("--since="):]
        elif tok.startswith("--plans-from="):
            out["plans_from"] = tok[len("--plans-from="):]
        elif tok.startswith("--"):
            raise ValueError(f"unknown flag: {tok}")
        else:
            if out["area"] is not None:
                raise ValueError(
                    f"only one positional path allowed; got '{out['area']}' and '{tok}'"
                )
            out["area"] = tok

    return out


if __name__ == "__main__":
    arg = " ".join(sys.argv[1:])
    try:
        print(json.dumps(parse(arg)))
    except ValueError as e:
        print(json.dumps({"error": str(e)}))
        sys.exit(2)
