import os
from PIL import Image

PNG_DIR = os.path.join("..", "assets", "sprites_png")

print("[+] Limpiando todo resto blanco interior/exterior y recortando bordes...")

for fname in sorted(os.listdir(PNG_DIR)):
    if not fname.endswith(".png"):
        continue

    path = os.path.join(PNG_DIR, fname)
    img = Image.open(path).convert("RGBA")
    w, h = img.size
    pixels = img.load()

    for y in range(h):
        for x in range(w):
            r, g, b, a = pixels[x, y]
            if a == 0:
                continue
            # Elimina cualquier blanco puro o casi blanco (incluye huecos entre hojas de árboles)
            if r > 242 and g > 242 and b > 242:
                pixels[x, y] = (0, 0, 0, 0)
            # Elimina el verde chroma de máscaras
            elif r < 30 and (150 <= g <= 210) and (80 <= b <= 140):
                pixels[x, y] = (0, 0, 0, 0)

    # Recorta el espacio transparente sobrante alrededor de la imagen para centrar mejor el anclaje
    bbox = img.getbbox()
    if bbox:
        img = img.crop(bbox)

    img.save(path)
    print(f"  [OK] {fname}")

print("[+] ¡Sprites limpios y recortados al 100%!")
