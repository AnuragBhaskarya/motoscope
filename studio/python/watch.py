"""Check a finished video: python watch.py <video.mp4>. Finds black frames, frozen stretches, moves that stall before a cut and repeated frames, and measures loudness.
"Frozen" means the picture, shrunk to 96x54, changes by less than 0.35 of 255 from one frame to the next."""
import json, re, subprocess, sys
import numpy as np
f = sys.argv[1]; run = lambda a: subprocess.run(a, capture_output=True)
fps = 30; x = np.frombuffer(run(["ffmpeg", "-v", "error", "-i", f, "-vf", f"fps={fps},scale=96:54:flags=area,format=rgb24", "-f", "rawvideo", "-"]).stdout, np.uint8).reshape(-1, 54, 96, 3).astype(np.float32)
d = np.r_[9, np.abs(np.diff(x, axis=0)).mean((1, 2, 3))]; holds, s = [], None
for i, v in enumerate(np.r_[d < .35, False]):
    if v and s is None: s = i
    if not v and s is not None:
        if i - s >= 1.5 * fps: holds.append([round(s / fps, 1), round((i - s) / fps, 1)])
        s = None
black = [round(i / fps, 2) for i in np.where(x.max((1, 2, 3)) < 20)[0]]
m = x.mean((1, 2, 3)); flash = [round(i / fps, 2) for i in range(6, len(m) - 6) if m[i] < .3 * min(m[i - 6:i].max(), m[i + 1:i + 7].max())]
# Moves that stop before the cut, and film with repeated frames, both look like the video got stuck. Measured on a bigger picture.
g2 = np.frombuffer(run(["ffmpeg", "-v", "error", "-i", f, "-vf", f"fps={fps},scale=192:108:flags=area,format=gray", "-f", "rawvideo", "-"]).stdout, np.uint8).reshape(-1, 108, 192).astype(np.float32)
q = np.r_[0, np.abs(np.diff(g2, axis=0)).mean((1, 2))]; stuck, stutter = [], []
for i in range(20, len(q) - 3):
    if q[i] > 15 and q[i] > 2.5 * max(q[i - 1], q[i + 1]):  # a hard change of picture
        peak = q[i - 15:i - 1].max()
        if peak > 5 and q[i - 1] < .35 * peak: stuck.append(round(i / fps, 2))
for i in range(0, len(q) - 30, 15):  # one second at a time
    w = q[i:i + 30]; mid = np.median(w)
    if mid > .8: n = int(sum(w[k] < .2 * mid and w[k - 1] > .6 * mid and w[k + 1] > .6 * mid for k in range(1, 29)));  stutter += [round(i / fps, 1)] if n >= 3 else []
# Large things that keep racing across the screen are tiring to watch. A short change of picture is fine.
rush, s = [], None
for i, v in enumerate(np.r_[q > 10, False]):
    if v and s is None: s = i
    if not v and s is not None:
        if i - s >= .7 * fps: rush.append([round(s / fps, 1), round((i - s) / fps, 1)])
        s = None
snd = run(["ffmpeg", "-hide_banner", "-i", f, "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"]).stderr.decode()[-900:]
g = lambda k: float(re.findall(k + r":\s+(-?[\d.]+)", snd)[-1])
long = [h for h in holds if h[1] > 2.5]
print(json.dumps({"ok": not (long or flash or stuck or stutter or rush), "seconds": round(len(x) / fps, 2), "frozen_over_2.5s": long, "still_1.5s_or_more": holds, "still_share_%": round(sum(h[1] for h in holds) / (len(x) / fps) * 100, 1), "black_frames_at": black[:1] + black[-1:] if black else [], "black_frames": len(black), "dark_flashes_at": flash, "stuck_before_cut_at": stuck, "repeated_frames_at": stutter, "too_fast_at": rush, "loudness_LUFS": g("I"), "range_LU": g("LRA"), "peak_dBFS": g("Peak")}, indent=1))
