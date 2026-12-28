import os
from PIL import Image

TILES_DIR = os.path.join("..", "assets", "terrain_tiles")
TARGET_W, TARGET_H = 548, 274

print("[+] Normalizando el tamaño de las 30 losetas de terreno a 548x274 px...")

for i in range(1, 31):
    path = os.path.join(TILES_DIR, f"{i}.png")
    if not os.path.exists(path):
        continue

    img = Image.open(path).convert("RGBA")
    if img.size != (TARGET_W, TARGET_H):
        canvas = Image.new("RGBA", (TARGET_W, TARGET_H), (0, 0, 0, 0))
        # Centra la loseta recortada dentro del lienzo estándar de 548x274
        offset_x = (TARGET_W - img.width) // 2
        offset_y = (TARGET_H - img.height) // 2
        canvas.paste(img, (offset_x, offset_y))
        canvas.save(path)
        print(f"  [OK] {i}.png ajustado de {img.size} a {TARGET_W}x{TARGET_H}")
    else:
        print(f"  [OK] {i}.png ya mide {TARGET_W}x{TARGET_H}")

print("[+] ¡Todas las losetas quedaron uniformes!")
