"""Fetches the clips and pictures of every video again, from where they first came from, and makes the layers from them. Run by setup.sh.
Git holds no media, only its records. The tools check that each one is still the same shot or picture. Files that are there are left alone."""
import json, shutil, sqlite3, subprocess, sys, tempfile, wave
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent; PY = str(ROOT / ".venv/bin/python"); lost = []
videos = [p.parent.parent for p in sorted(ROOT.glob("videos/*/assets/index.json")) if p.parent.parent.name != "setup-test"]
want = {}  # id -> every place that needs the file
for v in videos:
    for key, file in json.loads((v / "assets/index.json").read_text()).items(): want.setdefault(key, []).append(v / file)

def found(o):
    """Every answer inside a tool's result that names a file or an error."""
    if isinstance(o, dict):
        if ("clip" in o or "id" in o) and ("file" in o or "error" in o): yield o
        for x in o.values(): yield from found(x)
    elif isinstance(o, list):
        for x in o: yield from found(x)

with tempfile.TemporaryDirectory(dir=ROOT / "setup") as tmp:
    for tool, table, kind in (("clipfinder", "clips", "clip"), ("picfinder", "pics", "pic")):
        missing = []
        for key, places in want.items():
            if not key.startswith(kind + ":"): continue
            have = next((p for p in places if p.exists()), None)
            if not have: missing.append(key.split(":")[1]); continue
            for p in places:
                if not p.exists(): p.parent.mkdir(parents=True, exist_ok=True); shutil.copy(have, p)
        for again in range(2):  # a second try, because YouTube sometimes says no once
            if not missing: break
            r = subprocess.run([str(ROOT / f".venv/bin/{tool}"), "get", *missing, "--folder", tmp], capture_output=True, text=True); i = r.stdout.find("{")
            if i < 0: print(r.stderr[-300:]); continue
            for o in found(json.loads(r.stdout[i:])):
                key = o.get("clip") or o.get("id")
                if key not in missing: continue
                if "file" not in o: print(kind, key, o["error"]); continue
                for p in want[f"{kind}:{key}"]: p.parent.mkdir(parents=True, exist_ok=True); shutil.copy(o["file"], p)
                db = sqlite3.connect(ROOT / f"tools/{tool}/data/library.db"); db.execute(f"update {table} set file = ? where id = ?", (str(want[f'{kind}:{key}'][0]), key)); db.commit(); db.close()
                missing.remove(key); print("fetched", kind, key, flush=True)
        lost += [f"{kind}:{k}" for k in missing]

for v in videos:
    index = json.loads((v / "assets/index.json").read_text())
    for m in json.loads((v / "assets/made.json").read_text()) if (v / "assets/made.json").exists() else []:
        a, b = v / index[m["photo"]], v / index[m["cutout"]]
        if not (v / m["out"]).exists() and a.exists() and b.exists():
            r = subprocess.run([PY, str(ROOT / "studio/python" / m["with"]), str(a), str(b), str(v / m["out"])], capture_output=True, text=True); print(m["out"], r.stdout.strip() or r.stderr[-200:])
            if '"ok": true' not in r.stdout: lost.append(m["out"])
    for f in sorted((v / "bikes").glob("*.json")):
        rig = json.loads(f.read_text()); cut = v / rig["cutout"]; parts = [f"part-{k}.png" for k in rig.get("part_masks", {})]
        if all((v / "bikes" / f.stem / n).exists() for n in ("bike.png", "rim.png", "engine.png", *parts)) or not cut.exists(): continue
        im = Image.open(cut).convert("RGBA"); w, h = rig["size"]; dx, dy = w - im.width, h - im.height
        if (dx, dy) != (0, 0):  # another processor may trim the cutout a pixel or two differently, and the bike's points are counted in pixels
            if max(abs(dx), abs(dy)) > 8: lost.append(f"{v.name}/{f.stem}: the cutout is {im.size}, not {w}x{h}"); continue
            c = Image.new("RGBA", (w, h)); c.paste(im, (dx // 2, dy // 2)); c.save(cut)
        r = subprocess.run([PY, str(ROOT / "studio/python/prep_bike.py"), str(v), f.stem], capture_output=True, text=True); print(v.name, f.stem, r.stdout.strip() or r.stderr[-300:])
        if r.returncode: lost.append(f"{v.name}/{f.stem}")
    audio, plan = v / "assets/audio", v / "plan.json"
    if plan.exists() and not (audio / "voice.wav").exists():
        t = audio / "timing.json"
        if t.exists() and not json.loads(t.read_text())["lines"]:  # a demo without words
            with wave.open(str(audio / "voice.wav"), "wb") as w: w.setparams((1, 2, 48000, 0, "NONE", "")); w.writeframes(bytes(2 * 48000 * (int(json.loads(plan.read_text())["duration"]) + 1)))
        else: print(f"note: {v.name} has no voice here. Only its owner has the recording")
print(f"{len(want)} clips and pictures wanted, {len(lost)} missing", *lost, sep="\n  "); sys.exit(1 if lost else 0)
