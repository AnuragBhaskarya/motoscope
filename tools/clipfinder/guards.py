"""Checks that keep presenters and empty frames out of the clips."""
import sys
import threading
import types

import numpy as np
from PIL import Image, ImageOps

# mtcnn-opencv imports imghdr, which Python 3.13 removed. It only needs it for a function we don't use.
sys.modules.setdefault("imghdr", types.ModuleType("imghdr"))

SURE = 0.90
VERY_SURE = 0.995
_lock = threading.Lock()
_detector = None


def face_score(im):
    """Confidence that a face is visible, 0 to 1. Helmeted riders normally score 0.
    Distant presenters only show up in HD frames, so those are checked at up to 1280 pixels."""
    global _detector
    im = im.convert("RGB")
    scale = min(1280, max(640, max(im.size))) / max(im.size)
    im = im.resize((max(48, round(im.width * scale)), max(48, round(im.height * scale))), Image.BILINEAR)
    with _lock:  # the detector is not thread safe
        if _detector is None:
            from mtcnn_cv2 import MTCNN
            _detector = MTCNN(min_face_size=20)
        found = _detector.detect_faces(np.array(im))
    return max((float(f["confidence"]) for f in found), default=0.0)


def has_face(im):
    # small preview frames hide detail, so there any hit counts
    return face_score(im) >= (SURE if max(im.size) > 640 else 0.7)


def is_blank(im):
    """Black, white or single-colour frame, such as a fade."""
    grey = np.asarray(ImageOps.grayscale(im), dtype=float)
    return float((np.abs(grey - np.median(grey)) < 12).mean()) > 0.97


def usable(im):
    return not is_blank(im) and not has_face(im)


def talking_head(images):
    """True if a face is very clear in at least one frame. Wheels and fuel caps can score up to
    about 0.98, while every real presenter tested went above 0.995 in some frame."""
    return max((face_score(im) for im in images), default=0) >= VERY_SURE


def is_still(images):
    """True if nothing moves: a photo or a static graphic."""
    small = [np.asarray(ImageOps.grayscale(im).resize((64, 36)), dtype=float) for im in images]
    return all(np.abs(a - small[0]).mean() < 1 for a in small[1:])


def fingerprint(im):
    """64 bits describing a frame, which survive re-encoding."""
    grey = np.asarray(ImageOps.grayscale(im).resize((9, 8), Image.BILINEAR), dtype=int)
    bits = (grey[:, 1:] > grey[:, :-1]).flatten()
    return f"{int(''.join('1' if b else '0' for b in bits), 2):016x}"


def appeal(im):
    """Rough 0 to 1 score for how well a frame works as B-roll: sharp, colourful, well lit, not a graphic."""
    rgb = np.asarray(im.convert("RGB").resize((160, 90)), dtype=float)
    grey = rgb.mean(axis=2)
    sharp = min(1, np.abs(np.diff(grey, axis=1)).mean() / 12)
    rg, yb = rgb[..., 0] - rgb[..., 1], (rgb[..., 0] + rgb[..., 1]) / 2 - rgb[..., 2]
    colour = min(1, (np.hypot(rg.std(), yb.std()) + 0.3 * np.hypot(rg.mean(), yb.mean())) / 60)
    light = max(0, 1 - abs(grey.mean() - 120) / 120)
    # titles and charts have large areas of one exact shade
    flat = np.bincount(grey.astype(int).flatten(), minlength=256).max() / grey.size
    return (sharp + colour + light) / 3 * (0.3 if flat > 0.35 else 1)


def different(a, b):
    small = [np.asarray(ImageOps.grayscale(im).resize((32, 18)), dtype=float) for im in (a, b)]
    return np.abs(small[0] - small[1]).mean() > 20
