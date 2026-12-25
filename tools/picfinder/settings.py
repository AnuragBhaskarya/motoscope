"""Where data lives.

Looked up in this order: arguments, the PICFINDER_HOME variable, a picfinder.toml file in the
current folder or any folder above it, the picfinder.toml in this module's own folder, then the
user's data folder.
"""
import os
import tomllib
from dataclasses import dataclass
from pathlib import Path

from .common import PicError

NAMES = ("home", "cache", "models", "database")


@dataclass(frozen=True)
class Settings:
    home: Path
    cache: Path      # searches and preview images; safe to delete
    models: Path     # the background removal model, downloaded on first use
    database: Path   # where every saved picture came from: back this up


def user_folder():
    if os.name == "nt":
        base = os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local"
    else:
        base = os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share"
    return Path(base) / "picfinder"


def config_file():
    here = Path.cwd()
    return next((f for d in (here, *here.parents, Path(__file__).resolve().parent)
                 if (f := d / "picfinder.toml").is_file()), None)


def load(**given):
    given = {k: v for k, v in given.items() if v is not None}
    values, base = {}, Path.cwd()
    if "home" not in given and os.environ.get("PICFINDER_HOME"):
        given["home"] = os.environ["PICFINDER_HOME"]
    if "home" not in given and (path := config_file()):
        try:
            values = tomllib.loads(path.read_text())
        except tomllib.TOMLDecodeError as e:
            raise PicError(f"{path}: {e}")
        base = path.parent  # paths in the file are relative to the file
    for name in (*values, *given):
        if name not in NAMES:
            raise PicError(f"unknown setting: {name}. Use {', '.join(NAMES)}")

    def folder(name, default):
        if name in given:
            return Path(given[name]).expanduser().resolve()
        return (base / Path(values[name]).expanduser()).resolve() if name in values else default

    home = folder("home", base if values else user_folder())
    return Settings(home, *(folder(n, home / n) for n in ("cache", "models")),
                    folder("database", home / "library.db"))
