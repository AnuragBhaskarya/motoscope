"""Used by `studio.mjs joins`: python joins.py <folder of frames> <sheet.jpg> <fps> <join frame numbers...>
One row per join. Says so when the picture stalls just before or just after the change."""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

d, sheet, fps, joins = Path(sys.argv[1]), sys.argv[2], float(sys.argv[3]), [int(x) for x in sys.argv[4:]]
rows, out = [], []
for j in joins:
    fs = sorted(d.glob(f"{j:05d}-*.jpg"), key=lambda p: int(p.stem.split("-")[1])); n = [int(p.stem.split("-")[1]) for p in fs]
    ims = [Image.open(p).convert("RGB") for p in fs]; g = [np.asarray(i.convert("L").resize((192, 108), Image.BOX), np.float32) for i in ims]
    q = [0] + [float(np.abs(b - a).mean()) for a, b in zip(g, g[1:])]; k = n.index(j); before = q[1:k]; peak = max(before[:-1] or [0])
    bad = []
    if peak > 5 and before[-1] < .35 * peak and q[k] > 2.5 * before[-1]: bad.append("the move stops before the change")
    if max(q[k - 1:k + 2]) > 15 and max(q[k - 1:k + 2]) > 3 * max(q[k - 3], q[k + 2], .1): bad.append("hard cut")
    if any(v < .08 for v in q[k + 1:]): bad.append("frozen frame after the change")
    out.append({"at": round(j / fps, 2), "movement": " ".join(f"{v:.1f}" for v in q[1:k]) + " | " + " ".join(f"{v:.1f}" for v in q[k:]), "problems": bad}); rows.append((j, ims[::2]))
W, H = 240, 135; s = Image.new("RGB", (W * max(len(r[1]) for r in rows), (H + 4) * len(rows))); p = ImageDraw.Draw(s)
for y, (j, ims) in enumerate(rows):
    for x, im in enumerate(ims): s.paste(im.resize((W, H), Image.LANCZOS), (x * W, y * (H + 4)))
    p.text((4, y * (H + 4) + 3), f"{j / fps:.2f} s", fill="yellow", stroke_width=2, stroke_fill="black")
s.save(sheet, quality=88); print(json.dumps({"ok": not any(o["problems"] for o in out), "joins": out, "sheet": sheet}))
