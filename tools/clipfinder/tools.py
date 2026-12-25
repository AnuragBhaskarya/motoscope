"""The one definition of every tool. The CLI, Python API, agent schemas and MCP server all use it."""
from dataclasses import dataclass
from types import SimpleNamespace

from .common import ClipError, count, positive, seconds, size


def text(v):
    return ", ".join(map(str, v)) if isinstance(v, (list, tuple)) else str(v)


def flag(v):
    if not isinstance(v, bool):
        raise ValueError("must be true or false")
    return v


# type: (how to read a value, its JSON schema)
TYPES = {
    "text": (text, {"type": "string"}),
    "time": (seconds, {"type": "string", "description": "seconds or m:ss"}),
    "number": (positive, {"type": "number"}),
    "count": (count, {"type": "integer", "minimum": 1}),
    "size": (size, {"type": "string", "description": "such as 1080x1920"}),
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
            raise ClipError(f"{self.name} has no option {', '.join(unknown)}. It takes: {', '.join(known)}")
        out = {}
        for p in self.params:
            value = given.get(p.name)
            if value is None:
                if p.required:
                    raise ClipError(f"{self.name} needs {p.name}" + (f": {p.help}" if p.help else ""))
                out[p.name] = p.default
                continue
            try:
                out[p.name] = p.read(value)
            except (ValueError, TypeError) as e:
                raise ClipError(f"{p.name}: {e}")
        return SimpleNamespace(**out)


BIKE = Param("bike", "text", "brand and full model, e.g. Ducati Panigale V4")
PROJECT = Param("project", "text", "name of the video being made, so the same moment is not offered twice for it")
FULL = Param("full", "flag", "return every detail", False, advanced=True)
FOLDER = Param("folder", "text", "where to put the file", required=True)
CLIPS = Param("clips", "text", "clip ids", required=True, positional=True, many=True)
VIDEOS = Param("videos", "count", "how many videos to look at", 6, advanced=True)
MINUTES = Param("max_minutes", "number", "skip longer videos", 40, advanced=True)

TOOLS = {t.name: t for t in (
    Tool("find", "find", "Find short video clips. Use show for a visible part or feature of a bike, or "
         "broll for general footage. Always searches fresh and returns picks with an image grid: look at it and "
         "choose by picture, because ratings only tell what was said.", (
             Param("query", "text", "free search when no bike is involved", positional=True), BIKE,
             Param("show", "text", "what should be visible, in the 1-3 words a reviewer would say"),
             Param("also", "text", "other wordings, comma separated"),
             Param("broll", "text", "kind of footage, e.g. riding, cornering, city traffic", bare="any"),
             Param("similar", "text", "related bike to fall back on, labelled substitute"), PROJECT,
             Param("more", "flag", "other results for the same request", False),
             Param("moments", "count", "how many results", 3), FULL, VIDEOS, MINUTES,
             Param("per_video", "count", "most results from one video", 2, advanced=True),
             Param("window", "number", "seconds in which words count together", 10, advanced=True),
             Param("reach", "number", "seconds from the words to look for footage", 20, advanced=True))),
    Tool("cut", "cut", "Save one clip and get its id, file and check_image. Refuses clips that show a "
         "person's face. Look at check_image, then approve or reject the clip.", (
             Param("video", "text", "a pick such as 3fa9c1:2 (3fa9c1:2.3 for its third frame), or a video "
                   "id, link or file", required=True, positional=True),
             FOLDER, Param("at", "time", "take the shot at this time"),
             Param("min", "number", "shortest length in seconds", 2.5),
             Param("max", "number", "longest length in seconds", 4),
             Param("start", "time", "exact start"), Param("end", "time", "exact end"), BIKE,
             Param("show", "text", "what the clip shows; filled in for a pick"), PROJECT,
             Param("size", "size", "output size"),
             Param("fit", "text", "", "pad", choices=("pad", "crop")),
             Param("allow_faces", "flag", "keep it even if a face is visible", False),
             Param("allow_still", "flag", "keep footage where nothing moves", False),
             Param("broll", "flag", "file it as general footage; filled in for a pick", False, advanced=True),
             Param("note", "text", "used in the file name", advanced=True),
             Param("fps", "count", advanced=True), FULL)),
    Tool("approve", "approve", "Save good clips, after looking at them, so get can download them again.", (CLIPS,)),
    Tool("reject", "reject", "Never offer these moments again, and delete their files.", (CLIPS,)),
    Tool("get", "get", "Download saved clips again by id and confirm they are the same shot. If a source is "
         "gone it says so and never sends a different clip.", (
        CLIPS, FOLDER, PROJECT, Param("size", "size", "output size, default as saved"),
        Param("fit", "text", choices=("pad", "crop")))),
    Tool("library", "search_library", "List saved clips, to look up an id for get. To find footage for a "
         "scene use find.", (
        Param("query", "text", "", positional=True), BIKE, Param("limit", "count", "", 20),
        Param("full", "flag", "include source, times, channel and license", False))),
    Tool("clean", "clean", "Delete the copies of approved and rejected clips in one folder. get can fetch them "
         "again.", (Param("folder", "text", "only files in this folder", required=True, positional=True),)),
    Tool("preview", "preview", "Image grid of a whole video or part of it, without frames that show faces.", (
        Param("video", "text", "video id, link or file", required=True, positional=True),
        Param("start", "time", "", 0), Param("end", "time"), Param("frames", "count", "", 24),
        Param("all", "flag", "also show frames with faces", False))),
    Tool("read", "read", "What is said in a video, with times.", (
        Param("video", "text", "video id or link", required=True, positional=True),
        Param("start", "time", "", 0), Param("end", "time"))),
    Tool("search", "search", "List videos for a query.", (
        Param("query", "text", required=True, positional=True), VIDEOS, MINUTES)),
)}

PREFIX = "clip_"  # tool names agents see, so they do not clash with other tools
IMAGES = ("preview_image", "check_image")


def lookup(name):
    tool = TOOLS.get(name.removeprefix(PREFIX))
    if not tool:
        raise ClipError(f"no tool called {name}. Use {', '.join(TOOLS)}")
    return tool


def schemas(style="anthropic"):
    if style == "anthropic":
        return [{"name": PREFIX + t.name, "description": t.help, "input_schema": t.schema()}
                for t in TOOLS.values()]
    if style == "openai":
        return [{"type": "function", "function": {"name": PREFIX + t.name, "description": t.help,
                                                  "parameters": t.schema()}} for t in TOOLS.values()]
    raise ClipError("style must be anthropic or openai")
