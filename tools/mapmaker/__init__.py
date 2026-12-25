"""Make country maps for videos. Made to be called by agents.

    import mapmaker
    mapmaker.call("make", {"country": "India", "folder": "videos/x/assets/maps", "dots": 1107, "start": [80.27, 13.08]})
"""
from pathlib import Path

from . import maps
from .maps import MapError
from .tools import check, schemas

__version__ = "1.0.0"
__all__ = ["call", "guide", "schemas", "MapError"]


def guide():
    return (Path(__file__).parent / "guide.md").read_text(encoding="utf-8")


def call(name, options=None):
    """Never raises. Returns {"ok": true, ...} or {"ok": false, "error": ...}."""
    try:
        return getattr(maps, name.removeprefix("map_"))(**check(name, options or {}))
    except Exception as e:
        return {"ok": False, "error": str(e) or type(e).__name__}
