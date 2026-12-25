"""Puts small pictures of a video in a grid with their times: python board.py <folder> <seconds between pictures> <out.jpg>.
Drawn here and not with ffmpeg, because many ffmpeg builds, Homebrew's among them, cannot write text."""
import sys
from pathlib import Path
import cv2, numpy as np

files, step, cols, tiles = sorted(Path(sys.argv[1]).glob("tmp*.jpg")), float(sys.argv[2]), 6, []
for i, f in enumerate(files):
    im = cv2.imread(str(f)); im = cv2.resize(im, (320, round(im.shape[0] * 320 / im.shape[1] / 2) * 2), interpolation=cv2.INTER_AREA); s = f"{i * step:.1f}s"
    (w, h), _ = cv2.getTextSize(s, 0, .45, 1); cv2.rectangle(im, (0, 0), (w + 7, h + 8), (0, 0, 0), -1); cv2.putText(im, s, (3, h + 4), 0, .45, (0, 255, 255), 1, cv2.LINE_AA); tiles.append(im)
tiles += [np.zeros_like(tiles[0])] * (-len(tiles) % cols)
cv2.imwrite(sys.argv[3], np.vstack([np.hstack(tiles[i:i + cols]) for i in range(0, len(tiles), cols)]), [1, 88])
