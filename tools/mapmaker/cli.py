"""Command line. Every command prints one JSON object."""
import argparse
import json
import sys

from . import call, guide, maps, schemas
from .tools import TOOLS


def main(argv=None):
    parser = argparse.ArgumentParser(prog="mapmaker", description="Make country maps for videos.")
    sub = parser.add_subparsers(dest="command", required=True)
    for name, t in TOOLS.items():
        s = sub.add_parser(name, help=t["help"], description=t["help"])
        for k, p in t["params"].items():
            kind = {"integer": int, "array": lambda v: [float(x) for x in v.split(",")]}.get(p["type"], str)
            if k == t["required"][0]:
                s.add_argument(k, help=p["description"])
            else:
                s.add_argument("--" + k, type=kind, required=k in t["required"], default=p.get("default"), help=p["description"])
    for name, text in (("guide", "print the instructions for agents"), ("schema", "print the tool schemas"), ("mcp", "run as an MCP server"), ("doctor", "check that the border data is there")):
        sub.add_parser(name, help=text)
    o = vars(parser.parse_args(argv))
    c = o.pop("command")
    if c == "guide":
        print(guide())
        return 0
    if c == "mcp":
        from .mcp_server import serve
        return serve()
    if c == "schema":
        r = schemas()
    elif c == "doctor":
        ready = [v for v, f in maps.VIEWS.items() if (maps.DATA / f).is_file()]
        r = {"ok": bool(ready), "borders_ready": ready, **({} if ready else {"error": "The border data is missing. README.md says where to get it."})}
    else:
        r = call(c, {k: v for k, v in o.items() if v is not None})
    print(json.dumps(r, ensure_ascii=False, separators=(",", ":")))
    return 0 if not isinstance(r, dict) or r["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
