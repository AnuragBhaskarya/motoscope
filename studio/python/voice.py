"""Prepare a recorded voiceover: python voice.py <recording> videos/<name>
Shortens awkward silences, never touches a word, matches the recording to script.md and writes the time of every word.
Files: assets/audio/voice-original.*, voice.wav, timing.json, and review/voice.json with everything that was changed or looks odd.

How long a pause may be depends on what is being said. In script.md: a blank line between lines is a change of topic, and
[pause] keeps a pause exactly as recorded ([pause 1.2] makes it that long)."""
import difflib, json, re, shutil, subprocess, sys, wave
from pathlib import Path
import numpy as np
from faster_whisper import WhisperModel

HERE = Path(__file__).resolve().parent.parent; rec, video = Path(sys.argv[1]), Path(sys.argv[2]); out = video / "assets/audio"; out.mkdir(parents=True, exist_ok=True); (video / "review").mkdir(exist_ok=True)
SR = 48000; HOP = 480  # 10 ms
PAUSE = {"inside a phrase": .18, "comma": .26, "sentence": .42, "line": .52, "topic": .85}  # longest comfortable pause, seconds
LEAD, TAIL = .35, .9
done = lambda o, code=0: (print(json.dumps(o, indent=1)), sys.exit(code))
if not rec.exists(): done({"ok": False, "error": f"There is no file {rec}."}, 1)

# ---------- listen ----------
def load(p, sr): return np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-ac", "1", "-ar", str(sr), "-af", "highpass=f=60", "-f", "f32le", "-"], capture_output=True, check=True).stdout, np.float32).copy()
x = load(rec, SR); small = load(rec, 16000)
if len(x) < SR: done({"ok": False, "error": "The recording is shorter than one second."}, 1)
import os; os.environ.setdefault("HF_HUB_OFFLINE", "1")
THREADS = max(2, min(8, (os.cpu_count() or 4) - 1))
model = WhisperModel("small.en", device="cpu", compute_type="int8", cpu_threads=THREADS, download_root=str(HERE / "models/hf/hub"))
def listen(a, hint=None): return [(k.word.strip(), float(k.start), float(k.end)) for s in model.transcribe(a, word_timestamps=True, initial_prompt=hint, condition_on_previous_text=False, vad_filter=True, vad_parameters=dict(min_silence_duration_ms=400))[0] for k in s.words]

n = len(x) // HOP; db = 20 * np.log10(np.sqrt((x[:n * HOP].reshape(n, HOP) ** 2).mean(1)) + 1e-7)
floor, speech = np.percentile(db, 8), np.percentile(db, 85); gate = max(floor + min(9, (speech - floor) * .35), speech - 38)
loud = db > gate
def runs(m):
    e = np.flatnonzero(np.diff(np.r_[0, m.astype(int), 0])); return list(zip(e[::2], e[1::2]))
for a, b in runs(~loud):  # a gap under 60 ms belongs to the word (p, t, k)
    if b - a < 6 and a > 0 and b < n: loud[a:b] = True
for a, b in runs(loud):  # a click under 40 ms is not speech
    if b - a < 4: loud[a:b] = False

# ---------- the script ----------
norm = lambda s: re.sub(r"[^a-z0-9]", "", s.lower().replace("&", "and"))
ones = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split(); tens = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()
NUM = {w: str(i) for i, w in enumerate(ones)} | {w: str(i * 10) for i, w in enumerate(tens) if w != "_"}
key = lambda w: NUM.get(norm(w), norm(w))
script = video / "script.md"; words, lines, made = [], [], False
if not script.exists() or not script.read_text().strip():
    heard0 = listen(small); made = True; txt, cur = [], []
    for w, s, e in heard0:
        cur.append(w)
        if re.search(r"[.?!]$", w): txt.append(" ".join(cur)); cur = []
    if cur: txt.append(" ".join(cur))
    script.write_text("\n".join(f"{i + 1}. {t}" for i, t in enumerate(txt)) + "\n")
topic = False
for raw in script.read_text().splitlines():
    s = re.sub(r"^\s*\d+\.\s+", "", raw.strip())
    if not s or s.startswith(("#", "---", ">")): topic = bool(lines); continue
    li = {"line": len(lines) + 1, "text": re.sub(r"\s*\[pause[^\]]*\]\s*", " ", s).strip(), "topic": topic}; topic = False; lines.append(li); hold = None
    for tok in re.findall(r"\[pause[^\]]*\]|\S+", s):
        m = re.match(r"\[pause\s*([\d.]+)?\]", tok)
        if m:
            if words: words[-1]["hold"] = float(m[1]) if m[1] else "as recorded"
        else: words.append({"w": tok, "line": li["line"]})
heard = heard0 if made else listen(small, " ".join(l["text"] for l in lines)[:600])
if not heard: done({"ok": False, "error": "No speech was recognised in this recording."}, 1)

# ---------- match what was said to what was written ----------
def sound_end(j):  # a spoken number is longer than it looks in writing: it lasts until the last sound before the next word
    a, b = heard[j - 1][1] * 100, (heard[j][1] + .02) * 100 if j < len(heard) else n; q = np.flatnonzero(loud[int(a):int(b)]); return max(heard[j - 1][2], (a + q[-1] + 1) / 100) if len(q) and j < len(heard) else heard[j - 1][2]
A, B = [key(w["w"]) for w in words], [key(h[0]) for h in heard]; odd = []
for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, A, B, False).get_opcodes():
    if tag == "equal":
        for k in range(i2 - i1): words[i1 + k].update(s=heard[j1 + k][1], e=heard[j1 + k][2])
    elif tag == "replace":  # often a number written another way: share the time that was really spoken
        s, e = heard[j1][1], sound_end(j2) if re.search(r"\d", "".join(B[j1:j2])) else heard[j2 - 1][2]; size = [5 * len(a) if a.isdigit() else max(2, len(a)) for a in A[i1:i2]]; c = np.cumsum([0] + size) / sum(size)
        for k in range(i2 - i1): words[i1 + k].update(s=s + (e - s) * c[k], e=s + (e - s) * c[k + 1], guess=True)
        said, want = " ".join(h[0] for h in heard[j1:j2]), " ".join(w["w"] for w in words[i1:i2])
        if not re.search(r"\d", said + want) and difflib.SequenceMatcher(None, norm(said), norm(want)).ratio() < .75: odd.append({"at": round(s, 2), "script": want, "heard": said, "type": "different words"})
    elif tag == "delete": odd.append({"line": words[i1]["line"], "script": " ".join(w["w"] for w in words[i1:i2]), "type": "not heard"})
    else:
        said = " ".join(h[0] for h in heard[j1:j2]); near = " ".join(A[max(0, i1 - 14):i1 + 14])
        odd.append({"at": round(heard[j1][1], 2), "until": round(heard[j2 - 1][2], 2), "heard": said, "type": "said twice" if j2 - j1 > 1 and "".join(B[j1:j2]) in near.replace(" ", "") else "not in the script"})
if not made:  # the best model tidies stumbles away, so a simpler one listens for them
    rough = [(w.word.strip(), float(w.start), float(w.end)) for g in WhisperModel("base.en", device="cpu", compute_type="int8", cpu_threads=THREADS, download_root=str(HERE / "models/hf/hub")).transcribe(small, word_timestamps=True, condition_on_previous_text=False)[0] for w in g.words]
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, A, [key(h[0]) for h in rough], False).get_opcodes():
        said = " ".join(h[0] for h in rough[j1:j2])
        if (j2 - j1) - (i2 - i1) >= 2 and not re.search(r"\d", said + "".join(A[i1:i2])) and not any(abs(o.get("at", -9) - rough[j1][1]) < 1.5 for o in odd): odd.append({"at": round(rough[j1][1], 2), "until": round(rough[j2 - 1][2], 2), "heard": said, "type": "extra words: a stumble or a repeated start?"})
known = [i for i, w in enumerate(words) if "s" in w]
if len(known) < len(words) * .5: done({"ok": False, "error": "Less than half of the script was recognised. Is this the right recording and script.md?", "heard": " ".join(h[0] for h in heard)[:600]}, 1)
for i, w in enumerate(words):  # not recognised: between its neighbours
    if "s" not in w:
        p = max((k for k in known if k < i), default=None); q = min((k for k in known if k > i), default=None)
        s = words[p]["e"] if p is not None else 0; e = words[q]["s"] if q is not None else s + .3; w.update(s=s, e=max(s, e), guess=True)

# ---------- put each word on the sound it belongs to ----------
sp = runs(loud); talk = [(a / 100, b / 100) for a, b in sp]
def settle(s, e):  # recognisers stretch a word across the silence before it
    parts = [(max(s, a), min(e, b)) for a, b in talk if a < e and b > s]
    if not parts: nxt = next((q for q in talk if q[0] >= s), None); return (nxt[0], nxt[0] + .1) if nxt and nxt[0] - e < .3 else (s, e)
    blocks = [list(parts[0])]
    for a, b in parts[1:]:
        if a - blocks[-1][1] >= .15: blocks.append([a, b])
        else: blocks[-1][1] = b
    best = blocks[-1] if blocks[-1][1] - blocks[-1][0] >= .08 else max(blocks, key=lambda q: q[1] - q[0]); return best[0], max(best[1], best[0] + .04)
for w in words:
    if not w.get("guess"): w["s"], w["e"] = settle(w["s"], w["e"])
hs = [settle(h[1], h[2]) for h in heard]
for (s0, e0), (s1, e1), h in zip(hs, hs[1:], heard[1:]):  # clear speech that produced no words is often a repeated start
    e0 = max(e0, s0 + .09 * len(norm(heard[heard.index(h) - 1][0])))  # short timings are the recogniser's, not the speaker's
    extra = sum(min(b, s1) - max(a, e0) for a, b in talk if a < s1 and b > e0)
    if extra > .3 and not re.search(r"\d", heard[heard.index(h) - 1][0] + h[0]): odd.append({"at": round(e0, 2), "until": round(s1, 2), "before": h[0], "type": "speech with no words here: a repeated start, a noise or a mumble"})

# ---------- pauses ----------
def quiet_part(a, b, need):  # the quietest stretch of `need` frames, so a breath in the pause survives when it can
    c = np.cumsum(np.r_[0, 10 ** (db[a:b] / 10)]); m = b - a - need; return a + int(np.argmin(c[need:] - c[:-need])) if m > 0 else a
first, last = sp[0][0], sp[-1][1]; cuts, changes, adds = [], [], []
mid = lambda w: (w["s"] + w["e"]) / 2 * 100; mids = np.array([mid(w) for w in words]); hm = np.array([(h[1] + h[2]) * 50 for h in heard])
if first > LEAD * 100: cuts.append((0, first - int(LEAD * 100)))
for (a0, a), (b, b1) in zip(sp, sp[1:]):
    gap = (b - a) / 100; i = int(np.searchsorted(mids, (a + b) / 2)) - 1  # the word before this silence
    if gap < .15 or i < 0 or i + 1 >= len(words): continue
    if words[i]["s"] * 100 < a - 0 and words[i]["e"] * 100 > b + 8 and gap < .3: continue  # a stop inside a long word
    w, nx = words[i], words[i + 1]; end = re.sub(r"[\"')\]]+$", "", w["w"])[-1:]
    kind = "topic" if nx["line"] != w["line"] and lines[nx["line"] - 1]["topic"] else "line" if nx["line"] != w["line"] else "sentence" if end in ".?!" else "comma" if end in ",;:-–—" else "inside a phrase"
    hold = w.get("hold")
    if hold == "as recorded": changes.append({"after": w["w"], "at": round(a / 100, 2), "was": round(gap, 2), "now": round(gap, 2), "why": "you marked [pause]"}); continue
    want = hold if hold else PAUSE[kind] + min(.12, .1 * max(0, gap - PAUSE[kind]))  # a longer pause stays a little longer, so it still sounds human
    if hold and want > gap: adds.append((int((a + b) / 2), want - gap)); changes.append({"after": w["w"], "at": round(a / 100, 2), "was": round(gap, 2), "now": want, "why": "you asked for this length"}); continue
    drop = int(round((gap - want) * 100))
    if drop < 4: continue
    s = quiet_part(a + 7, b - 5, drop) if b - a - 12 > drop else a + max(3, (b - a - drop) // 2); s = max(a + 3, min(s, b - drop - 3)); cuts.append((s, s + drop))
    if gap - want > .12: changes.append({"after": w["w"], "at": round(a / 100, 2), "was": round(gap, 2), "now": round(want, 2), "why": kind})
if n - last > TAIL * 100: cuts.append((last + int(TAIL * 100), n))

# ---------- cut and join ----------
cuts.sort(); FADE = int(.012 * SR); parts, keep, p = [], [], 0
for a, b in cuts + [(n, n)]:
    if a > p: keep.append((p, a))
    p = b
y = np.zeros(0, np.float32); tmap = []
room = x[(lambda q: slice(q * HOP, (q + 20) * HOP))(int(np.argmin(np.convolve(db, np.ones(20), "valid"))))]
for a, b in keep:
    seg = x[a * HOP:b * HOP].copy()
    for at, extra in sorted((q for q in adds if a < q[0] < b), reverse=True):  # a longer pause is filled with the room's own quiet. Last one first: an earlier one would move the place of the later one
        k = (at - a) * HOP; seg = np.r_[seg[:k], np.resize(np.r_[room, room[::-1]], int(extra * SR)), seg[k:]]
    if len(y):
        k = min(FADE, len(y), len(seg)); r = np.linspace(0, np.pi / 2, k, dtype=np.float32); y[-k:] = y[-k:] * np.cos(r) + seg[:k] * np.sin(r); tmap.append((a / 100, (len(y) - k) / SR)); y = np.r_[y, seg[k:]]
    else: y = seg; tmap.append((a / 100, 0.))
A0 = np.array([m[0] for m in tmap]); ends = np.array([b / 100 for a, b in keep])
def move(t):
    k = max(0, int(np.searchsorted(A0, t, "right")) - 1); base = min(t, ends[k]); return tmap[k][1] + base - tmap[k][0] + sum(e for q, e in adds if keep[k][0] < q < base * 100)
pad = max(0, LEAD - first / 100)
if pad: y = np.r_[np.resize(np.r_[room, room[::-1]], int(pad * SR)), y]
for w in words: s, e = move(w["s"]), move(w["e"]); w["s"], w["e"] = round(max(0, pad + s), 2), round(pad + max(s + .04, e), 2)
tmp = out / "voice.tmp.wav"
with wave.open(str(tmp), "wb") as f: f.setparams((1, 2, SR, 0, "NONE", "")); f.writeframes((np.clip(y, -1, 1) * 32767).astype("<i2").tobytes())
m = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(tmp), "-af", "loudnorm=I=-17:TP=-2:LRA=7:print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr; m = json.loads(m[m.rindex("{"):m.rindex("}") + 1])
gain = min(-17 - float(m["input_i"]), 20); subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(tmp), "-af", f"volume={gain:.2f}dB,alimiter=limit=0.79:level=false", "-ar", str(SR), str(out / "voice.wav")], check=True); tmp.unlink()  # one even gain: the performance is not squashed

# ---------- does a long silence cover a word? Then it cuts a phrase in two ----------
z = load(out / "voice.wav", SR); z = 20 * np.log10(np.sqrt((z[:len(z) // HOP * HOP].reshape(-1, HOP) ** 2).mean(1)) + 1e-7)
stray = [{"at": round(a / 100, 2), "until": round(b / 100, 2), "word": w["w"]} for a, b in runs(z < gate + gain) if b - a > 50 for w in words if min(b / 100, w["e"]) - max(a / 100, w["s"]) > .6 * (w["e"] - w["s"])]

# ---------- listen again: did every word survive? ----------
plain = lambda q: "".join(k for k in q if k.isalpha() and k not in NUM and k not in ("cc", "cubic", "centimeter", "centimeters", "dollar", "dollars", "hundred", "thousand", "point"))  # numbers and units are written in too many ways to compare
done_audio, same = load(out / "voice.wav", 16000), 0
for hint in (" ".join(l["text"] for l in lines)[:600], None):  # a long hint can make the recogniser skip sentences, so it gets a second chance without one
    after = plain(key(h[0]) for h in listen(done_audio, hint)); same = max([same] + [difflib.SequenceMatcher(None, plain(q), after, False).ratio() for q in (A, B)])
    if same > .97: break
if rec.resolve().parent != out.resolve() or not rec.stem.startswith("voice-original"): shutil.copy2(rec, out / f"voice-original{rec.suffix.lower()}")
for l in lines:
    l["words"] = [{k: w[k] for k in ("w", "s", "e", "guess") if k in w} for w in words if w["line"] == l["line"]]; l["start"], l["end"] = l["words"][0]["s"], l["words"][-1]["e"]; l.pop("topic")
dur = round(len(y) / SR, 2); (out / "timing.json").write_text(json.dumps({"duration": dur, "lines": lines}, indent=1))
rep = {"ok": same > .93 and not stray, "script_made_from_recording": made, "was_seconds": round(len(x) / SR, 2), "now_seconds": dur, "pauses_changed": changes, "please_check": odd, "words_same_after_editing_%": round(same * 100, 1), "words_a_minute": round(len(words) / (dur / 60))}
if stray: rep["error"], rep["silence_inside_a_phrase"] = "A silence cuts a phrase in two. Listen to voice.wav there.", stray
if same <= .93: rep["error"] = "Some words sound different after editing. Listen to voice.wav."
(video / "review/voice.json").write_text(json.dumps(rep, indent=1)); done(rep, 0 if rep["ok"] else 1)
