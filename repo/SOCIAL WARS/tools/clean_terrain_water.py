import os
from PIL import Image, ImageDraw

TILES_DIR = os.path.abspath(os.path.join("..", "assets", "terrain_tiles"))

# Dejamos 1.png (agua base) intacta y limpiamos el agua exterior de 2.png a 30.png
for i in range(2, 31):
    path = os.path.join(TILES_DIR, f"{i}.png")
    if not os.path.exists(path):
        continue

    img = Image.open(path).convert("RGBA")
    w, h = img.size
    px = img.load()

    # Puntos alrededor del perímetro donde hay agua azul oscura
    samples = [
        (w // 2, 10), (w // 2, h - 10),
        (10, h // 2), (w - 10, h // 2),
        (w // 4, h // 4), (3 * w // 4, h // 4),
        (w // 4, 3 * h // 4), (3 * w // 4, 3 * h // 4)
    ]

    for sx, sy in samples:
        r, g, b, a = px[sx, sy]
        # Si el píxel es azul marino oscuro (agua profunda), lo hacemos transparente
        if a > 200 and b > 120 and r < 50 and g < 115:
            ImageDraw.floodfill(img, (sx, sy), (0, 0, 0, 0), thresh=28)

    img.save(path)
    print(f"[OK] Agua exterior transparentada en {i}.png")
