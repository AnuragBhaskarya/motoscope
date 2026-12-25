"""Motion blur for fast frames only. Used by `studio.mjs render`.
blur.py find <clip.mp4> <first frame number>           -> JSON list of in-between moments to draw
blur.py mix <clip.mp4> <moments.json> <folder> <out>   -> the clip with those moments mixed into its fast frames
A camera shutter stays open for part of each frame. Half a frame looks natural; still text is left untouched."""
import json, subprocess, sys
from pathlib import Path
import numpy as np

SHUTTER, SLOW, FAST = .5, 3.5, 16  # how fast the picture must change (0-255) for 4 and for 8 in-between moments
W, H = 1920, 1080
def pipe(src, size, fmt): return subprocess.Popen(["ffmpeg", "-v", "error", "-i", src, "-vf", f"scale={size[0]}:{size[1]}:flags=area,format={fmt}", "-f", "rawvideo", "-"], stdout=subprocess.PIPE)

if sys.argv[1] == "find":
    x = np.frombuffer(pipe(sys.argv[2], (192, 108), "gray").stdout.read(), np.uint8).reshape(-1, 108, 192).astype(np.float32); first = int(sys.argv[3])
    d = np.abs(np.diff(x, axis=0)).mean((1, 2)); d = np.r_[d[:1], d] if len(d) else np.zeros(len(x)); near = np.maximum(d, np.r_[d[1:], 0])  # a frame moves if it differs from the one before or after
    out = []
    for i, v in enumerate(near):
        n = 0 if v < SLOW else 4 if v < FAST else 8
        if n: out.append({"frame": i, "times": [round(first + i + SHUTTER * k / n, 4) for k in range(n)]})
    print(json.dumps(out))
else:
    import cv2
    src, jobs, folder, out = sys.argv[2], json.loads(Path(sys.argv[3]).read_text()), Path(sys.argv[4]), sys.argv[5]; cv2.setNumThreads(2)
    todo, k = {}, 0
    for j in jobs: todo[j["frame"]] = range(k, k + len(j["times"])); k += len(j["times"])
    light = (np.arange(256) / 255.) ** 2.2; light = light.astype(np.float32); back = (np.linspace(0, 1, 4096) ** (1 / 2.2) * 255 + .5).astype(np.uint8)
    rd = pipe(src, (W, H), "bgr24")
    wr = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", "30", "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", out], stdin=subprocess.PIPE)
    i = 0
    while True:
        b = rd.stdout.read(W * H * 3)
        if len(b) < W * H * 3: break
        if i in todo:  # mixed as light, not as numbers, so bright edges smear the way a lens shows them
            acc = np.zeros((H, W, 3), np.float32)
            for m in todo[i]: acc += light[cv2.imread(str(folder / f"{m}.jpg"))]
            b = back[(acc / len(todo[i]) * 4095).astype(np.int32)].tobytes()
        wr.stdin.write(b); i += 1
    wr.stdin.close(); sys.exit(wr.wait())
