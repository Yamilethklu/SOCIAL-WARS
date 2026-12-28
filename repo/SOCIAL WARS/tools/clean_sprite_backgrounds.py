import os
from PIL import Image, ImageDraw

SPRITES_DIR = os.path.abspath(os.path.join("..", "assets", "sprites_png"))
files = [f for f in os.listdir(SPRITES_DIR) if f.endswith(".png")]

print(f"[+] Analizando {len(files)} sprites para limpiar fondos sólidos...")
cleaned = 0

for fname in files:
    path = os.path.join(SPRITES_DIR, fname)
    img = Image.open(path).convert("RGBA")
    w, h = img.size
    px = img.load()

    corners = [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)]
    modified = False

    for cx, cy in corners:
        r, g, b, a = px[cx, cy]
        if a > 200:
            ImageDraw.floodfill(img, (cx, cy), (0, 0, 0, 0), thresh=35)
            modified = True

    if modified:
        img.save(path)
        cleaned += 1

print(f"[+] ¡Listo! Se limpiaron {cleaned} sprites con fondo sólido.")
