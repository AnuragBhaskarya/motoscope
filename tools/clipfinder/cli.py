"""Command line. Every command prints one JSON object; progress goes to stderr."""
import argparse
import json
import shutil
import subprocess
import sys

from . import ClipFinder, __version__, guide
from .common import ClipError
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


def doctor(clips):
    def version(cmd):
        if not shutil.which(cmd[0]):
            return None
        out = subprocess.run(cmd, capture_output=True, text=True).stdout.split("\n")[0]
        return out[:60]

    checks = {"ffmpeg": version(["ffmpeg", "-version"]), "ffprobe": version(["ffprobe", "-version"]),
              "node": version(["node", "--version"])}
    try:
        from PIL import Image

        from . import guards
        guards.face_score(Image.new("RGB", (64, 64)))
        checks["face_check"] = "works"
    except Exception as e:
        checks["face_check"] = None
        checks["face_check_error"] = str(e)
    try:
        total = clips.library(limit=1)["total"]
        checks["library"] = f"{total} clips"
    except Exception as e:
        checks["library"] = None
        checks["library_error"] = str(e)
    s = clips.settings
    missing = [k for k, v in checks.items() if v is None]
    return {"ok": not missing, "version": __version__, **checks,
            "folders": {k: str(getattr(s, k)) for k in ("home", "cache", "database")},
            **({"error": f"missing or broken: {', '.join(missing)}"} if missing else {})}


def show(result):
    print(json.dumps(result, ensure_ascii=False, separators=(",", ":")))
    return 0 if result.get("ok", True) else 1


def main(argv=None):
    parser = argparse.ArgumentParser(prog="clipfinder", description="Find, check and cut short video clips.")
    parser.add_argument("--home", help="folder for the library and cache")
    sub = parser.add_subparsers(dest="command", required=True)
    for tool in TOOLS.values():
        s = sub.add_parser(tool.name, help=tool.help.split(". ")[0].rstrip("."), description=tool.help)
        for p in tool.params:
            add_option(s, p)
    sub.add_parser("mcp", help="run as an MCP server")
    sub.add_parser("schema", help="print tool schemas for an agent framework").add_argument(
        "--style", choices=("anthropic", "openai"), default="anthropic")
    sub.add_parser("guide", help="print the instructions for agents")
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
        clips = ClipFinder(home=home)
    except ClipError as e:
        return show({"ok": False, "error": str(e)})
    if command == "doctor":
        return show(doctor(clips))
    if command == "mcp":
        try:
            from .mcp_server import serve
        except ImportError:
            return show({"ok": False, "error": "MCP support is not installed: pip install 'clipfinder[mcp]'"})
        serve(clips)
        return 0
    return show(clips.call(command, {k: v for k, v in options.items() if v is not None}))


if __name__ == "__main__":
    sys.exit(main())
