"""Where data lives, and default output settings.

Looked up in this order: arguments, the CLIPFINDER_HOME variable, a clipfinder.toml file in the
current folder or any folder above it, the clipfinder.toml in this module's own folder, then the
user's data folder.
"""
import os
import tomllib
from dataclasses import dataclass
from pathlib import Path

from .common import ClipError, count, size

NAMES = ("home", "cache", "database", "size", "fps")


@dataclass(frozen=True)
class Settings:
    home: Path
    cache: Path      # search results, captions and preview images; safe to delete
    database: Path   # the clip library: back this up
    size: tuple = (1920, 1080)
    fps: int = 30


def user_folder():
    if os.name == "nt":
        base = os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local"
    else:
        base = os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share"
    return Path(base) / "clipfinder"


def config_file():
    here = Path.cwd()
    return next((f for d in (here, *here.parents, Path(__file__).resolve().parent) if (f := d / "clipfinder.toml").is_file()), None)


def load(**given):
    given = {k: v for k, v in given.items() if v is not None}
    values, base = {}, Path.cwd()
    if "home" not in given and os.environ.get("CLIPFINDER_HOME"):
        given["home"] = os.environ["CLIPFINDER_HOME"]
    if "home" not in given and (path := config_file()):
        try:
            values = tomllib.loads(path.read_text())
        except tomllib.TOMLDecodeError as e:
            raise ClipError(f"{path}: {e}")
        base = path.parent  # paths in the file are relative to the file
    for name in (*values, *given):
        if name not in NAMES:
            raise ClipError(f"unknown setting: {name}. Use {', '.join(NAMES)}")

    def folder(name, default):
        if name in given:
            return Path(given[name]).expanduser().resolve()
        return (base / Path(values[name]).expanduser()).resolve() if name in values else default

    home = folder("home", base if values else user_folder())
    pick = {**values, **given}
    try:
        return Settings(home, folder("cache", home / "cache"),
                        folder("database", home / "library.db"), size(pick.get("size", (1920, 1080))),
                        count(pick.get("fps", 30)))
    except ValueError as e:
        raise ClipError(f"bad setting: {e}")
