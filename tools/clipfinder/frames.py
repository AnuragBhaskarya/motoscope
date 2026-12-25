"""Getting single frames, checking them, and laying them out in a grid."""
import math
import subprocess
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO

from PIL import Image, ImageDraw, ImageFont

from . import guards
from .common import ClipError, clock, log
from .sources import fetch

STREAMS = threading.Semaphore(4)  # YouTube refuses frames when too many are requested at once


def grab(info, t, width=320):
    """One frame, by seeking into the file or stream. None if it fails or takes too long."""
    cmd = ["ffmpeg", "-v", "error", *net(info), "-ss", f"{t:.2f}", "-i", info["url"],
           "-frames:v", "1", "-vf", f"scale={width}:-2", "-f", "image2pipe", "-c:v", "mjpeg", "-"]
    try:
        p = subprocess.run(cmd, capture_output=True, stdin=subprocess.DEVNULL,
                           timeout=30 if info["local"] else 10)
    except subprocess.TimeoutExpired:
        return None
    return Image.open(BytesIO(p.stdout)).convert("RGB") if p.stdout else None


def net(info):
    if info["local"]:
        return []
    # new YouTube links are refused for the first few seconds
    time.sleep(min(20, max(0, (info.get("ready_at") or 0) + 0.5 - time.time())))
    heads = "".join(f"{k}: {v}\r\n" for k, v in info["headers"].items())
    return ["-headers", heads, "-reconnect", "1", "-reconnect_streamed", "1",
            "-rw_timeout", "20000000"]


def board_step(fps):
    """Seconds between storyboard frames. YouTube takes one every 1, 2, 5 or 10 seconds, but the
    reported rate is an average that drifts by many seconds in long videos."""
    reported = 1 / fps
    whole = min((1, 2, 5, 10), key=lambda n: abs(n - reported))
    return whole if abs(whole - reported) <= 0.15 * whole else reported


def frames(info, start, end, limit):
    """[(time, image)] between start and end, evenly thinned to at most limit."""
    end = min(end, info["duration"] or end)
    if end <= start:
        raise ClipError(f"start is past the end of the video ({info['duration']}s)")
    b = info["storyboard"]
    if b:
        step, per = board_step(b["fps"]), b["rows"] * b["columns"]
        last = min(int(info["duration"] / step), len(b["pages"]) * per - 1)
        ids = list(range(min(int(start / step), last), min(math.ceil(end / step), last) + 1))
        ids = thin(ids, limit)
        pages = sorted({i // per for i in ids})
        with ThreadPoolExecutor(4) as pool:
            sheets = dict(zip(pages, pool.map(
                lambda n: Image.open(BytesIO(fetch(b["pages"][n]))).convert("RGB"), pages)))
        out = []
        for i in ids:
            row, col = divmod(i % per, b["columns"])
            x, y = col * b["width"], row * b["height"]
            sheet = sheets[i // per]
            if x + b["width"] <= sheet.width and y + b["height"] <= sheet.height:
                out.append((i * step, sheet.crop((x, y, x + b["width"], y + b["height"]))))
        return out
    n = min(limit, max(1, math.ceil(end - start)))
    times = [start + (end - start) * (i + 0.5) / n for i in range(n)]
    with ThreadPoolExecutor(3) as pool:
        return [(t, im) for t, im in zip(times, pool.map(lambda t: grab(info, t), times)) if im]


def thin(items, limit):
    if len(items) <= limit:
        return items
    return [items[int(i * len(items) / limit)] for i in range(limit)]


def grid(shots, path, columns=4):
    """Save labelled frames as one image."""
    if not shots:
        raise ClipError("no frames available")
    w = 320
    shots = [(label, im.resize((w, max(1, round(im.height * w / im.width))))) for label, im in shots]
    h = max(im.height for _, im in shots)
    columns = min(columns, len(shots))
    sheet = Image.new("RGB", (columns * w, math.ceil(len(shots) / columns) * h))
    draw, font = ImageDraw.Draw(sheet), ImageFont.load_default(size=18)
    for i, (label, im) in enumerate(shots):
        x, y = i % columns * w, i // columns * h
        sheet.paste(im, (x, y))
        label = label if isinstance(label, str) else clock(label)
        draw.rectangle((x, y, x + draw.textlength(label, font=font) + 10, y + 24), fill="black")
        draw.text((x + 5, y + 1), label, fill="yellow", font=font)
    path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(path, quality=88)
    return str(path)


def clean_frames(info, start, end, limit):
    return [(t, im) for t, im in frames(info, max(0, start), end, limit) if guards.usable(im)]


def confirm(info, shots):
    """Recheck preview frames in HD, where distant presenters become visible."""
    with ThreadPoolExecutor(4) as pool:
        hd = list(pool.map(lambda f: grab(info, f[0], 1280), shots))
    return [(t, im) for (t, _), im in zip(shots, hd) if im and guards.usable(im)]


def verify(info, t):
    """The frame in HD if it is clean, otherwise None. Frames that cannot be checked are not used."""
    im = None
    for _ in range(2):
        with STREAMS:
            began = time.time()
            im = grab(info, t, 1280)
        if im or time.time() - began > 8:  # refused quickly: try once more. Slow: move on
            break
        time.sleep(1)
    return im if im and guards.usable(im) else None


def nearby_clean_times(info, at, reach=30):
    try:
        got = clean_frames(info, at - reach, at + reach, 12)
        got = confirm(info, sorted(got, key=lambda f: abs(f[0] - at))[:6])
    except Exception as e:
        log(f"could not look for other times: {e}")
        return []
    return [clock(t) for t, _ in sorted(got, key=lambda f: abs(f[0] - at))[:5]]
