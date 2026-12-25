"""Downloads what git does not hold, checks each file, and tells the tools' records where this copy of the project is. Run by setup.sh."""
import hashlib, re, sqlite3, sys, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VOICE = "https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/ryan/high/"
FILES = [("tools/mapmaker/data/countries-ind.geojson", "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/v5.1.2/geojson/ne_10m_admin_0_countries_ind.geojson", "3e67a5a6ddeff3247ca8400cd2514fd4a5ac6e5432823b25d610a7028597d45f"),
         ("studio/models/en_US-ryan-high.onnx", VOICE + "en_US-ryan-high.onnx", "b3990d7606e183ec8dbfba70a4607074f162de1a0c412e0180d1ff60bb154eca"),
         ("studio/models/en_US-ryan-high.onnx.json", VOICE + "en_US-ryan-high.onnx.json", "c6d3b98f08315cb4bebf0d49d50fc4ff491b503c64b940cd3d5ca28543b48011")]

def digest(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while b := f.read(1 << 20): h.update(b)
    return h.hexdigest()

def fetch(name, url, want):
    p = ROOT / name
    if p.exists() and digest(p) == want: return print("have", name)
    p.parent.mkdir(parents=True, exist_ok=True); part = p.with_name(p.name + ".part")
    for n in range(3):
        try:
            with urllib.request.urlopen(url, timeout=60) as r, open(part, "wb") as f:
                while b := r.read(1 << 20): f.write(b)
            break
        except OSError as e:
            if n == 2: sys.exit(f"{name} could not be downloaded: {e}")
    if digest(part) != want: part.unlink(); sys.exit(f"{name}: the download is not the expected file. Do not use it. Look at {url}")
    part.rename(p); print("downloaded", name)

for f in FILES: fetch(*f)
from picfinder import settings
from picfinder.cutout import model_file
print("cutout model", model_file(settings.load(home=str(ROOT / "tools/picfinder/data")).models))
for tool, table in (("clipfinder", "clips"), ("picfinder", "pics")):  # saved files are recorded with full paths, which differ on every computer
    db = sqlite3.connect(ROOT / f"tools/{tool}/data/library.db"); n = 0
    for key, file in db.execute(f"select id, file from {table} where file is not null").fetchall():
        m = re.search(r"/(videos/[^/]+/assets/.+)$", file)
        if m and file != str(ROOT / m[1]): db.execute(f"update {table} set file = ? where id = ?", (str(ROOT / m[1]), key)); n += 1
    db.commit(); db.close(); print(tool, "records moved:", n)
