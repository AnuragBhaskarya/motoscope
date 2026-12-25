"""Removing backgrounds on this computer with withoutBG's open model (about 450 MB, 0.9 GB of memory)."""
import threading

import cv2
import numpy as np
from PIL import Image

from .common import PicError, log

FILES = ("withoutbg-open-weights.onnx.json", "withoutbg-open-weights-backbone.onnx", "withoutbg-open-weights.onnx")
_lock = threading.Lock()
_loaded = {}


def model_file(folder):
    from huggingface_hub import hf_hub_download
    from withoutbg.models import HF_REPO_ID, HF_REVISION

    def fetch(**options):
        return [hf_hub_download(HF_REPO_ID, f, revision=HF_REVISION, cache_dir=folder / "hub", **options)
                for f in FILES][-1]

    try:
        return fetch(local_files_only=True)
    except Exception:
        log("downloading the background removal model once, about 450 MB")
        try:
            return fetch()
        except Exception as e:
            raise PicError(f"could not download the background removal model: {str(e)[:200]}")


def load(folder):
    if folder not in _loaded:
        import onnxruntime as ort
        from withoutbg.models import OpenWeightsModel

        def session(path, providers=None):
            options = ort.SessionOptions()
            options.enable_cpu_mem_arena = options.enable_mem_pattern = False  # gives memory back after use
            return ort.InferenceSession(path, sess_options=options, providers=providers)

        model = OpenWeightsModel(model_path=model_file(folder))
        model._ensure_models_loaded()
        model.routed.session_factory = session
        # for vehicles it would pick a second model that needs over 4 GB of memory. The small one does bikes well
        model.routed.birefnet_categories = set()
        _loaded[folder] = model.routed
    return _loaded[folder]


def box(alpha, margin=0.0):
    ys, xs = np.where(alpha > 14)
    if not len(ys):
        return None
    h, w = alpha.shape
    dx, dy = int((xs.max() - xs.min()) * margin), int((ys.max() - ys.min()) * margin)
    return (max(0, int(xs.min()) - dx), max(0, int(ys.min()) - dy),
            min(w, int(xs.max()) + 1 + dx), min(h, int(ys.max()) + 1 + dy))


def drop_specks(alpha):
    """Remove small loose bits. Returns the result and the number of large pieces."""
    _, labels, stats, _ = cv2.connectedComponentsWithStats((alpha > 24).astype(np.uint8), connectivity=8)
    areas = stats[1:, cv2.CC_STAT_AREA]
    if not len(areas):
        return alpha, 0
    keep = np.isin(labels, np.flatnonzero(areas >= max(64, areas.max() * 0.012)) + 1).astype(np.uint8)
    keep = cv2.dilate(keep, np.ones((5, 5), np.uint8))
    return np.where(keep > 0, alpha, 0).astype(np.uint8), int((areas > areas.max() * 0.1).sum())


def clean_edges(rgb, alpha):
    """Replace the old background's colour in soft edges with the colour of the subject next to them."""
    solid = (alpha > 242).astype(np.float32)
    size = (0, 0)
    weight = cv2.GaussianBlur(solid, size, 2.5)
    near = cv2.GaussianBlur(rgb.astype(np.float32) * solid[..., None], size, 2.5) / np.maximum(weight, 1e-3)[..., None]
    soft = (alpha > 0) & (alpha <= 242) & (weight > 0.02)
    out = rgb.copy()
    out[soft] = np.clip(near[soft], 0, 255).astype(np.uint8)
    return out


def touching(alpha):
    """Sides of the picture where the subject runs out of the frame."""
    sides = {"left": alpha[:, :2], "right": alpha[:, -2:], "top": alpha[:2], "bottom": alpha[-2:]}
    return [k for k, v in sides.items() if (v > 128).mean() > 0.03]


def remove_background(im, folder):
    """Returns the trimmed cutout and notes about it."""
    im = im.convert("RGB")
    with _lock:
        model = load(folder)
        alpha = np.asarray(model.estimate_alpha(im)[0])
        area = box(alpha, 0.08)
        # the model sees a small copy, so look again at just the subject when it is small in the picture
        if area and (area[2] - area[0]) * (area[3] - area[1]) < 0.6 * im.width * im.height:
            closer = np.asarray(model.estimate_alpha(im.crop(area))[0])
            if (closer > 128).sum() > 0.6 * (alpha > 128).sum():
                alpha = np.zeros_like(alpha)
                alpha[area[1]:area[3], area[0]:area[2]] = closer
    alpha, pieces = drop_specks(alpha)
    share = float((alpha > 128).mean())
    if share < 0.01:
        raise PicError("no clear subject to cut out. Use the whole picture or another one", rejected="no subject")
    if share > 0.95:
        raise PicError("the subject fills the whole picture, so there is no background to remove", rejected="no background")
    notes = {}
    if sides := touching(alpha):
        notes["cut_off"] = sides
    if pieces > 1:
        notes["pieces"] = pieces
    rgba = np.dstack([clean_edges(np.asarray(im), alpha), alpha])
    return Image.fromarray(rgba, "RGBA").crop(box(alpha)), notes
