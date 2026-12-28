import os
import subprocess

# Ajusta esta ruta si instalaste JPEXS en otro directorio
FFDEC_PATH = r"C:\Program Files (x86)\FFDec\ffdec.bat"
if not os.path.exists(FFDEC_PATH):
    FFDEC_PATH = r"C:\Program Files\FFDec\ffdec.bat"

SRC_DIR = os.path.abspath(os.path.join("..", "assets", "sprites"))
OUT_DIR = os.path.abspath(os.path.join("..", "assets", "sprites_png"))
TEMP_DIR = os.path.abspath(os.path.join("..", "assets", "_temp_export"))

os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(TEMP_DIR, exist_ok=True)

swf_files = [f for f in os.listdir(SRC_DIR) if f.endswith(".swf")]
print(f"[+] Encontrados {len(swf_files)} archivos SWF en {SRC_DIR}")

for idx, swf in enumerate(swf_files, 1):
    base_name = os.path.splitext(swf)[0]
    target_png = os.path.join(OUT_DIR, f"{base_name}.png")

    # Si ya existe en sprites_png, lo saltamos para no repetir trabajo
    if os.path.exists(target_png):
        continue

    swf_path = os.path.join(SRC_DIR, swf)
    item_temp = os.path.join(TEMP_DIR, base_name)
    os.makedirs(item_temp, exist_ok=True)

    # Exporta únicamente el primer fotograma (frame 1) en PNG transparente
    cmd = [FFDEC_PATH, "-select", "1", "-export", "frame", item_temp, swf_path]
    subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    exported_frame = os.path.join(item_temp, "1.png")
    if os.path.exists(exported_frame):
        os.replace(exported_frame, target_png)
        print(f"[{idx}/{len(swf_files)}] Exportado: {base_name}.png")
    else:
        print(f"[{idx}/{len(swf_files)}] Omitido (sin frame 1): {swf}")

print("[+] ¡Migración masiva completada!")
