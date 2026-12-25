"""Downloading, comparing and showing pictures."""
import io
import math

import numpy as np
import requests
from PIL import Image, ImageDraw, ImageFile, ImageFont, ImageOps

from .common import PicError

HEADERS = {"User-Agent": "picfinder/1.0",
           "Accept": "image/avif,image/webp,image/png,image/jpeg,*/*;q=0.8"}
MOST = 40_000_000  # bytes


# one set of open connections for every download, which saves most of the time on small pictures
WEB = requests.Session()
for scheme in ("https://", "http://"):
    WEB.mount(scheme, requests.adapters.HTTPAdapter(pool_connections=40, pool_maxsize=16))


def fetch(url, patience=12, **options):
    """Open a link. A server can have several addresses, some of them dead, so each gets only a moment to connect."""
    return WEB.get(url, timeout=(2, patience), **options)


def download(url):
    with fetch(url, 20, headers=HEADERS, stream=True) as r:
        if r.status_code != 200:
            raise PicError(f"the picture's site answered {r.status_code}")
        data = bytearray()
        for part in r.iter_content(1 << 16):
            data += part
            if len(data) > MOST:
                raise PicError("the picture is too large")
        return bytes(data)


def open_image(data):
    """Read bytes or a file, turned upright. Keeps transparency only if there is some."""
    try:
        im = Image.open(io.BytesIO(data) if isinstance(data, bytes) else data)
        im.load()
    except Exception:
        raise PicError("that is not a picture that can be read")
    im = ImageOps.exif_transpose(im)
    if "A" in im.getbands() or "transparency" in im.info:
        im = im.convert("RGBA")
        if im.getchannel("A").getextrema()[0] < 250:
            return im
    return im.convert("RGB")


def peek(data):
    """The size of a picture and a small copy, without unpacking a large JPEG in full."""
    im = Image.open(io.BytesIO(data))
    size = im.size
    if im.getexif().get(274, 1) >= 5:  # stored on its side
        size = size[::-1]
    if im.format == "JPEG":
        im.draft("RGB", (960, 960))
        im = ImageOps.exif_transpose(im).convert("RGB")
    else:
        im = open_image(data)
    im.thumbnail((480, 480))
    return size, im


def size_of(url):
    """The size of a picture, from only the start of the file."""
    try:
        parser = ImageFile.Parser()
        with fetch(url, 10, headers=HEADERS, stream=True) as r:
            for n, part in enumerate(r.iter_content(16384) if r.ok else ()):
                parser.feed(part)
                if parser.image:
                    return parser.image.size
                if n > 12:
                    break
    except Exception:
        pass


def is_cutout(im):
    """True for a really transparent picture, not just one with rounded corners."""
    return im.mode == "RGBA" and float((np.asarray(im.getchannel("A")) < 20).mean()) > 0.08


def on_colour(im, colour):
    if im.mode != "RGBA":
        return im.convert("RGB")
    base = Image.new("RGB", im.size, colour)
    base.paste(im, (0, 0), im)
    return base


def fingerprint(im):
    """64 bits describing a picture, which survive resizing."""
    grey = np.asarray(ImageOps.grayscale(on_colour(im, "white")).resize((9, 8), Image.BILINEAR), dtype=int)
    bits = (grey[:, 1:] > grey[:, :-1]).flatten()
    return f"{int(''.join('1' if b else '0' for b in bits), 2):016x}"


def distance(a, b):
    return bin(int(a, 16) ^ int(b, 16)).count("1")


def background(im):
    """transparent, plain or busy, judged by the picture's border."""
    if is_cutout(im):
        return "transparent"
    small = np.asarray(im.convert("RGB").resize((64, 64)), dtype=float)
    edge = np.concatenate([small[:3].reshape(-1, 3), small[-3:].reshape(-1, 3), small[:, :3].reshape(-1, 3),
                           small[:, -3:].reshape(-1, 3)])
    near = np.abs(edge - np.median(edge, axis=0)).max(axis=1) < 22
    return "plain" if near.mean() > 0.85 else "busy"


def grid(cells, path, columns=3, w=320, h=260):
    """Save labelled pictures as one image. Transparent parts show as pink."""
    columns = min(columns, len(cells))
    sheet = Image.new("RGB", (columns * w, math.ceil(len(cells) / columns) * h), (20, 20, 22))
    draw, font = ImageDraw.Draw(sheet), ImageFont.load_default(size=17)
    for i, (label, im) in enumerate(cells):
        x, y = i % columns * w, i // columns * h
        im = on_colour(im, (235, 60, 200))
        im.thumbnail((w - 4, h - 4))
        sheet.paste(im, (x + (w - im.width) // 2, y + (h - im.height) // 2))
        draw.rectangle((x, y, x + draw.textlength(label, font=font) + 10, y + 23), fill="black")
        draw.text((x + 5, y + 1), label, fill="yellow", font=font)
    path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(path, quality=88)
    return str(path)
