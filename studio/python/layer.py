"""Put a cutout back at its place in the photo it came from, as a full-size see-through layer: python layer.py <photo> <cutout.png> <out.png>
The studio's PhotoDepth puts numbers between the photo and this layer."""
import json, sys
import cv2, numpy as np
photo, cut = cv2.imread(sys.argv[1]), cv2.imread(sys.argv[2], cv2.IMREAD_UNCHANGED); h, w = cut.shape[:2]; H, W = photo.shape[:2]
r = cv2.matchTemplate(photo, cut[..., :3], cv2.TM_SQDIFF, mask=cv2.merge([(cut[..., 3] > 250).astype(np.uint8) * 255] * 3)); _, _, (x, y), _ = cv2.minMaxLoc(np.nan_to_num(r, nan=1e18, posinf=1e18))
a = cut[..., 3] > 250; off = float(np.abs(photo[y:y + h, x:x + w].astype(int) - cut[..., :3])[a].mean()); out = np.zeros((H, W, 4), np.uint8); out[y:y + h, x:x + w] = cut; cv2.imwrite(sys.argv[3], out)
print(json.dumps({"ok": off < 8, "at": [x, y], "mean_difference": round(off, 2), **({} if off < 8 else {"error": "The cutout does not fit this photo. Make it from the same picture."})}))
