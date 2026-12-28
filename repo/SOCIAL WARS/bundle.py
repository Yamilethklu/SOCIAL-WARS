import sys
import os

# Determina el directorio base dependiendo de si la aplicación está empaquetada con PyInstaller (frozen) o ejecutándose como un script normal
TMP_BUNDLED_DIR = sys._MEIPASS if getattr(sys, 'frozen', None) else "."

# Define las rutas de los directorios internos que están empaquetados dentro de la aplicación
ASSETS_DIR = os.path.join(TMP_BUNDLED_DIR, "assets")
STUB_DIR = os.path.join(TMP_BUNDLED_DIR, "stub")
TEMPLATES_DIR = os.path.join(TMP_BUNDLED_DIR, "templates")
VILLAGES_DIR = os.path.join(TMP_BUNDLED_DIR, "villages")
QUESTS_DIR = os.path.join(VILLAGES_DIR, "quest")
CONFIG_DIR = os.path.join(TMP_BUNDLED_DIR, "config")
CONFIG_PATCH_DIR = os.path.join(CONFIG_DIR, "patch")

# Define el directorio base para los datos externos que no están empaquetados y se ubican junto al ejecutable del servidor
BASE_DIR = "."

# Define las rutas de los directorios externos para el almacenamiento de modificaciones, partidas guardadas y subastas
# ASSETS_DIR = os.path.join(BASE_DIR, "assets")
MODS_DIR = os.path.join(BASE_DIR, "mods")
SAVES_DIR = os.path.join(BASE_DIR, "saves")
AUCTIONS_DIR = os.path.join(BASE_DIR, "auctions")