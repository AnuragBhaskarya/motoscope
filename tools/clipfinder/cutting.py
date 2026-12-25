"""Downloading a few seconds, finding the shot in them, and encoding the clip."""
import json
import re
from pathlib import Path

from . import guards
from .common import ClipError, run, slug
from .frames import grab, net



def download_window(info, start, length, out, fps):
    # temporary copy: fast and near-lossless, the final encode sets the quality
    run(["ffmpeg", "-y", "-v", "error", *net(info), "-ss", f"{start:.3f}", "-i", info["url"],
         "-t", f"{length:.3f}", "-map", "0:v:0", "-an", "-vf", f"fps={fps}", "-c:v", "libx264",
         "-preset", "ultrafast", "-crf", "12", "-pix_fmt", "yuv420p", out])


def media_length(path):
    d = json.loads(run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json",
                        path]).stdout)
    return float(d.get("format", {}).get("duration") or 0)


def scene_cuts(path):
    p = run(["ffmpeg", "-v", "info", "-i", path, "-vf",
             "scale=320:-2,select='gt(scene,0.25)',showinfo", "-f", "null", "-"])
    return [float(t) for t in re.findall(r"pts_time:([\d.]+)", p.stderr)]


def pick_shot(cuts, total, target, shortest, longest):
    """Choose the shot at target, even if it is a bit short, or else the nearest long enough one.
    Returns (start, end, clean, on_target)."""
    edges = [0.0, *cuts, total]
    shots = [(a + (0.07 if a else 0), b - (0.07 if b < total else 0)) for a, b in zip(edges, edges[1:])]
    here = [s for s, (a, b) in zip(shots, zip(edges, edges[1:]))
            if a <= target <= b and s[1] - s[0] >= min(1, shortest)]
    usable = here or [s for s in shots if s[1] - s[0] >= shortest]
    if not usable:
        length = min(longest, total)
        a = min(max(0, target - length / 2), total - length)
        return a, a + length, False, True
    a, b = min(usable, key=lambda s: max(s[0] - target, target - s[1], 0))
    if b - a > longest:
        a = min(max(a, target - longest / 3), b - longest)
        b = a + longest
    return a, b, True, bool(here)


def encode(raw, start, length, final, size_, fit, fps):
    w, h = size_
    shape = (f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h}" if fit == "crop" else
             f"scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2")
    run(["ffmpeg", "-y", "-v", "error", "-ss", f"{start:.3f}", "-i", raw, "-t", f"{length:.3f}",
         "-vf", f"{shape},setsar=1,fps={fps}", "-an", "-c:v", "libx264", "-preset", "fast",
         "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", final])


def out_path(folder, label, video, start):
    folder = Path(folder).expanduser().resolve()
    folder.mkdir(parents=True, exist_ok=True)
    return folder / f"{slug(label or 'clip')}-{slug(video, 20)}-{int(start * 10)}.mp4"


def fingerprints(path, start=0, length=None):
    length = length or media_length(path)
    shots = [grab({"url": str(path), "local": True}, start + length * f) for f in (0.2, 0.5, 0.8)]
    if not all(shots):
        raise ClipError("could not read frames from the clip")
    return json.dumps([guards.fingerprint(im) for im in shots])
