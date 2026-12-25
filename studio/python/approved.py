"""Compares scenes with the pictures the user approved. Used by `studio.mjs approved`."""
import json, sys
from pathlib import Path
import cv2, numpy as np
tmp, keep, mode, out, ids = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], sys.argv[4], sys.argv[5:]; changed, rows = [], []
for i, s in enumerate(ids):
    sheet = cv2.imread(str(tmp / f"{i // 4}.jpg")); H, W = sheet.shape[0] // 2, sheet.shape[1] // 2; y, x = divmod(i % 4, 2); now = sheet[y * H:(y + 1) * H, x * W:(x + 1) * W]
    if mode == "save": cv2.imwrite(str(keep / f"{s}.jpg"), now, [1, 90]); continue
    old = cv2.imread(str(keep / f"{s}.jpg"))
    if old is None: changed.append({"scene": s, "what": "has no approved picture"}); continue
    d = np.abs(cv2.GaussianBlur(now, (0, 0), 2).astype(int) - cv2.GaussianBlur(old, (0, 0), 2)).max(2); part = float((d > 24).mean() * 100)
    if part > .4: changed.append({"scene": s, "changed_%": round(part, 1)}); rows.append(np.hstack([old, now]))
if rows: cv2.imwrite(out, np.vstack(rows))
print(json.dumps({"ok": not changed, "scenes": len(ids), "changed": changed, **({"picture": out, "meaning": "left: approved, right: now. Fix the code, or ask the user whether the new look is wanted."} if rows else {})}))
