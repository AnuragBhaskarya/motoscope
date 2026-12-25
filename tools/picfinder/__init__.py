"""Find bike pictures and cut out their backgrounds. Made to be called by agents.

    from picfinder import PicFinder

    pics = PicFinder()
    found = pics.find(bike="Bimota Tesi H2")
    pic = pics.save(found["pics"][0]["pick"], no_bg=True)

For an agent loop, pass pics.schemas() to the model and its tool calls to pics.call(name, input).
"""
from importlib.resources import files

from .common import PicError
from .finder import Finder
from .settings import load
from .tools import TOOLS, lookup, schemas

__version__ = "1.0.0"
__all__ = ["PicFinder", "PicError", "guide"]


def guide():
    """Instructions to put in an agent's prompt."""
    return files(__name__).joinpath("guide.md").read_text(encoding="utf-8")


class PicFinder:
    """Every tool is also a method, such as find, save and get. Methods raise PicError."""

    def __init__(self, home=None, **settings):
        self.settings = load(home=home, **settings)
        self._finder = Finder(self.settings)

    def run(self, tool, **options):
        tool = lookup(tool)
        return getattr(self._finder, tool.method)(tool.options(options))

    def call(self, tool, options=None):
        """For agent loops: never raises. Returns {"ok": true, ...} or {"ok": false, "error": ...}."""
        try:
            return {"ok": True, **self.run(tool, **(options or {}))}
        except Exception as e:
            return {"ok": False, "error": str(e) or type(e).__name__, **getattr(e, "details", {})}

    @staticmethod
    def schemas(style="anthropic"):
        return schemas(style)


def _method(tool):
    first = [p.name for p in tool.params if p.positional]

    def method(self, *args, **options):
        if len(args) > len(first):
            raise TypeError(f"{tool.name} takes at most {len(first)} unnamed argument")
        return self.run(tool.name, **dict(zip(first, args)), **options)

    method.__name__ = tool.name
    method.__doc__ = tool.help + "\n\n" + "\n".join(f"{p.name}: {p.help}" for p in tool.params)
    return method


for _tool in TOOLS.values():
    setattr(PicFinder, _tool.name, _method(_tool))
