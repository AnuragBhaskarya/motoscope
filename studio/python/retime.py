"""Rebuild one clip so it plays evenly: python retime.py <clip> <out.mp4> '<json: from, frames, fps, rate>'

Clips are often stored with repeated frames (25 fps film saved as 30), which looks like stutter. This drops the repeats,
then makes every output frame at its exact time, moving pixels between the two nearest real frames when needed.
rate is a number (1 = real speed) or [[seconds, rate], ...] for a smooth speed change."""
import json, os, subprocess, sys
import cv2
import numpy as np

src, out, o = sys.argv[1], sys.argv[2], json.loads(sys.argv[3]); fps, n = o["fps"], o["frames"]
cv2.setNumThreads(1); W, H = 1920, 1080
info = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=r_frame_rate", "-of", "json", src], capture_output=True, text=True).stdout)["streams"][0]
a, b = map(int, info["r_frame_rate"].split("/")); stored = a / b
g = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-vf", "scale=192:108,format=gray", "-fps_mode", "passthrough", "-f", "rawvideo", "-"], capture_output=True).stdout, np.uint8).reshape(-1, 108, 192).astype(np.float32)
d = np.r_[99, np.abs(np.diff(g, axis=0)).mean((1, 2))]; keep = np.arange(len(g)); real = stored
if stored > 29:  # one repeat in every six frames means 25 fps, one in every five means 24
    best = min(((d[p::k][1 if p == 0 else 0:].mean() / (np.median(d) + 1e-6), k, p) for k in (5, 6) for p in range(k)), default=None)
    if best and best[0] < .3: keep = np.array([i for i in range(len(g)) if i % best[1] != best[2] or i == 0]); real = stored * (best[1] - 1) / best[1]
rate = o.get("rate", 1); curve = rate if isinstance(rate, list) else [[0, rate]]
sp = np.interp(np.arange(n) / fps, [c[0] for c in curve], [c[1] for c in curve]); pos = (o.get("from", 0) + np.r_[0, np.cumsum((sp[1:] + sp[:-1]) / 2)] / fps) * real
if pos[-1] > len(keep) - .5: print(json.dumps({"ok": False, "error": f"needs {pos[-1] / real:.2f} s of footage but the clip has {len(keep) / real:.2f} s"})); sys.exit(1)
pos = np.minimum(pos, len(keep) - 1)
j = np.r_[0, np.abs(np.diff(g[keep], axis=0)).mean((1, 2))]; lo, hi = int(pos[0]) + 1, int(np.ceil(pos[-1]))
for k in range(lo, hi + 1):  # the clip itself changes to another shot: it would show as an unplanned cut
    if j[k] > 10 and j[k] > 4 * max(np.r_[j[max(1, k - 3):k], j[k + 1:k + 4], .5]): print(json.dumps({"ok": False, "error": f"changes to another shot at {k / real:.2f} s. Use the part before or after that."})); sys.exit(1)
rd = subprocess.Popen(["ffmpeg", "-v", "error", "-threads", "1", "-i", src, "-vf", f"scale={W}:{H},format=bgr24", "-fps_mode", "passthrough", "-f", "rawvideo", "-"], stdout=subprocess.PIPE)
wr = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-", "-threads", "2", "-c:v", "libx264", "-preset", "veryfast", "-crf", "13", "-pix_fmt", "yuv420p", "-g", "15", out + ".part.mp4"], stdin=subprocess.PIPE)
cache, at = {}, -1
def frame(k):
    global at
    while at < keep[k]:
        x = np.frombuffer(rd.stdout.read(W * H * 3), np.uint8).reshape(H, W, 3); at += 1; cache[at] = x
        for old in [c for c in cache if c < at - 14]: del cache[old]
    return cache[keep[k]]
dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); pair = None; made = 0
hy, hx = np.mgrid[0:H // 2, 0:W // 2].astype(np.float32)
def honest(flow, k):  # 1 where the spot we borrow from really moves the way we assumed, near 0 where it belongs to something else
    there = cv2.remap(flow, hx - k * flow[..., 0], hy - k * flow[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    e = np.hypot(there[..., 0] - flow[..., 0], there[..., 1] - flow[..., 1]).astype(np.float32)
    return np.exp(-cv2.dilate(e, np.ones((5, 5), np.uint8)) / 1.5) + 1e-4
small = lambda x: cv2.cvtColor(cv2.resize(x, (W // 2, H // 2), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY)
for p in pos:
    i = int(p); f = float(p - i)
    if f < .03 or i + 1 >= len(keep): im = frame(i)
    elif f > .97: im = frame(i + 1)
    else:
        A, B = frame(i), frame(i + 1)
        if pair is None or pair[0] != i:
            u, v = small(A), small(B); pair = (i, dis.calc(u, v, None), dis.calc(v, u, None)); pair += tuple(cv2.resize(x, (W, H)) * 2 for x in pair[1:])
        _, f0, g0, F, G = pair; made += 1
        a1 = cv2.remap(A, xx - f * F[..., 0], yy - f * F[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        b1 = cv2.remap(B, xx - (1 - f) * G[..., 0], yy - (1 - f) * G[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        # Where something is uncovered or hidden, only one frame shows the truth. Blending both there leaves a ghost.
        ca, cb = honest(f0, f) * (1 - f), honest(g0, 1 - f) * f
        gap = cv2.absdiff(cv2.resize(a1, (W // 2, H // 2), interpolation=cv2.INTER_AREA), cv2.resize(b1, (W // 2, H // 2), interpolation=cv2.INTER_AREA)).max(2).astype(np.float32)
        w = cb / (ca + cb + 1e-6); hard = np.clip((cv2.GaussianBlur(gap, (0, 0), 2) - 8) / 14, 0, 1)  # the two disagree: take one, do not mix
        w = cv2.resize(cv2.GaussianBlur(w * (1 - hard) + (w > .5) * hard, (0, 0), 1.2).astype(np.float32), (W, H))
        im = cv2.blendLinear(a1, b1, 1 - w, w)
    wr.stdin.write(im.tobytes())
wr.stdin.close(); wr.wait(); rd.kill(); os.replace(out + ".part.mp4", out)
print(json.dumps({"ok": True, "source_fps": round(real, 2), "frames": n, "made_between": made}))
