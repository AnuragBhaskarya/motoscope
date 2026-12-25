"""Command line. Every command prints one JSON object; progress goes to stderr."""
import argparse
import json
import sys

from . import PicFinder, __version__, guide
from .common import PicError
from .tools import TOOLS, schemas


def add_option(parser, p):
    def read(value):
        try:
            return p.read([value])[0] if p.many else p.read(value)
        except (ValueError, TypeError) as e:
            raise argparse.ArgumentTypeError(str(e))

    if p.positional:
        many = "+" if p.many else None if p.required else "?"
        parser.add_argument(p.name, nargs=many, type=read, help=p.help, metavar=p.name.upper().rstrip("S"))
        return
    name = "--" + p.name.replace("_", "-")
    if p.type == "flag":
        parser.add_argument(name, action="store_true", default=None, help=p.help)
    elif p.bare is not None:
        parser.add_argument(name, nargs="?", const=p.bare, type=read, help=p.help)
    else:
        note = f"{p.help} (default {p.default})" if p.default is not None else p.help
        parser.add_argument(name, type=read, help=note.strip(), metavar="|".join(p.choices) or None)


def doctor(pics):
    s, checks = pics.settings, {}
    try:
        from .cutout import FILES
        from withoutbg.models import HF_REVISION
        ready = all(any(s.models.glob(f"hub/models--*/snapshots/{HF_REVISION}/{f}")) for f in FILES)
        checks["no_bg"] = "ready" if ready else "installed; downloads its model (450 MB) on first use"
    except Exception as e:
        checks["no_bg"], checks["no_bg_error"] = None, str(e)
    try:
        checks["pinterest"] = f"{len(pics._finder.pinterest.search('motorcycle', 25))} results"
    except Exception as e:
        checks["pinterest"], checks["pinterest_error"] = None, str(e)[:200]
    checks["library"] = f"{pics.library(limit=1)['total']} pictures"
    missing = [k for k, v in checks.items() if v is None]
    return {"ok": not missing, "version": __version__, **checks,
            "folders": {k: str(getattr(s, k)) for k in ("home", "cache", "models", "database")},
            **({"error": f"missing or broken: {', '.join(missing)}"} if missing else {})}


def show(result):
    print(json.dumps(result, ensure_ascii=False, separators=(",", ":")))
    return 0 if result.get("ok", True) else 1


def main(argv=None):
    parser = argparse.ArgumentParser(prog="picfinder", description="Find bike pictures and cut out their backgrounds.")
    parser.add_argument("--home", help="folder for the library, cache and model")
    sub = parser.add_subparsers(dest="command", required=True)
    for tool in TOOLS.values():
        s = sub.add_parser(tool.name, help=tool.help.split(". ")[0].rstrip("."), description=tool.help)
        for p in tool.params:
            add_option(s, p)
    sub.add_parser("mcp", help="run as an MCP server")
    sub.add_parser("schema", help="print tool schemas for an agent framework").add_argument(
        "--style", choices=("anthropic", "openai"), default="anthropic")
    sub.add_parser("guide", help="print the instructions for agents")
    sub.add_parser("sites", help="show the bike websites and how fresh their page lists are").add_argument(
        "--refresh", action="store_true", help="read all page lists again; takes about 10 minutes")
    sub.add_parser("doctor", help="check that everything needed is installed")

    options = vars(parser.parse_args(argv))
    command, home = options.pop("command"), options.pop("home")
    if command == "guide":
        print(guide())
        return 0
    if command == "schema":
        print(json.dumps(schemas(options["style"]), ensure_ascii=False, indent=1))
        return 0
    try:
        pics = PicFinder(home=home)
    except PicError as e:
        return show({"ok": False, "error": str(e)})
    if command == "sites":
        sites = pics._finder.sites
        return show({"ok": True, "sites": sites.refresh() if options["refresh"] else sites.status()})
    if command == "doctor":
        return show(doctor(pics))
    if command == "mcp":
        try:
            from .mcp_server import serve
        except ImportError:
            return show({"ok": False, "error": "MCP support is not installed: pip install 'picfinder[mcp]'"})
        serve(pics)
        return 0
    return show(pics.call(command, {k: v for k, v in options.items() if v is not None}))


if __name__ == "__main__":
    sys.exit(main())
