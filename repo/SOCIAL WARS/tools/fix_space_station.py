import os
import shutil
import subprocess
from PIL import Image

FFDEC = r"C:\Program Files (x86)\FFDec\ffdec.bat"
if not os.path.exists(FFDEC):
    FFDEC = r"C:\Program Files\FFDec\ffdec.bat"

swf_path = os.path.abspath(os.path.join("..", "assets", "sprites", "0199_space_station.swf"))
out_png = os.path.abspath(os.path.join("..", "assets", "sprites_png", "0199_space_station.png"))
tmp_dir = os.path.abspath("_tmp_sp")

if os.path.exists(tmp_dir):
    shutil.rmtree(tmp_dir, ignore_errors=True)
os.makedirs(tmp_dir, exist_ok=True)

subprocess.run([FFDEC, "-export", "sprite", tmp_dir, swf_path], stdout=subprocess.DEVNULL)

cands = []
for root, _, files in os.walk(tmp_dir):
    for f in files:
        if f.endswith(".png"):
            p = os.path.join(root, f)
            im = Image.open(p)
            cands.append((im.width * im.height, os.path.getsize(p), p))

cands.sort(reverse=True)
best_png = cands[0][2]

img = Image.open(best_png).convert("RGBA")
w, h = img.size
px = img.load()
vis = set()

for y in range(h):
    for x in range(w):
        if (x, y) not in vis and px[x, y][3] > 20:
            comp = set()
            st = [(x, y)]
            comp.add((x, y))
            while st:
                cx, cy = st.pop()
                for nx, ny in ((cx+1, cy), (cx-1, cy), (cx, cy+1), (cx, cy-1)):
                    if 0 <= nx < w and 0 <= ny < h and (nx, ny) not in comp and px[nx, ny][3] > 20:
                        comp.add((nx, ny))
                        st.append((nx, ny))
            vis.update(comp)
            if len(comp) < 5000:
                for pt in comp:
                    px[pt] = (0, 0, 0, 0)

bbox = img.getbbox()
if bbox:
    img = img.crop(bbox)
img.save(out_png)
shutil.rmtree(tmp_dir, ignore_errors=True)
print("[OK] Estación espacial completa con 2 torres guardada desde:", best_png)
