"""Music and sound effects, placed from the plan and mixed under the voice: python sound.py videos/<name>
`studio.mjs sound <name>` and `render` run this, so sound always follows the picture. It reads review/resolved.json.

Every template has its sounds in MOMENTS below. A scene can add its own ("sounds": [{"sound": "hit", "at": "3:Bullet"}]) or be silent ("sounds": "none").
A sound is made here unless studio/sounds/index.json has real recordings for that name. The same name never sounds exactly the same twice.
Music is plan "music": {"file", "license", "source", "at"}: the strongest moment of the track lands on "at". Without a file a stand-in is made."""
import json, subprocess, sys, wave
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent.parent; video = Path(sys.argv[1]); audio = video / "assets/audio"; plan = json.loads((video / "review/resolved.json").read_text()); SR = 48000; N = int(plan["duration"] * SR)
T = lambda d: np.arange(int(d * SR)) / SR; r = np.random.default_rng(11); noise = lambda n: r.normal(size=n); report, warn = [], []
def load(p, ch=1, af="anull"): return np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-ac", str(ch), "-ar", str(SR), "-af", af, "-f", "f32le", "-"], capture_output=True, check=True).stdout, np.float32).reshape(-1, ch).astype(np.float64)
def band(x, lo, hi, n=4): X = np.fft.rfft(x, axis=0); f = np.fft.rfftfreq(len(x), 1 / SR); g = 1 / (1 + (lo / np.maximum(f, 1)) ** n) / (1 + (f / hi) ** n); return np.fft.irfft(X * (g[:, None] if x.ndim > 1 else g), len(x), axis=0)
def fold(x, h): m = 1 << int(np.ceil(np.log2(len(x) + len(h)))); return np.fft.irfft(np.fft.rfft(x, m) * np.fft.rfft(h, m), m)[:len(x)]
def sweep(d, lo, hi, peak=.6, width=1.6):  # noise whose tone travels from lo to hi: the sound of something passing
    n = int(d * SR); x = noise(n); p = np.arange(n) / n; at = np.log(lo) + (np.log(hi) - np.log(lo)) * np.where(p < peak, p / peak, 1 - .45 * (p - peak) / (1 - peak)); out = np.zeros(n)
    for c in np.geomspace(min(lo, hi) * .7, max(lo, hi) * 1.4, 9): out += band(x, c / 1.25, c * 1.25) * np.exp(-((np.log(c) - at) / (width / 4)) ** 2)
    return out / (np.abs(out).max() + 1e-9)

# ---------- the sounds. Each takes a pitch and returns (sound, seconds before the cue, how much room echo) ----------
def whoosh(p=1, d=.62): t = np.linspace(0, 1, int(d * SR)); return sweep(d, 260 * p, 2600 * p) * np.sin(np.pi * t ** .8) ** 2.2, d * .58, .25
def soft(p=1): x, a, _ = whoosh(p * .8, .5); return band(x, 150, 1800) * .8, a, .2
def hit(p=1): t = T(1.4); return np.tanh(1.6 * np.sin(2 * np.pi * (47 * p * t + 2.6 * (1 - np.exp(-t * 26)))) * np.exp(-t * 4.6)) + band(noise(len(t)), 900, 5000) * np.exp(-t * 95) * .22 + band(noise(len(t)), 90, 700) * np.exp(-t * 20) * .3, 0, .22
def boom(p=1): t = T(2.6); return np.tanh(1.9 * np.sin(2 * np.pi * (33 * p * t + 4 * (1 - np.exp(-t * 14)))) * np.exp(-t * 3.0)) + band(noise(len(t)), 60, 420) * np.exp(-t * 7) * .4, 0, .35
def thump(p=1): t = T(.5); return np.sin(2 * np.pi * (74 * p * t + 1.1 * (1 - np.exp(-t * 40)))) * np.exp(-t * 13), 0, .12
def tick(p=1): t = T(.05); return (np.sin(2 * np.pi * 1750 * p * t) * np.exp(-t * 210) + .5 * np.sin(2 * np.pi * 3900 * p * t) * np.exp(-t * 420)), 0, .1
def glint(p=1): t = T(2.0); return sum(g * np.sin(2 * np.pi * f * p * t + k) * np.exp(-t * d) for k, (f, g, d) in enumerate(((1174.7, .5, 2.6), (1760, .35, 3.2), (2637, .2, 4.4), (3520, .1, 6)))) * np.minimum(1, t * 90), 0, .5
def rise(p=1, d=1.0): t = np.linspace(0, 1, int(d * SR)); return sweep(d, 320 * p, 5200 * p, 1) * t ** 2.6, d, .15
def fall(p=1): t = T(1.3); f = 210 * p * np.exp(-t * 1.1); return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.minimum(1, t * 12) * np.exp(-t * 2.2), 0, .4
SOUNDS = dict(whoosh=whoosh, soft=soft, hit=hit, boom=boom, thump=thump, tick=tick, glint=glint, rise=rise, fall=fall)
LEVEL = dict(whoosh=.17, soft=.1, hit=.36, boom=.4, thump=.26, tick=.055, glint=.045, rise=.12, fall=.13)
lib = json.loads((HERE / "sounds/index.json").read_text()) if (HERE / "sounds/index.json").exists() else {}
dry, wet, last = np.zeros((N, 2)), np.zeros((N, 2)), {}
def put(name, at, gain=1, pan=0, pitch=1, quiet=False):
    if not 0 <= at < plan["duration"]: return
    if name in ("hit", "boom", "thump") and at - max([v for k, v in last.items() if k in ("hit", "boom", "thump")] or [-9]) < .1: return  # two hits at once are only louder, not better
    last[name] = at; take = lib.get(name); p = pitch * (1 + r.uniform(-.05, .05)); g = LEVEL.get(name, .3) * gain * 10 ** (r.uniform(-1.2, 1.2) / 20)
    if take: f = take[len([x for x in report if x["sound"] == name]) % len(take)]; x = load(HERE / "sounds" / f["file"])[:, 0]; x = x / (np.abs(x).max() + 1e-9); lead, room = f.get("lead", 0), .15
    elif name in SOUNDS: x, lead, room = SOUNDS[name](p)
    else: warn.append(f'There is no sound "{name}". Use one of: {", ".join(sorted({*SOUNDS, *lib}))}'); return
    i = int((at - lead) * SR); x = x[max(0, -i):]; i = max(0, i); x = x[:N - i] * g; e = min(len(x), 240); x[len(x) - e:] *= np.linspace(1, 0, e)
    for c, k in ((0, 1 - max(0, pan)), (1, 1 + min(0, pan))): dry[i:i + len(x), c] += x * k; wet[i:i + len(x), c] += x * k * room
    if not quiet: report.append({"at": round(at, 2), "sound": name, "from": f["file"] if take else "made here"})
def count(at, d, n=18, ease=.45):  # numbers counting up: ticks that slow down as the number lands
    for k in range(n): put("tick", at + d * (1 - (1 - k / n) ** ease), .55 + .45 * k / n, 0, 1 + .012 * k, True)
    report.append({"at": round(at, 2), "sound": "tick", "times": n, "from": "made here"})
def follow(stops, points, start):  # a quiet tone that rises and falls with the curve being drawn
    xs, ys = zip(*points); t = np.arange(N) / SR; u = np.full(N, float(xs[0])); lvl = np.zeros(N)
    for s in stops: d = s.get("dur", 1.6); k = np.clip((t - s["at"] + d) / d, 0, 1); u += (s["x"] - u) * (.5 - .5 * np.cos(np.pi * k)); lvl = np.maximum(lvl, np.sin(np.pi * k) ** .7)
    v = np.interp(u, xs, ys) / max(ys); f = 130.8 * 2 ** (1.5 * v); ph = 2 * np.pi * np.cumsum(f) / SR; x = (np.sin(ph) + .35 * np.sin(2 * ph) + .12 * np.sin(3 * ph)) * lvl * .035 * (1 + .25 * np.sin(2 * np.pi * 5.2 * t)); dry[:] += x[:, None]; wet[:] += x[:, None] * .9; report.append({"at": round(start, 2), "sound": "tone that follows the curve", "from": "made here"})

def m_year(s, p): put("rise", p["flyAt"] + .7, 1); put("boom", p["nameAt"], .85)
def m_count(s, p): count(p["at"], p["stopAt"] - p["at"], 24, 1); put("thump", p["stopAt"], 1.1)
def m_shots(s, p): [put("soft", x["at"], 1, .35 * (-1) ** i) for i, x in enumerate(p["shots"][1:])]
def m_reveal(s, p): put("boom", p["at"], .9); put("hit", p["nameAt"][0], .7); put("thump", p["nameAt"][1], .9); [put("glint", x + .25) for x in p.get("sweep", [])[:1]]
def m_engine(s, p): [(count(f["at"], .6, 9), put("thump", f["at"] + .1, 1, 0, 1 + .1 * i)) for i, f in enumerate(p["figures"])]
def m_honest(s, p): [put("hit", w["at"], .7 + .2 * i, 0, .9) for i, w in enumerate(p["words"])]
def m_measure(s, p): count(p["valueAt"], .9); put("thump", p["valueAt"] + 1.2)
def m_weight(s, p): put("rise", p["hitAt"], .7); put("boom", p["hitAt"], 1.25, 0, 1.05)
def m_price(s, p): count(p["valueAt"], 1.1, 20); put("glint", p["valueAt"] + 1.1, 1.2); put("soft", p["extraAt"], 1, .3)
def m_curve(s, p):
    follow(p["stops"], p["points"], p["at"]); [(put("hit" if m.get("big") else "thump", m["at"], 1.1), put("glint", m["at"] + .1, 1.1) if m.get("big") else None) for m in p.get("marks", [])]
    if p.get("drop"): put("fall", p["drop"]["at"] + .3); put("thump", p["drop"]["at"] + 1.0, .9, 0, .8)
def m_bars(s, p):
    for k, q in enumerate(p["sets"]):
        for i, at in enumerate(q["show"]): put("soft", at + .2, .8, .3, 1 + .12 * i); put("thump", at + (.9 if k else 1.0), .8, .1, 1 + .1 * i)
        if k: put("whoosh", q["at"] + .1, .6)
    if p.get("gap"): put("glint", p["gap"]["at"] + .4, 1)
def m_versus(s, p): count(p["valueAt"][0], .9, 14); put("boom", p["valueAt"][1] + .5, .9, -.2); put("thump", p["valueAt"][1] + 1.1, .7, .3); put("thump", p["gap"]["at"], .8) if p.get("gap") else None
def m_verdict(s, p): m_shots(s, p); put("whoosh", p["fastAt"] + .1, 1.4, -.3); put("hit", p["slowAt"], .8, 0, .9); put("glint", p["slowAt"], .8)
def m_tally(s, p): [put("hit", l["at"], .6, 0, .95 - .05 * i) for i, l in enumerate(p["losses"])]; put("boom", p["keepAt"], .9); count(p["keepAt"], .9, 16); put("glint", p["keepAt"] + .95, 1.3)
def m_big(s, p): put("rise", p["at"], .8); count(p["at"], .7, 14); put("boom", p["at"] + .05, 1.1)
def m_duel(s, p): put("hit", p["gapAt"], 1); put("glint", p["gapAt"] + .1); put("whoosh", p["rivalAt"] + .1, 1.3, .5); put("thump", p["rivalAt"] + .6, .9, .4)
def m_split(s, p): [(put("whoosh", x["at"] + .05, 1.2, .5 * (1 if i else -1)), put("hit", x["at"] + .1, .7, .3 * (1 if i else -1))) for i, x in enumerate(p["sides"])]
def m_race(s, p):
    put("hit", p["titleAt"], 1); put("soft", p["titleAt"] + .5)
    for i, x in enumerate(p["rows"]): put("whoosh", x["at"] + .15, 1, -.4, 1 + .1 * i); count(x["valueAt"], .5, 9); put("thump", x["valueAt"] + .1, 1, .2, 1 + .12 * i)
def m_photo(s, p): put("soft", p["nameAt"]); [(put("boom" if i == 0 else "hit", x["at"], 1), count(x["at"], .6, 12)) for i, x in enumerate(p["steps"])]; put("glint", p["steps"][-1]["at"] + .6)
def m_balance(s, p): put("hit", p["titleAt"], 1); put("boom", p["enterAt"][0] + .26, 1.2, -.3); count(p["valueAt"][0], .6, 10); put("thump", p["gap"]["at"], .8); put("boom", p["enterAt"][1] + .26, 1, .3, 1.15); count(p["valueAt"][1], .6, 10)
def m_garage(s, p): [put("tick", p["at"] + .055 * k, 2.2, 0, .5) for k in range(15)]; put("thump", p["at"] + .8, 1, 0, .8); [put("thump", p["pushAt"] + d + .05, .55, 0, .7) for d in (0, .42, .88)]; put("hit", p["textAt"], .6)
def m_rings(s, p): [put("thump", p["at"] + i * p.get("step", .2) + .3, .8, .3 * (i - 1), 1 + .15 * i) for i in range(p["n"])]; put("glint", p["textAt"], 1.1)
def m_map(s, p): put("rise", p["landAt"] - .05, 1.3); put("hit", p["numberAt"], .9); put("whoosh", p["landAt"] - .1, 1.3); put("boom", p["landAt"] + .1, 1.3); count(p["landAt"] + .2, 1.1, 30, 1); put("glint", p["pinAt"])
def m_dots(s, p): put("whoosh", p["at"] + .3, 1.1, .4); count(p["at"] + .5, .9, 26, 1); put("hit", p["titleAt"][0], .7); put("boom", p["titleAt"][1], 1.1); count(p["firstAt"], .5, 10, 1); put("thump", p["firstAt"] + .5, .8, -.3); count(p["fillAt"], .8, 14, 1); put("rise", p["rideAt"] + 1.4, 1); put("glint", p["rideAt"] + 1.5, 1.3)
def m_launch(s, p): [put("hit", w["at"], .8) for w in p["words"]]; put("rise", p["goAt"] + .1, 1); put("whoosh", p["goAt"] + .35, 2, .5, .8); put("boom", p["nameAt"], 1.1)
def m_lowest(s, p): put("soft", p["smallAt"]); put("hit", p["textAt"], 1); [put("soft", p["rowsAt"] + .15 + .1 * i, .7, .2, 1 + .1 * i) for i in range(len(p["rows"]))]
def m_parts(s, p): [(put("soft", x["at"] - .2, .9, .3 * (-1) ** i), put("tick", x["at"], 2.4, 0, .7), put("thump", x["at"] + .15, .75, .15, 1 + .08 * i)) for i, x in enumerate(p["parts"])]
def m_suspense(s, p):
    [put("boom" if w.get("hot") else "hit", w["at"], .8 if w.get("hot") else .55, 0, .85) for w in p["words"]]; [put("tick", p["lampAt"] + d, 2.6, .3, .5) for d in (0, .14, .3)]; put("glint", p["lampAt"] + .3, 1.2); put("rise", s["end"], 1.4)
MOMENTS = dict(Parts=m_parts, Suspense=m_suspense, BigBehind=m_big, Duel=m_duel, Split=m_split, Race=m_race, PhotoDepth=m_photo, Balance=m_balance, Garage=m_garage, Rings=m_rings, CountryMap=m_map, DotColumns=m_dots, Launch=m_launch, Lowest=m_lowest, YearWindow=m_year, YearCount=m_count, Footage=m_shots, Reveal=m_reveal, Engine=m_engine, HonestPart=m_honest, Measure=m_measure, Weight=m_weight, Price=m_price, Curve=m_curve, Bars=m_bars, Versus=m_versus, Verdict=m_verdict, Tally=m_tally)
for i, s in enumerate(plan["scenes"]):
    own = s.get("sounds")
    if own == "none": continue
    if i and s.get("join"): put("whoosh" if s["join"]["type"] in ("through", "wipe") else "soft", s["start"] - .05, 1, .25 * (-1) ** i)
    if isinstance(own, list): [put(x["sound"], x["at"], x.get("gain", 1), x.get("pan", 0), x.get("pitch", 1)) for x in own]
    elif s["template"] in MOMENTS: MOMENTS[s["template"]](s, s["props"])
    else: warn.append(f'"{s["template"]}" has no sounds yet. Give scene "{s["id"]}" a "sounds" list, or add the template to MOMENTS in sound.py.')
t = T(1.7); room = [band(noise(len(t)), 250, 5200) * np.exp(-t * 3.6) * np.minimum(1, t * 60) for _ in "lr"]; fx = dry + np.stack([fold(wet[:, c], room[c] / np.sqrt((room[c] ** 2).sum())) for c in (0, 1)], 1) * .9

# ---------- how full the music is in each scene: 0 almost nothing, 3 everything ----------
ENERGY = dict(Suspense=0, Parts=1, HonestPart=0, Measure=1, Weight=1, Versus=1, YearWindow=1, YearCount=1, Curve=1, Engine=2, Footage=2, Bars=2, Price=3, Reveal=3, Verdict=3, Tally=3)
t = np.arange(N) / SR; energy = np.zeros(N)
for s in plan["scenes"]: energy[int(s["start"] * SR):int(s["end"] * SR)] = s.get("energy", ENERGY.get(s["template"], 2))
w = int(.5 * SR); c = np.cumsum(np.r_[np.full(w, energy[0]), energy, np.full(w, energy[-1])]); energy = ((c[2 * w:] - c[:-2 * w]) / (2 * w))[:N]
music = plan.get("music") or {}; drop = music.get("at") or next((s["props"]["at"] for s in plan["scenes"] if s["template"] == "Reveal"), plan["scenes"][min(1, len(plan["scenes"]) - 1)]["start"])
if music.get("file"):
    x = load(video / music["file"], 2); hop = 480; m = x.mean(1); n = len(m) // hop; e = np.log1p(200 * np.sqrt((m[:n * hop].reshape(n, hop) ** 2).mean(1))); jump = np.maximum(0, np.diff(np.convolve(e, np.ones(3) / 3, "same"), prepend=e[0]))
    ac = [float((jump[k:] * jump[:-k]).sum()) * np.exp(-.5 * (np.log2(k / 50) / .9) ** 2) for k in range(30, 110)]; beat = (30 + int(np.argmax(ac))) / 100; c = np.cumsum(np.r_[0, e]); w = min(400, n // 4)
    lift = np.array([(c[min(n, i + w)] - c[i]) / max(1, min(n, i + w) - i) - (c[i] - c[max(0, i - w)]) / max(1, i - max(0, i - w)) if i > 50 else -9 for i in range(n)]); near = np.array([jump[max(0, i - 8):i + 9].max() for i in range(n)]); best = int(np.argmax(lift + .8 * near)); best = max(0, best - 8) + int(np.argmax(jump[max(0, best - 8):best + 9])); lead = best / 100
    while lead < drop and len(x) / SR > beat * 8: k = int(round(beat * 16 * SR)); k = k if k < len(x) * .6 else int(round(beat * 4 * SR)); a = x[:k].copy(); f = min(2400, k); j = np.r_[a, x]; ramp = np.linspace(0, 1, f)[:, None]; j[k:k + f] = j[k:k + f] * ramp + x[k:k + f] * (1 - ramp) if len(x) > k + f else j[k:k + f]; x = j; lead += k / SR  # repeat whole bars at the front
    x = x[max(0, int((lead - drop) * SR)):]
    while len(x) < N: k = int(round(beat * 16 * SR)); k = k if k < len(x) * .6 else int(beat * 4 * SR); x = np.r_[x, x[-k:]]
    bed = x[:N].copy(); bed *= .11 / (np.sqrt((bed ** 2).mean()) + 1e-9); quiet = np.stack([band(bed[:, c], 20, 700) for c in (0, 1)], 1); k = np.clip(energy / 2, 0, 1)[:, None]; bed = quiet * (1 - k) * .8 + bed * k; bed *= (.55 + .15 * energy)[:, None]
    info = {"file": music["file"], "beats_a_minute": round(60 / beat), "strongest_moment_at": round(best / 100, 2), "lands_on": round(drop, 2)}
else:
    bars = max(1, round(drop / (240 / 92))); bar = drop / bars if drop > 2 else 240 / 92; b4 = bar / 4; bed = np.zeros((N, 2)); info = {"file": "stand-in, made here", "beats_a_minute": round(240 / bar), "lands_on": round(drop, 2)}
    def add(at, x, g=1, need=0, pan=0):  # a part plays only where the scene is full enough
        i = int(at * SR)
        if 0 <= i < N: g = g * float(np.clip(energy[min(N - 1, i + 400)] - need + 1, 0, 1)); x = x[:N - i] * g; bed[i:i + len(x), 0] += x * (1 - max(0, pan)); bed[i:i + len(x), 1] += x * (1 + min(0, pan))
    chords = [(146.8, 174.6, 220, 329.6), (116.5, 146.8, 233.1, 293.7), (174.6, 220, 261.6, 349.2), (130.8, 164.8, 196, 293.7)]; roots = [36.7, 58.3, 43.65, 65.4]; q = np.random.default_rng(4)
    for b in range(int(plan["duration"] / bar) + 1):
        ch, at, d = chords[b % 4], b * bar, T(bar * 1.35); env = np.minimum(1, d / (bar * .35)) * np.minimum(1, (d[-1] - d) / (bar * .35))
        for j, f in enumerate(ch): [add(at, band(sum(np.sin(2 * np.pi * f * det * h * d + j + h) / h ** 1.5 for h in range(1, 6)), 90, 1500) * env, .045, 0, pan) for det, pan in ((.9965, -.7), (1.0035, .7))]
        for k, l in ((0, .9), (1.5, .55), (2.5, .7)): d = T(b4 * l * 1.6); add(at + k * b4, np.tanh(1.5 * np.sin(2 * np.pi * roots[b % 4] * 2 * d) + .4 * np.sin(2 * np.pi * roots[b % 4] * 4 * d)) * np.exp(-d * 3.4) * np.minimum(1, d * 200), .15, 2)
        for k in range(4):
            d = T(.34); add(at + k * b4, np.sin(2 * np.pi * (46 * d + 3.2 * (1 - np.exp(-d * 34)))) * np.exp(-d * 11), .3 if k % 2 == 0 else .2, 2); d = T(.05); [add(at + (k + h) * b4, band(noise(len(d)), 6000, 14000) * np.exp(-d * (90 if h else 140)), .05 if h else .03, 2.4, .25) for h in (0, .5)]
            if k in (1, 3): d = T(.22); add(at + k * b4, band(noise(len(d)), 700, 5500) * np.exp(-d * 24), .1, 3, -.1)
        for k in range(8): f = ch[(k * 3 + b) % 4] * (2 if k % 3 else 4); d = T(.9); add(at + k * b4 / 2, (np.sin(2 * np.pi * f * d) + .3 * np.sin(4 * np.pi * f * d) * np.exp(-d * 9)) * np.exp(-d * 5.5) * np.minimum(1, d * 300), .03 + .012 * q.random(), 1.6, .5 * (-1) ** k)
    e = np.stack([fold(bed[:, c], room[c] / np.sqrt((room[c] ** 2).sum())) for c in (0, 1)], 1); bed = bed * .85 + e * .3
bed *= 1.5 * (np.clip(t / .8, 0, 1) * np.clip((plan["duration"] - t) / 1.8, 0, 1))[:, None]

# ---------- mix ----------
v = load(audio / "voice.wav", 1, "highpass=f=75,equalizer=f=260:t=q:w=1.1:g=-2,equalizer=f=3600:t=q:w=1:g=2,acompressor=threshold=-22dB:ratio=2.5:attack=8:release=140:makeup=1.6")[:, 0][:N]; voice = np.zeros(N); voice[:len(v)] = v; voice *= .16 / (np.sqrt((voice[np.abs(voice) > .02] ** 2).mean()) + 1e-9)
w = int(.05 * SR); lvl = np.sqrt(np.maximum(0, np.convolve(voice ** 2, np.ones(w) / w, "same"))); talk = np.convolve((lvl > .02).astype(float), np.hanning(int(.36 * SR)) / np.hanning(int(.36 * SR)).sum(), "same")
under = bed * (1 - .56 * talk)[:, None] + fx * (1 - .3 * talk)[:, None]; mix = np.tanh((voice[:, None] + under) * .95); mix[-int(.35 * SR):] *= np.linspace(1, 0, int(.35 * SR))[:, None]
tmp = audio / "mix.tmp.wav"
with wave.open(str(tmp), "wb") as f: f.setparams((2, 2, SR, 0, "NONE", "")); f.writeframes((np.clip(mix, -1, 1) * 32767).astype("<i2").tobytes())
m = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(tmp), "-af", "loudnorm=I=-14:TP=-1.2:LRA=11:print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr; m = json.loads(m[m.rindex("{"):m.rindex("}") + 1])
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(tmp), "-af", f"volume={-14 - float(m['input_i']):.2f}dB,alimiter=limit=0.84:level=false:attack=3:release=60", "-ar", str(SR), str(audio / "mix.wav")], check=True); tmp.unlink()
ear = lambda x: band(x, 300, 4000); on = lvl > .04; db = lambda a: 20 * np.log10(np.sqrt((a[on] ** 2).mean()) + 1e-9); gap = db(ear(voice)) - db(ear(under.mean(1)))
if gap < 9: warn.append(f"The voice is only {gap:.0f} dB above music and effects. It should be at least 9.")
report.sort(key=lambda x: x["at"]); o = {"ok": True, "file": str(audio / "mix.wav"), "voice_above_the_rest_dB": round(gap, 1) if np.isfinite(gap) else None, "music": info, "sounds": len(report), "warnings": warn}
(video / "review/sound.json").write_text(json.dumps({**o, "list": report}, indent=1)); print(json.dumps(o, indent=1))
