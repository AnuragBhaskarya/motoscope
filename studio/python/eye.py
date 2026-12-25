"""Follows the viewer's eye through a video: python eye.py videos/<name>. Reads review/sight.json (from `check`), writes review/eye.jpg, prints JSON.
The eye goes to what is new, big and bright; else to the largest words; else to the bike; else to the middle. This is a rule of thumb, not eye tracking."""
import json, sys
from pathlib import Path
import cv2, numpy as np

video = Path(sys.argv[1]); d = json.loads((video / "review/sight.json").read_text()); fps, every = d["fps"], d["every"]
JUMP, LOST, RIVALS = 980, .5, 760  # px of 1920: a jump this long at a change of picture; seconds without anything new; distance between two things that arrive together
scene = lambda t: next((s for s in d["scenes"] if s["start"] - .01 <= t < s["end"] - .01), d["scenes"][-1])
born, path, notes = {}, [], []
for f, v in d["frames"]:
    t = f / fps; s = scene(t)["id"]; now = []
    for b in v["boxes"]:
        k = (s, b["text"] or b.get("says")); born.setdefault(k, t); area = min(b["w"], 1700) * b["h"]; age = t - born[k]
        now.append({"k": k[1], "xy": (b["x"] + b["w"] / 2, b["y"] + b["h"] / 2), "area": area, "age": age, "pull": area ** .5 * b["o"] * (3 if age < .5 else 1.5 if age < 1.2 else 1), "words": bool(b["text"])})
    best = max(now, key=lambda x: x["pull"], default=None)
    if best is None or best["pull"] < 90: at, on = v.get("bike") or (960, 540), "bike" if v.get("bike") else "picture"
    else: at, on = best["xy"], best["k"]
    path.append((t, s, at, on))
    big = [x for x in now if x["age"] < .2 and x["words"] and x["area"] > 60000]
    for i, a in enumerate(big):
        for b in big[i + 1:]:
            if np.hypot(a["xy"][0] - b["xy"][0], a["xy"][1] - b["xy"][1]) > RIVALS and t > .2: notes.append({"at": round(t, 1), "scene": s, "what": f'"{a["k"]}" and "{b["k"]}" arrive together, far apart. Let one come first.'})
for a, b in zip(path, path[1:]):
    far = np.hypot(b[2][0] - a[2][0], b[2][1] - a[2][1])
    if a[1] != b[1] and far > JUMP and "picture" not in (a[3], b[3]): notes.append({"at": round(b[0], 1), "scene": b[1], "what": f'The eye must jump {round(far / 19.2)}% of the screen, from "{a[3]}" to "{b[3]}", as the picture changes. Put them nearer each other, or move something across to lead the eye.'})
seen = set(); notes = [n for n in notes if not ((n["scene"], n["what"][:24]) in seen or seen.add((n["scene"], n["what"][:24])))]
frames, W, H, cols = video / "review/frames", 384, 216, 5; tiles = []
for s in d["scenes"]:
    mine = [(i, p) for i, p in enumerate(path) if p[1] == s["id"]]
    if not mine: continue
    im = cv2.imread(str(frames / f"tmp{mine[min(len(mine) - 1, int(len(mine) * .7))][0]:04d}.jpg")); im = (cv2.resize(im, (W, H)) * .6).astype(np.uint8); pts = [tuple(int(c * W / 1920) for c in p[2]) for _, p in mine]
    for a, b in zip(pts, pts[1:]): cv2.line(im, a, b, (90, 200, 255), 2, cv2.LINE_AA)
    cv2.circle(im, pts[0], 7, (90, 230, 90), -1, cv2.LINE_AA); cv2.circle(im, pts[-1], 7, (70, 70, 255), -1, cv2.LINE_AA); cv2.putText(im, f'{s["start"]:.1f} {s["id"]}', (6, 16), 0, .45, (0, 255, 255), 1, cv2.LINE_AA)
    if any(n["scene"] == s["id"] for n in notes): cv2.rectangle(im, (1, 1), (W - 2, H - 2), (60, 60, 255), 3)
    tiles.append(im)
tiles += [np.zeros((H, W, 3), np.uint8)] * (-len(tiles) % cols); cv2.imwrite(str(video / "review/eye.jpg"), np.vstack([np.hstack(tiles[i:i + cols]) for i in range(0, len(tiles), cols)]), [1, 88])
print(json.dumps({"look_at": notes, "picture": str(video / "review/eye.jpg"), "meaning": "green: where the eye starts, red: where it ends"}, ensure_ascii=False))
