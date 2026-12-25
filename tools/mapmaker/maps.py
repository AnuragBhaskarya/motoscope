"""Turns public border data into a small map file for one country, with the world around it."""
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

DATA = Path(__file__).resolve().parent / "data"
# Borders are drawn differently in different countries. A video about India must use India's own view of its borders.
VIEWS = {"ind": "countries-ind.geojson"}
SOURCE = {"source": "https://github.com/nvkelso/natural-earth-vector", "license": "Natural Earth, public domain", "scale": "1:10m"}


class MapError(Exception):
    pass


def load(view):
    f = DATA / VIEWS.get(view, "")
    if view not in VIEWS or not f.is_file():
        raise MapError(f'There are no borders for the view "{view}". Ready: {", ".join(v for v, n in VIEWS.items() if (DATA / n).is_file()) or "none"}. README.md says how to add one.')
    return json.loads(f.read_text())["features"]


def rings(feature):
    g = feature["geometry"]
    return [np.array(p[0], float)[:, :2] for p in (g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]])]


def simplify(p, tol):
    """Ramer-Douglas-Peucker: drops points that move the line by less than `tol` degrees."""
    keep, todo = np.zeros(len(p), bool), [(0, len(p) - 1)]
    keep[[0, -1]] = True
    while todo:
        a, b = todo.pop()
        if b - a < 2:
            continue
        d, m = p[b] - p[a], p[a + 1:b] - p[a]
        n = np.hypot(*d)
        dist = np.hypot(*m.T) if n < 1e-9 else np.abs(d[0] * m[:, 1] - d[1] * m[:, 0]) / n
        k = int(dist.argmax())
        if dist[k] > tol:
            keep[a + 1 + k] = True
            todo += [(a, a + 1 + k), (a + 1 + k, b)]
    return p[keep]


def area(p):
    x, y = p[:, 0] * np.cos(np.radians(p[:, 1].mean())), p[:, 1]
    return abs(np.dot(x, np.roll(y, 1)) - np.dot(y, np.roll(x, 1))) / 2


def shorten(rs, tol, smallest):
    return [[[round(float(x), 3), round(float(y), 3)] for x, y in q] for r in rs if area(r) >= smallest and len(q := simplify(r, tol)) > 3]


def inside(rs, pts):
    """True for every [lon, lat] that lies in one of the rings."""
    hit = np.zeros(len(pts), bool)
    for r in rs:
        a, b = r, np.roll(r, -1, 0)
        for i in range(0, len(pts), 400):
            q = pts[i:i + 400]
            cross = (a[:, 1] > q[:, 1:2]) != (b[:, 1] > q[:, 1:2])
            with np.errstate(divide="ignore", invalid="ignore"):
                x = a[:, 0] + (q[:, 1:2] - a[:, 1]) * (b[:, 0] - a[:, 0]) / (b[:, 1] - a[:, 1])
            hit[i:i + 400] |= (cross & (q[:, :1] < x)).sum(1) % 2 == 1
    return hit


def spread(rs, n, start):
    """Exactly n evenly spaced points inside the country, nearest to `start` first. They show an amount, not where anything is."""
    main = [r for r in rs if area(r) > .02 * max(map(area, rs))]
    lo, hi = np.vstack(main).min(0), np.vstack(main).max(0)

    def grid(step):
        lat = np.arange(lo[1], hi[1], step * .866)
        g = [np.array([[x, a] for x in np.arange(lo[0] + (i % 2) * step / 2 / np.cos(np.radians(a)), hi[0], step / np.cos(np.radians(a)))]).reshape(-1, 2)
             for i, a in enumerate(lat)]
        g = np.vstack(g)
        return g[inside(main, g)]

    small, big = .02, 8.
    for _ in range(30):
        mid = (small + big) / 2
        if len(grid(mid)) >= n:
            small = mid
        else:
            big = mid
    p = grid(small)
    s = np.array(start if start is not None else p.mean(0))
    d = np.hypot((p[:, 0] - s[0]) * np.cos(np.radians(s[1])), p[:, 1] - s[1])
    order = np.argsort(d)
    extra = len(p) - n  # leave out a few, spread over the whole list, never all from one side
    if extra > 0:
        order = np.delete(order, np.linspace(0, len(order) - 1, extra + 2).astype(int)[1:-1])
    return [[round(float(x), 3), round(float(y), 3)] for x, y in p[order]]


def make(country, folder, view="ind", dots=0, start=None):
    """Write <folder>/<country>.json and a check image, and say where they are."""
    folder = Path(folder).expanduser()
    all_ = load(view)
    by = {str(f["properties"].get(k, "")).lower(): f for f in all_ for k in ("ADMIN", "NAME", "ADM0_A3", "NAME_EN")}
    f = by.get(country.strip().lower())
    if f is None:
        near = sorted({x["properties"]["ADMIN"] for x in all_ if country.strip().lower()[:3] in x["properties"]["ADMIN"].lower()})
        raise MapError(f'There is no country "{country}".' + (f" Did you mean {', '.join(near[:6])}?" if near else ""))
    target = rings(f)
    big = max(target, key=area)
    lo, hi = big.min(0), big.max(0)
    span = float(max(hi - lo))
    world, close = [], []
    for x in all_:
        if x is f:
            continue
        for r in rings(x):
            near = (r.max(0) > lo - span * .8).all() and (r.min(0) < hi + span * .8).all()
            if near:
                close.append(r)
            else:
                world.append(r)
    out = {"country": f["properties"]["ADMIN"], "view": view, **SOURCE, "center": [round(float(v), 3) for v in (lo + hi) / 2], "span": round(span, 2),
           "target": shorten(target, span / 1500, span * span / 40000), "near": shorten(close, span / 500, span * span / 6000), "world": shorten(world, .35, 1.2)}
    if dots:
        out["dots"] = spread(target, dots, start)
    if start is not None:
        out["start"] = list(start)
    folder.mkdir(parents=True, exist_ok=True)
    name = f["properties"]["ADMIN"].lower().replace(" ", "-")
    path, image = folder / f"{name}.json", folder / f"{name}-check.jpg"
    path.write_text(json.dumps(out, separators=(",", ":")))
    picture(out, image)
    return {"ok": True, "file": str(path), "check_image": str(image), "country": out["country"], "borders_as_seen_by": view, "dots": len(out.get("dots", [])),
            "kilobytes": path.stat().st_size // 1024, **SOURCE}


def picture(m, path, size=900):
    im = Image.new("RGB", (size, size), (12, 14, 18))
    d = ImageDraw.Draw(im)
    k = size / m["span"] / 1.25
    to = lambda r: [((x - m["center"][0]) * k * np.cos(np.radians(m["center"][1])) + size / 2, size / 2 - (y - m["center"][1]) * k) for x, y in r]
    for key, fill, line in (("near", (28, 30, 36), (60, 62, 70)), ("target", (110, 58, 26), (240, 150, 80))):
        for r in m[key]:
            d.polygon(to(r), fill=fill, outline=line)
    for x, y in to(m.get("dots", [])):
        d.ellipse((x - 2, y - 2, x + 2, y + 2), fill=(255, 235, 210))
    if m.get("start"):
        x, y = to([m["start"]])[0]
        d.ellipse((x - 8, y - 8, x + 8, y + 8), outline=(255, 60, 60), width=3)
    im.save(path, quality=88)
