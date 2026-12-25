"""Small helpers shared by every part."""
import re
import sys


class PicError(Exception):
    """Reaches an agent as {"ok": false, "error": message, **details}."""

    def __init__(self, message, **details):
        super().__init__(message)
        self.details = details


def log(msg):
    print(msg, file=sys.stderr, flush=True)


def count(v):
    n = int(v)
    if n < 1:
        raise ValueError("must be 1 or more")
    return n


def slug(s, n=40):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:n].strip("-") or "pic"
