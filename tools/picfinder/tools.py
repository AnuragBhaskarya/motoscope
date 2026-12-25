"""The one definition of every tool. The CLI, Python API, agent schemas and MCP server all use it."""
from dataclasses import dataclass
from types import SimpleNamespace

from .common import PicError, count


def text(v):
    return ", ".join(map(str, v)) if isinstance(v, (list, tuple)) else str(v)


def flag(v):
    if not isinstance(v, bool):
        raise ValueError("must be true or false")
    return v


# type: (how to read a value, its JSON schema)
TYPES = {
    "text": (text, {"type": "string"}),
    "count": (count, {"type": "integer", "minimum": 1}),
    "flag": (flag, {"type": "boolean"}),
}


@dataclass(frozen=True)
class Param:
    name: str
    type: str
    help: str = ""
    default: object = None
    required: bool = False
    positional: bool = False
    many: bool = False
    choices: tuple = ()
    bare: object = None      # value when the CLI option is given with nothing after it
    advanced: bool = False   # works everywhere, but left out of agent schemas to keep them short

    def read(self, value):
        convert = TYPES[self.type][0]
        if self.many:
            value = [value] if isinstance(value, str) else value
            if not isinstance(value, (list, tuple)) or not value:
                raise ValueError("must be a list with at least one item")
            return [convert(v) for v in value]
        value = convert(value)
        if self.choices and value not in self.choices:
            raise ValueError(f"must be one of {', '.join(self.choices)}")
        return value

    def schema(self):
        out = dict(TYPES[self.type][1])
        notes = [x for x in (self.help, out.pop("description", "")) if x]
        if self.many:
            out = {"type": "array", "items": out, "minItems": 1}
        if self.choices:
            out["enum"] = list(self.choices)
        if notes:
            out["description"] = "; ".join(notes)
        return out


@dataclass(frozen=True)
class Tool:
    name: str
    method: str
    help: str
    params: tuple

    def schema(self):
        shown = [p for p in self.params if not p.advanced]
        return {"type": "object", "properties": {p.name: p.schema() for p in shown},
                "required": [p.name for p in shown if p.required], "additionalProperties": False}

    def options(self, given):
        """Check the arguments and fill in the defaults."""
        known = {p.name: p for p in self.params}
        unknown = [k for k in given if k not in known]
        if unknown:
            raise PicError(f"{self.name} has no option {', '.join(unknown)}. It takes: {', '.join(known)}")
        out = {}
        for p in self.params:
            value = given.get(p.name)
            if value is None:
                if p.required:
                    raise PicError(f"{self.name} needs {p.name}" + (f": {p.help}" if p.help else ""))
                out[p.name] = p.default
                continue
            try:
                out[p.name] = p.read(value)
            except (ValueError, TypeError) as e:
                raise PicError(f"{p.name}: {e}")
        return SimpleNamespace(**out)


BIKE = Param("bike", "text", "brand and full model, e.g. Ducati Panigale V4")
SHOW = Param("show", "text", "a part, view or thing, e.g. exhaust, front view, dashboard")
FULL = Param("full", "flag", "return every detail", False, advanced=True)
FOLDER = Param("folder", "text", "where to put the file", required=True)
PICS = Param("pics", "text", "picture ids", required=True, positional=True, many=True)

TOOLS = {t.name: t for t in (
    Tool("find", "find", "Find pictures of a bike, a part, or anything else. Returns picks with an image grid: "
         "look at it and choose by picture, because titles can be wrong.", (
             Param("query", "text", "free search when no bike is involved", positional=True), BIKE, SHOW,
             Param("also", "text", "other wordings, comma separated"),
             Param("source", "text", "sites is manufacturers and bike news, open is openly licensed photos", "all",
                   choices=("all", "sites", "pinterest", "open")),
             Param("page", "text", "take pictures from this web page instead, e.g. the manufacturer's page for the bike"),
             Param("more", "flag", "the next results of the same request", False),
             Param("count", "count", "how many", 9), FULL)),
    Tool("save", "save", "Save one picture and get its id, file and check_image. By default the whole picture is kept. "
         "Set no_bg to remove the background and get a transparent PNG of the subject.", (
             Param("pic", "text", "a pick such as 3fa9c1:2, or a link or file", required=True, positional=True),
             FOLDER, Param("no_bg", "flag", "cut out the subject", False), BIKE,
             Param("show", "text", "what it shows; filled in for a pick"),
             Param("max_size", "count", "longest side in pixels", 2400))),
    Tool("reject", "reject", "Never offer these pictures again, and delete their files. Takes ids or picks.", (PICS,)),
    Tool("get", "get", "Make saved pictures again by id, from their source. If a source is gone it says so and never "
         "sends a different picture.", (PICS, FOLDER)),
    Tool("library", "search_library", "List saved pictures, to look up an id for get. To find a picture for a scene "
         "use find.", (Param("query", "text", "", positional=True), BIKE, Param("limit", "count", "", 20))),
    Tool("clean", "clean", "Delete the files of saved pictures in one folder. get can make them again.", (
        Param("folder", "text", "only files in this folder", required=True, positional=True),)),
)}

PREFIX = "pic_"  # tool names agents see, so they do not clash with other tools
IMAGES = ("preview_image", "check_image")


def lookup(name):
    tool = TOOLS.get(name.removeprefix(PREFIX))
    if not tool:
        raise PicError(f"no tool called {name}. Use {', '.join(TOOLS)}")
    return tool


def schemas(style="anthropic"):
    if style == "anthropic":
        return [{"name": PREFIX + t.name, "description": t.help, "input_schema": t.schema()}
                for t in TOOLS.values()]
    if style == "openai":
        return [{"type": "function", "function": {"name": PREFIX + t.name, "description": t.help,
                                                  "parameters": t.schema()}} for t in TOOLS.values()]
    raise PicError("style must be anthropic or openai")
