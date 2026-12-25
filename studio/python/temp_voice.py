"""A stand-in narration until the real voiceover arrives: python temp_voice.py videos/<name>
Reads script.md aloud and passes the recording through voice.py, exactly like a real one. Words that are said wrong go in assets/audio/say.json: {"T100": "tee one hundred"}."""
import json, re, subprocess, sys, wave
from pathlib import Path
import numpy as np
from piper import PiperVoice, SynthesisConfig
here, video = Path(__file__).resolve().parent.parent, Path(sys.argv[1]); out = video / "assets/audio"; out.mkdir(parents=True, exist_ok=True)
say = json.loads((out / "say.json").read_text()) if (out / "say.json").exists() else {}
v = PiperVoice.load(str(here / "models/en_US-ryan-high.onnx")); sr = v.config.sample_rate; buf = [np.zeros(sr // 2, np.float32)]
for l in (video / "script.md").read_text().splitlines():
    s = re.sub(r"\s*\[pause[^\]]*\]\s*", " ", re.sub(r"^\s*\d+\.\s+", "", l.strip()))
    if not s or s.startswith(("#", "---", ">")): buf.append(np.zeros(int(.5 * sr), np.float32)); continue
    for a, b in say.items(): s = s.replace(a, b)
    for part in re.findall(r"[^.?!]+[.?!]*", s.strip()):
        if not re.search(r"\w", part): continue
        a = np.concatenate([c.audio_float_array for c in v.synthesize(part.strip(), SynthesisConfig(length_scale=.95))]); nz = np.where(np.abs(a) > .01)[0]; buf += [a[max(0, nz[0] - 400):nz[-1] + 1200], np.zeros(int(.55 * sr), np.float32)]
x = np.concatenate(buf); x *= .9 / np.abs(x).max(); rec = out / "stand-in.wav"
with wave.open(str(rec), "wb") as w: w.setparams((1, 2, sr, 0, "NONE", "")); w.writeframes((x * 32767).astype("<i2").tobytes())
sys.exit(subprocess.run([sys.executable, "-W", "ignore", str(here / "python/voice.py"), str(rec), str(video)]).returncode)
