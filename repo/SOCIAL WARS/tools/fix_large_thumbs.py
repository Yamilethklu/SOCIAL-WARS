import os
from PIL import Image, ImageDraw

SPRITES_DIR = os.path.abspath(os.path.join("..", "assets", "sprites_png"))
files = [f for f in os.listdir(SPRITES_DIR) if f.endswith(".png")]

print(f"[+] Revisando {len(files)} imágenes para limpiar fondos blancos restantes...")
fixed = 0

for fname in files:
    path = os.path.join(SPRITES_DIR, fname)
    img = Image.open(path).convert("RGBA")
    w, h = img.size
    px = img.load()

    # Recorre todo el borde exterior buscando píxeles blancos opacos (r,g,b > 240)
    border_points = []
    for x in range(0, w, 10):
        border_points.append((x, 0))
        border_points.append((x, h - 1))
    for y in range(0, h, 10):
        border_points.append((0, y))
        border_points.append((w - 1, y))

    modified = False
    for bx, by in border_points:
        r, g, b, a = px[bx, by]
        if a > 200 and r > 240 and g > 240 and b > 240:
            ImageDraw.floodfill(img, (bx, by), (0, 0, 0, 0), thresh=25)
            px = img.load()
            modified = True

    if modified:
        img.save(path)
        fixed += 1
        print(f"  [OK] Fondo blanco eliminado: {fname}")

print(f"[+] ¡Completado! Se limpiaron {fixed} imágenes adicionales.")
