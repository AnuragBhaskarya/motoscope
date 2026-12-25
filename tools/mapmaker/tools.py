"""The one definition of every tool. The command line, Python and MCP all use it."""
NUMBER = {"type": "number"}
TOOLS = {"make": {
    "help": "Make a map file of one country with the world around it, plus a check image. Look at the check image.",
    "params": {
        "country": {"type": "string", "description": "country name in English, e.g. India"},
        "folder": {"type": "string", "description": "where to put the files: assets/maps in the folder of the video"},
        "view": {"type": "string", "description": "whose official view of borders to draw: ind is India's", "default": "ind"},
        "dots": {"type": "integer", "minimum": 0, "description": "how many evenly spread dots to place inside the country, e.g. one for every 1,000 motorcycles", "default": 0},
        "start": {"type": "array", "items": NUMBER, "minItems": 2, "maxItems": 2, "description": "[longitude, latitude] the dots begin from, e.g. a factory"}},
    "required": ["country", "folder"]}}


def schemas():
    return [{"name": "map_" + n, "description": t["help"], "input_schema": {"type": "object", "properties": t["params"], "required": t["required"], "additionalProperties": False}} for n, t in TOOLS.items()]


def check(name, given):
    """The options with defaults filled in, or a clear message."""
    t = TOOLS.get(name.removeprefix("map_"))
    if not t:
        raise ValueError(f"no tool called {name}. Use {', '.join(TOOLS)}")
    if extra := [k for k in given if k not in t["params"]]:
        raise ValueError(f"{name} has no option {', '.join(extra)}. It takes: {', '.join(t['params'])}")
    if missing := [k for k in t["required"] if not given.get(k)]:
        raise ValueError(f"{name} needs {', '.join(missing)}")
    return {k: given.get(k, p.get("default")) for k, p in t["params"].items()}
