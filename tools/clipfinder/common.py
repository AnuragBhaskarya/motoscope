"""Small helpers shared by every part."""
import math
import re
import subprocess
import sys


class ClipError(Exception):
    def __init__(self, message, **details):
        super().__init__(message)
        self.details = details


def log(msg):
    print(msg, file=sys.stderr, flush=True)


def run(cmd):
    try:
        p = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, stdin=subprocess.DEVNULL)
    except FileNotFoundError:
        raise ClipError(f"{cmd[0]} is not installed or not on PATH")
    if p.returncode:
        raise ClipError(f"{cmd[0]} failed: {p.stderr.strip()[-400:]}")
    return p


def seconds(v):
    """Accept 125, 125.5, 2:05 or 1:02:05."""
    try:
        total = 0.0
        for part in str(v).split(":"):
            total = total * 60 + float(part)
    except ValueError:
        raise ValueError(f"bad time: {v}")
    if not math.isfinite(total) or total < 0:
        raise ValueError(f"bad time: {v}")
    return total


def positive(v):
    n = seconds(v)
    if n <= 0:
        raise ValueError("must be above 0")
    return n


def count(v):
    n = int(v)
    if n < 1:
        raise ValueError("must be 1 or more")
    return n


def size(v):
    if isinstance(v, (tuple, list)):
        v = f"{v[0]}x{v[1]}"
    m = re.fullmatch(r"(\d+)x(\d+)", v)
    if not m or int(m[1]) < 2 or int(m[2]) < 2:
        raise ValueError("size must look like 1920x1080")
    return int(m[1]) // 2 * 2, int(m[2]) // 2 * 2


def clock(t):
    return f"{int(t) // 60}:{t % 60:04.1f}"


def slug(s, n=40):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:n].strip("-") or "clip"
