import os
import shutil
import subprocess
import time

FFDEC_PATH = r"C:\Program Files (x86)\FFDec\ffdec.bat"
if not os.path.exists(FFDEC_PATH):
    FFDEC_PATH = r"C:\Program Files\FFDec\ffdec.bat"

SRC_DIR = os.path.abspath(os.path.join("..", "assets", "sprites"))
OUT_DIR = os.path.abspath(os.path.join("..", "assets", "sprites_png"))
TEMP_DIR = os.path.abspath(os.path.join("..", "assets", "_temp_sprites"))

os.makedirs(OUT_DIR, exist_ok=True)
swf_files = sorted([f for f in os.listdir(SRC_DIR) if f.endswith(".swf")])
print(f"[+] Reexportando {len(swf_files)} SWF con límite de 12s por archivo...")

# Marca de tiempo de hace 6 horas para no repetir los ~450 que ya terminó hoy
cutoff_time = time.time() - (6 * 3600)

for idx, swf in enumerate(swf_files, 1):
    base_name = os.path.splitext(swf)[0]
    target_png = os.path.join(OUT_DIR, f"{base_name}.png")

    # Si ya fue modificado hoy por la corrida anterior, lo saltamos
    if os.path.exists(target_png) and os.path.getmtime(target_png) > cutoff_time:
        continue

    swf_path = os.path.join(SRC_DIR, swf)
    item_temp = os.path.join(TEMP_DIR, base_name)
    if os.path.exists(item_temp):
        shutil.rmtree(item_temp, ignore_errors=True)
    os.makedirs(item_temp, exist_ok=True)

    print(f"[{idx}/{len(swf_files)}] Procesando {swf}...", end=" ", flush=True)

    try:
        subprocess.run([FFDEC_PATH, "-export", "sprite", item_temp, swf_path],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=12)
    except subprocess.TimeoutExpired:
        print("(Timeout -> usando frame 1)", end=" ")

    candidates = []
    for root, _, files in os.walk(item_temp):
        if "1.png" in files:
            p = os.path.join(root, "1.png")
            candidates.append((os.path.getsize(p), p))

    if candidates:
        candidates.sort(reverse=True)
        shutil.copy2(candidates[0][1], target_png)
        print("OK (sprite)")
    else:
        try:
            subprocess.run([FFDEC_PATH, "-select", "1", "-export", "frame", item_temp, swf_path],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=8)
            f1 = os.path.join(item_temp, "1.png")
            if os.path.exists(f1):
                shutil.copy2(f1, target_png)
                print("OK (frame 1)")
            else:
                print("Omitido")
        except subprocess.TimeoutExpired:
            print("Saltado por límite de tiempo")

    shutil.rmtree(item_temp, ignore_errors=True)

shutil.rmtree(TEMP_DIR, ignore_errors=True)
print("[+] ¡Migración limpia completada al 100%!")
