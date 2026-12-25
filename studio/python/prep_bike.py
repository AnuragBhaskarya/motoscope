"""Make the layers a bike rig needs: python prep_bike.py videos/<name> <bike-id>. Also makes the shared stage textures."""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

video, bike = Path(sys.argv[1]), sys.argv[2]
rig = json.loads((video / f"bikes/{bike}.json").read_text())
out = video / "bikes" / bike
out.mkdir(exist_ok=True)
src = Image.open(video / rig["cutout"]).convert("RGBA")
assert list(src.size) == rig["size"], f"rig size {rig['size']} but cutout is {src.size}"

up = 1 if src.width >= 1400 else 2  # small pictures are doubled; a wide one is already sharp enough
px = (rig["points"]["front_axle"][0] - rig["points"]["rear_axle"][0]) * up / 600  # picture pixels per stage unit
odd = lambda n: max(3, int(round(n)) | 1)
# Resampled with colour multiplied by alpha so edges get no pale fringe.
a = np.asarray(src).astype(np.float32) / 255
pre = np.dstack([a[..., :3] * a[..., 3:], a[..., 3:]])
big = np.dstack([np.asarray(Image.fromarray(pre[..., i]).resize((src.width * up, src.height * up), Image.LANCZOS)) for i in range(4)])
al = np.clip(big[..., 3:], 0, 1)
rgb = np.clip(big[..., :3] / np.maximum(al, .02), 0, 1)
if not (up == 1): al = np.clip((al - .12) / .80, 0, 1)
im = Image.fromarray((np.dstack([rgb, al]) * 255).astype(np.uint8), "RGBA")
sharp = (im.convert("RGB").filter(ImageFilter.UnsharpMask(2.2, 60, 2)) if up == 2 else im.convert("RGB")).convert("RGBA")
sharp.putalpha(im.getchannel("A").filter(ImageFilter.GaussianBlur(.6 if up == 1 else 0)))
sharp.save(out / "bike.png")

pad = round(30 * px)  # the stage expects 30 units of room around the bike
A = Image.new("L", (im.width + pad * 2, im.height + pad * 2))
A.paste(im.getchannel("A"), (pad, pad))
solid = A.filter(ImageFilter.MaxFilter(3))
edge = np.clip(np.asarray(solid.filter(ImageFilter.GaussianBlur(.8 * px)), np.float32) - np.asarray(solid.filter(ImageFilter.MinFilter(odd(3.5 * px))), np.float32), 0, 255)
halo = np.asarray(solid.filter(ImageFilter.GaussianBlur(8 * px)), np.float32) * .35
top = np.linspace(1, .25, A.height)[:, None]
rim = np.maximum(edge, halo * (1 - np.asarray(A, np.float32) / 255)) * top
c = np.zeros((A.height, A.width, 4), np.uint8); c[..., :3] = (255, 176, 104); c[..., 3] = np.clip(rim, 0, 255)
Image.fromarray(c, "RGBA").save(out / "rim.png")

def part(outline, soft, file):
    """A part on its own, so the stage can lift it out of the bike."""
    m = Image.new("L", (im.width * 2, im.height * 2)); ImageDraw.Draw(m).polygon([(x * up * 2, y * up * 2) for x, y in outline], fill=255)
    m = m.resize(im.size, Image.LANCZOS).filter(ImageFilter.GaussianBlur(soft)) if soft < 3 else plain(outline).filter(ImageFilter.GaussianBlur(soft))
    e = sharp.copy(); e.putalpha(Image.fromarray((np.asarray(m, np.float32) * np.asarray(im.getchannel("A"), np.float32) / 255).astype(np.uint8))); e.save(out / file)
def plain(outline): m = Image.new("L", im.size); ImageDraw.Draw(m).polygon([(x * up, y * up) for x, y in outline], fill=255); return m
part(rig["engine_mask"], 3, "engine.png")
for name, outline in rig.get("part_masks", {}).items(): part(outline, 1, f"part-{name}.png")

shared = Path(__file__).parent.parent / "assets"
if not (shared / "wall.jpg").exists():
    r = np.random.default_rng(7); W, H = 2600, 1300
    n = r.normal(0, 1, (H, W)).astype(np.float32)
    k = 90; n = np.cumsum(np.pad(n, ((0, 0), (k, 0)), mode="wrap"), 1); n = (n[:, k:] - n[:, :-k]) / k ** .5
    row = r.normal(0, 1, (H, 1)); v = 34 + n * 3.2 + row * 2.2
    for x in range(0, W, 520): v[:, x:x + 5] *= .35; v[:, x + 5:x + 7] *= 1.5
    v[::433] *= .45
    w = np.dstack([v * .98, v, v * 1.05]); Image.fromarray(np.clip(w, 0, 255).astype(np.uint8)).save(shared / "wall.jpg", quality=92)
    f = np.asarray(Image.fromarray(r.normal(0, 1, (75, 650)).astype(np.float32)).resize((W, 600), Image.BICUBIC)) * 5 + r.normal(0, 2.5, (600, W)) + 38
    Image.fromarray(np.clip(np.dstack([f, f * .98, f * .96]), 0, 255).astype(np.uint8)).save(shared / "floor.jpg", quality=92)
    g = r.normal(128, 34, (512, 512)); Image.fromarray(np.dstack([g, g, g, np.full_like(g, 255)]).clip(0, 255).astype(np.uint8), "RGBA").save(shared / "grain.png")
pts = rig["points"]; ppi = (pts["front_axle"][0] - pts["rear_axle"][0]) / rig["wheelbase_in"]
print(json.dumps({"ok": True, "pixels_per_inch": round(ppi, 2), "seat_in_from_picture": round((pts["ground"][1] - pts["seat"][1]) / ppi, 1)}))
