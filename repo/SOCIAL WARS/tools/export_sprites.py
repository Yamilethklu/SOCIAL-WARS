import os
import json
import shutil
import subprocess
from PIL import Image

FFDEC_BAT = r"C:\Program Files (x86)\FFDec\ffdec.bat"
if not os.path.exists(FFDEC_BAT):
    FFDEC_BAT = r"C:\Program Files\FFDec\ffdec.bat"

SPRITES_DIR = os.path.join("..", "assets", "sprites")
OUTPUT_DIR = os.path.join("..", "assets", "sprites_png")
CONFIG_FILE = os.path.join("..", "config", "main.json")
SAVES_DIR = os.path.join("..", "saves")

# Limpia la carpeta anterior para regenerar todos los sprites sin cortes ni halos blancos
if os.path.exists(OUTPUT_DIR):
    shutil.rmtree(OUTPUT_DIR)
os.makedirs(OUTPUT_DIR, exist_ok=True)

config = json.load(open(CONFIG_FILE, "r", encoding="utf-8"))
id_to_img = {str(item["id"]): item.get("img_name", "") for item in config.get("items", [])}

needed_imgs = set()
for fname in os.listdir(SAVES_DIR):
    if fname.endswith(".save.json"):
        save_data = json.load(open(os.path.join(SAVES_DIR, fname), "r", encoding="utf-8"))
        for m in save_data.get("maps", []):
            items = m.get("items", {})
            entries = items if isinstance(items, list) else items.values()
            for entry in entries:
                raw_names = id_to_img.get(str(entry[0]), "")
                for name in raw_names.split(","):
                    if name.strip():
                        needed_imgs.add(name.strip())

print(f"[+] Exportando {len(needed_imgs)} sprites completos y con transparencia real...")

for name in sorted(needed_imgs):
    swf_path = os.path.join(SPRITES_DIR, f"{name}.swf")
    out_png = os.path.join(OUTPUT_DIR, f"{name}.png")
    if not os.path.exists(swf_path):
        continue

    temp_folder = os.path.join(OUTPUT_DIR, f"_tmp_{name}")
    # Exporta los sprites internos (DefineSprite) completos sin recortar al tamaño del Stage
    cmd = [FFDEC_BAT, "-select", "1", "-export", "sprite", temp_folder, swf_path]
    subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    # Busca el primer PNG generado dentro de las subcarpetas de DefineSprite
    found_png = None
    for root, dirs, files in os.walk(temp_folder):
        for f in sorted(files):
            if f.endswith(".png"):
                found_png = os.path.join(root, f)
                break
        if found_png:
            break

    # Si el .swf no tenía DefineSprite y era un frame directo, exporta el frame completo
    if not found_png:
        cmd_frame = [FFDEC_BAT, "-select", "1", "-export", "frame", temp_folder, swf_path]
        subprocess.run(cmd_frame, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        candidate = os.path.join(temp_folder, "1.png")
        if os.path.exists(candidate):
            found_png = candidate

    if found_png and os.path.exists(found_png):
        img = Image.open(found_png).convert("RGBA")
        # Recorta únicamente los bordes 100% transparentes
        bbox = img.getbbox()
        if bbox:
            img = img.crop(bbox)
        img.save(out_png)
        print(f"  [OK] {name}.png ({img.width}x{img.height})")

    if os.path.exists(temp_folder):
        shutil.rmtree(temp_folder)

print("[+] ¡Exportación completa sin cortes ni halos blancos!")
