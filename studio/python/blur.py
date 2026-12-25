"""Puts a scene together from its captured pictures, with motion blur on fast frames only. Used by `studio.mjs render`.
A captured picture (a sheet) holds four moments, 2 x 2, because taking the picture costs more than drawing it.
blur.py find <sheets> <frames> <first frame number>  -> JSON list of in-between moments to draw
blur.py mix <scene folder> <frames> <fps> <out.mp4>  -> the finished clip
A camera shutter stays open for part of each frame. Half a frame looks natural; still text is left untouched."""
import json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import cv2, numpy as np

SHUTTER, SLOW, FAST = .5, 3.5, 16  # how fast the picture must change (0-255) for 4 and for 8 moments, the frame itself included
W, H = 1920, 1080
HANDS = max(2, min(6, (os.cpu_count() or 4) // 2))

class Moments:
    """Moments by number, opening each sheet once."""
    def __init__(self, folder): self.folder, self.n, self.sheet = Path(folder), -1, None
    def __getitem__(self, k):
        if k // 4 != self.n:
            self.n = k // 4; self.sheet = cv2.imread(str(self.folder / f"{self.n}.jpg"))
            if self.sheet is None or self.sheet.shape[:2] != (H * 2, W * 2): raise SystemExit(f"Sheet {self.n} in {self.folder} is missing or has the wrong size")
        y, x = divmod(k % 4, 2); return self.sheet[y * H:(y + 1) * H, x * W:(x + 1) * W]

if sys.argv[1] == "find":
    folder, n, first = Path(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
    def small(s): g = cv2.resize(cv2.imread(str(folder / f"{s}.jpg"), cv2.IMREAD_REDUCED_GRAYSCALE_2), (384, 216), interpolation=cv2.INTER_AREA).astype(np.float32); return [g[y:y + 108, x:x + 192] for y in (0, 108) for x in (0, 192)]
    with ThreadPoolExecutor(3) as p: x = np.stack([g for four in p.map(small, range((n + 3) // 4)) for g in four][:n])
    d = np.abs(np.diff(x, axis=0)).mean((1, 2)); d = np.r_[d[:1], d] if len(d) else np.zeros(n); near = np.maximum(d, np.r_[d[1:], 0])  # a frame moves if it differs from the one before or after
    print(json.dumps([{"frame": i, "times": [round(first + i + SHUTTER * k / m, 4) for k in range(1, m)]} for i, v in enumerate(near) if (m := 0 if v < SLOW else 4 if v < FAST else 8)]))
else:
    folder, n, fps, out = Path(sys.argv[2]), int(sys.argv[3]), sys.argv[4], sys.argv[5]; cv2.setNumThreads(2); todo, k = {}, 0
    for j in json.loads((folder / "moments.json").read_text()): todo[j["frame"]] = range(k, k + len(j["times"])); k += len(j["times"])
    light = ((np.arange(256) / 255.) ** 2.2).astype(np.float32); back = (np.linspace(0, 1, 4096) ** (1 / 2.2) * 255 + .5).astype(np.uint8); plain, between = Moments(folder / "plain"), Moments(folder / "between")
    wr = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", fps, "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-vf", "scale=flags=accurate_rnd+full_chroma_int+bicubic:out_color_matrix=bt709:out_range=tv,format=yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", out], stdin=subprocess.PIPE)
    def make(i, b, more):
        if more:  # mixed as light, not as numbers, so bright edges smear the way a lens shows them
            acc = cv2.LUT(b, light)
            for p in more: cv2.accumulate(cv2.LUT(p, light), acc)
            b = back[(acc * (4095 / (len(more) + 1))).astype(np.int32)]
        return np.ascontiguousarray(b).tobytes()
    with ThreadPoolExecutor(HANDS) as pool:  # several frames at once, written in order
        line = []
        for i in range(n):
            line.append(pool.submit(make, i, plain[i], [between[m] for m in todo.get(i, ())]))
            if len(line) > HANDS + 1: wr.stdin.write(line.pop(0).result())
        for x in line: wr.stdin.write(x.result())
    wr.stdin.close(); sys.exit(wr.wait())
