"""Proves that this copy of the project works, from search to finished video. Run by setup.sh; `./setup.sh check quick` leaves out the slow and online parts.
Works in videos/setup-test and removes it again. Tracked files are not changed."""
import json, os, shutil, subprocess, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent; os.chdir(ROOT)
PY, QUICK, TEST, LOG = str(ROOT / ".venv/bin/python"), "quick" in sys.argv, ROOT / "videos/setup-test", ROOT / "setup/log"; LOG.mkdir(exist_ok=True)
REF = ROOT / "videos/bullet-650-value"; bad = []

def run(*a, env=None, limit=1800):
    p = subprocess.run([str(x) for x in a], capture_output=True, text=True, timeout=limit, env={**os.environ, **(env or {})}); run.last = p.stdout + p.stderr; return p
def js(*a, **k):
    p = run(*a, **k); i = p.stdout.find("{")
    if i < 0: raise RuntimeError((p.stderr or p.stdout or "no answer")[-300:])
    return json.loads(p.stdout[i:])
def studio(*a): return js("node", "studio/studio.mjs", *a)
def must(ok, why): 
    if not ok: raise RuntimeError(why)
def check(name, fn, needed=True):
    z = time.time(); run.last = ""
    try: note = fn() or ""; word = "ok   "
    except Exception as e: note = str(e)[:400]; word = "FAIL " if needed else "warn "; needed and bad.append(name)
    (LOG / f"check-{name.replace(' ', '-')}.txt").write_text(run.last + f"\n{note}\n"); print(f"{word} {name} ({time.time() - z:.0f} s) {note}", flush=True)

def each(fn): 
    with ThreadPoolExecutor(3) as pool: return list(pool.map(fn, ("clipfinder", "picfinder", "mapmaker")))
def doctors():
    def one(t): o = js(f".venv/bin/{t}", "doctor"); must(o["ok"], f"{t}: {o}"); return o
    must("ind" in each(one)[2]["borders_ready"], "mapmaker has no border file")
def tests():
    def one(t): p = run(PY, "-m", "unittest", "discover", f"tools/{t}/tests"); must(p.returncode == 0, f"{t}: {p.stderr[-300:]}")
    each(one)
def types(): p = run("studio/node_modules/.bin/tsc", "--noEmit", "-p", "studio"); must(p.returncode == 0, p.stdout[-300:])
def missing(v): i = v / "assets/index.json"; return [f for f in (json.loads(i.read_text()).values() if i.exists() else []) if not (v / f).exists()]
def plans():
    names = sorted(p.parent.name for p in ROOT.glob("videos/*/plan.json") if p.parent != TEST); part = [v for v in names if missing(ROOT / "videos" / v)]
    must("stage-demo" not in part, "the pictures of stage-demo are missing, and the tests need them. Run .venv/bin/python setup/media.py and read what it says")
    for v in names:
        if v not in part: o = studio("plan", v); must(o["ok"], f"{v}: {o.get('problems') or o.get('error')}")
    return f"{len(names) - len(part)} videos" + (f". Left out, because some of their clips could not be fetched: {', '.join(part)}" if part else "")
def look():
    if missing(REF): return f"SKIPPED: {len(missing(REF))} clips or pictures of {REF.name} are not here"
    o = studio("approved", REF.name); must("scenes" in o, o.get("error", "no answer")); worst = max((c.get("changed_%", 100) for c in o["changed"]), default=0)
    must(worst <= 5, f"the approved look is different here: {o['changed']}. Look at {o.get('picture')}")
    return f"{o['scenes']} scenes match" if o["ok"] else f"LOOK at {o['picture']}: small differences in {[c['scene'] for c in o['changed']]}. Another graphics chip draws edges a little differently; that is fine if nobody would see it"
def cutout():
    from PIL import Image
    from picfinder import settings
    from picfinder.cutout import remove_background
    src = ROOT / "studio/approved" / REF.name / "keep.jpg"; im, _ = remove_background(Image.open(src), settings.load(home=str(ROOT / "tools/picfinder/data")).models)
    must(im.mode == "RGBA" and im.width > 100 and im.getchannel("A").getextrema()[1] > 250, "the cutout is empty"); return f"{im.width}x{im.height}"
def clean(): shutil.rmtree(TEST, ignore_errors=True)
def speech():
    if not list(REF.glob("assets/audio/voice-original.*")): return "SKIPPED: the owner's recording is not here. The next test covers the same tools"
    clean(); o = studio("new", TEST.name); must(o["ok"], o); shutil.copy(REF / "script.md", TEST); o = studio("voice", TEST.name, next(REF.glob("assets/audio/voice-original.*"))); must(o["ok"], o.get("error"))
    words = lambda d: [w for l in json.loads((d / "assets/audio/timing.json").read_text())["lines"] for w in l["words"]]; a, b = words(REF), words(TEST); must(len(a) == len(b), f"{len(b)} words found, {len(a)} expected")
    off = max(abs(x["s"] - y["s"]) for x, y in zip(a, b)); must(off < .3, f"a word is {off:.2f} s away from where it should be"); return f"{len(a)} words, at most {off:.2f} s off"
def stand_in():
    clean(); studio("new", TEST.name); (TEST / "script.md").write_text("1. The engine is a twin, and it is very smooth.\n2. The seat is low and wide.\n")
    p = run("studio/.speech/bin/python", "studio/python/temp_voice.py", TEST); must(p.returncode == 0 and (TEST / "assets/audio/voice.wav").exists(), (p.stderr or p.stdout)[-300:])
def render():
    clean(); shutil.copytree(ROOT / "videos/stage-demo", TEST, ignore=shutil.ignore_patterns("out", "stills", "frames")); shutil.rmtree(ROOT / "studio/.cache" / TEST.name, ignore_errors=True)
    o = studio("check", TEST.name); must("issues" in o and (TEST / "review/storyboard.jpg").exists(), o.get("error", "no storyboard")); z = time.time(); o = studio("render", TEST.name); took = time.time() - z; must(o["ok"], o.get("error"))
    w = js(PY, "studio/python/watch.py", TEST / "out/video.mp4"); must(w["ok"], {k: v for k, v in w.items() if v}); each = took / w["seconds"]
    return f"{w['seconds']} s of video in {took:.0f} s. A 71 s video needs about {each * 71 / 60:.0f} min here, 20 minutes about {each * 1200 / 3600:.1f} h"
def youtube():
    with tempfile.TemporaryDirectory() as d:  # with a copy of the records, so nothing real changes
        shutil.copy("tools/clipfinder/data/library.db", d); o = js(".venv/bin/clipfinder", "get", "c2ca234dc", "--folder", d, env={"CLIPFINDER_HOME": d}, limit=300); must(o["ok"], o.get("error"))
        must(any(Path(d).glob("*.mp4")), f"no clip came: {o}")

try:
    check("tools", doctors); check("unit tests", tests); check("types", types); check("plans", plans); check("approved look", look)
    if not QUICK:
        check("cutout", cutout); check("voiceover", speech); check("stand-in voice", stand_in); check("render", render)
        check("clip from youtube", youtube, needed=False)
finally: clean(); shutil.rmtree(ROOT / "studio/.cache" / TEST.name, ignore_errors=True)
sys.exit(1 if bad else 0)
