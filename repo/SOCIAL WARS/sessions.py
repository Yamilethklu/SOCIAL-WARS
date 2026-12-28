import json
import os
import copy
import uuid
import random
from flask import session

# Importaciones internas del proyecto
from version import version_code
from engine import timestamp_now
from version import migrate_loaded_save
from constants import Quests
from bundle import VILLAGES_DIR, QUESTS_DIR, SAVES_DIR

# Diccionarios en memoria para almacenar las bases/aldeas cargadas
__villages = {}  # TODOS los vecinos estáticos (NPCs)
__quests = {}    # TODAS las misiones estáticas
__saves = {}     # TODAS las partidas guardadas de los jugadores

'''Estructura de ejemplo en memoria para __saves:
__saves = {
    "USERID_1": {
        "playerInfo": {
            ...
            "pid": "USERID_1",
            ...
        },
        "maps": [{...},{...}],
        "privateState": {...}
    },
    "USERID_2": {...}
}'''

# Carga la plantilla de la base inicial para nuevos jugadores
__initial_village = json.load(open(os.path.join(VILLAGES_DIR, "initial.json")))


# ==========================================
# CARGA DE PARTIDAS, VECINOS Y MISIONES
# ==========================================

def load_saves():
    """Carga en memoria todas las partidas guardadas desde la carpeta SAVES_DIR."""
    global __saves

    # Limpia las partidas en memoria antes de recargar
    __saves = {}

    # Verifica que exista la carpeta de guardados; si no existe, la crea
    if not os.path.exists(SAVES_DIR):
        try:
            print(f"Creating '{SAVES_DIR}' folder...")
            os.mkdir(SAVES_DIR)
        except:
            print(f"Could not create '{SAVES_DIR}' folder.")
            exit(1)
    if not os.path.isdir(SAVES_DIR):
        print(f"'{SAVES_DIR}' is not a folder... Move the file somewhere else.")
        exit(1)

    # Recorre cada archivo en la carpeta de guardados (/saves)
    for file in os.listdir(SAVES_DIR):
        print(f" * Loading SAVE: village at {file}... ", end='')
        try:
            save = json.load(open(os.path.join(SAVES_DIR, file)))
        except json.decoder.JSONDecodeError as e:
            print("Corrupted JSON.")
            continue
        # Valida que el archivo pertenezca a Social Wars y tenga estructura correcta
        if not is_valid_village(save):
            print("Invalid Save")
            continue
        USERID = save["playerInfo"]["pid"]
        print("PLAYER USERID:", USERID)
        __saves[str(USERID)] = save
        # Verifica la versión del guardado y migra los datos si es una versión antigua
        modified = migrate_loaded_save(save)
        if modified:
            save_session(USERID)


def load_static_villages():
    """Carga en memoria los vecinos estáticos (NPCs) desde la carpeta VILLAGES_DIR."""
    global __villages

    # Limpia los vecinos estáticos en memoria
    __villages = {}

    # Lee todos los archivos .json de /villages excepto initial.json
    for file in os.listdir(VILLAGES_DIR):
        if file == "initial.json" or not file.endswith(".json"):
            continue
        print(f" * Loading STATIC NEIGHBOUR: village at {file}... ", end='')
        village = json.load(open(os.path.join(VILLAGES_DIR, file)))
        if not is_valid_village(village):
            print("Invalid neighbour")
            continue
        USERID = village["playerInfo"]["pid"]
        print("STATIC USERID:", USERID)
        __villages[str(USERID)] = village


def load_quests():
    """Carga en memoria los mapas de misiones desde la carpeta QUESTS_DIR."""
    global __quests

    # Limpia las misiones en memoria
    __quests = {}

    # Lee cada misión estática en /villages/quest
    for file in os.listdir(QUESTS_DIR):
        print(f" * Loading ", end='')
        village = json.load(open(os.path.join(QUESTS_DIR, file)))
        if not is_valid_village(village):
            print("Invalid Quest")
            continue
        QUESTID = village["playerInfo"]["pid"]
        assert file.split(".")[0] == QUESTID
        quest_name = Quests.QUEST[QUESTID] if QUESTID in Quests.QUEST else "?"
        print(quest_name)
        __quests[str(QUESTID)] = village


# ==========================================
# CREACIÓN DE NUEVA BASE / PARTIDA
# ==========================================

def new_village() -> str:
    """Crea una nueva partida con un UUID único basado en initial.json y la guarda en disco."""
    # Genera un identificador único de usuario (USERID)
    USERID: str = str(uuid.uuid4())
    assert USERID not in all_userid()
    # Crea una copia profunda de la base inicial
    village = copy.deepcopy(__initial_village)
    # Configura los valores personalizados del nuevo jugador
    village["version"] = None  # No se asigna versión aquí; migrate_loaded_save() lo hace
    village["playerInfo"]["pid"] = USERID
    village["maps"][0]["timestamp"] = timestamp_now()
    # Asegura que el juego inicialice los objetivos llamando a darts_reset
    village["privateState"]["timeStampDartsReset"] = 0
    # Migra/inicializa campos faltantes según la versión actual
    migrate_loaded_save(village)
    # Almacena la partida en memoria
    __saves[USERID] = village
    # Guarda el archivo .save.json en disco
    save_session(USERID)
    print("Done.")
    return USERID


# ==========================================
# FUNCIONES DE ACCESO Y CONSULTA DE SESIÓN
# ==========================================

def all_saves_userid() -> list:
    """Devuelve una lista con el USERID de todas las partidas guardadas de jugadores."""
    return list(__saves.keys())


def all_userid() -> list:
    """Devuelve una lista con el USERID de todas las bases (vecinos, jugadores y misiones)."""
    return list(__villages.keys()) + list(__saves.keys()) + list(__quests.keys())


def save_info(USERID: str) -> dict:
    """Devuelve un resumen básico (ID, nombre, experiencia y nivel) de un jugador guardado."""
    save = __saves[USERID]
    default_map = save["playerInfo"]["default_map"]
    empire_name = str(save["playerInfo"]["name"])
    xp = save["maps"][default_map]["xp"]
    level = save["maps"][default_map]["level"]
    return{"userid": USERID, "name": empire_name, "xp": xp, "level": level}


def all_saves_info() -> list:
    """Devuelve una lista con el resumen básico de todos los jugadores guardados."""
    saves_info = []
    for userid in __saves:
        saves_info.append(save_info(userid))
    return list(saves_info)


def session(USERID: str) -> dict:
    """Obtiene los datos completos de la sesión de un jugador por su USERID."""
    assert(isinstance(USERID, str))
    return __saves[USERID] if USERID in __saves else None


def neighbor_session(USERID: str) -> dict:
    """Busca y devuelve los datos de una base vecina (ya sea jugador, misión o vecino estático)."""
    assert(isinstance(USERID, str))
    if USERID in __saves:
        return __saves[USERID]
    if USERID in __quests:
        return __quests[USERID]
    if USERID in __villages:
        return __villages[USERID]


def fb_friends_str(USERID: str) -> list:
    """Genera la lista de amigos (ID y foto de perfil) simulando la respuesta de Facebook."""
    friends = []
    # Agrega los vecinos estáticos (excluyendo los IDs especiales del General Mike)
    for key in __villages:
        vill = __villages[key]
        if vill["playerInfo"]["pid"] == "100000030" \
           or vill["playerInfo"]["pid"] == "100000031":  # General Mike
            continue
        frie = {}
        frie["uid"] = vill["playerInfo"]["pid"]
        frie["pic_square"] = vill["playerInfo"]["pic"]
        friends += [frie]
    # Agrega a los demás jugadores reales guardados en el servidor
    for key in __saves:
        vill = __saves[key]
        if vill["playerInfo"]["pid"] == USERID:
            continue
        frie = {}
        frie["uid"] = vill["playerInfo"]["pid"]
        frie["pic_square"] = vill["playerInfo"]["pic"]
        friends += [frie]
    return friends


def neighbors(USERID: str):
    """Construye la lista completa de vecinos con sus recursos (oro, madera, petróleo, acero, nivel y XP)."""
    neighbors = []
    # Agrega los vecinos estáticos (excluyendo al General Mike)
    for key in __villages:
        vill = __villages[key]
        if vill["playerInfo"]["pid"] == "100000030" \
           or vill["playerInfo"]["pid"] == "100000031":  # General Mike
            continue
        neigh = vill["playerInfo"]
        neigh = json.loads(json.dumps(vill["playerInfo"]))
        neigh["xp"] = vill["maps"][0]["xp"]
        neigh["level"] = vill["maps"][0]["level"]
        neigh["gold"] = vill["maps"][0]["gold"]
        neigh["wood"] = vill["maps"][0]["wood"]
        neigh["oil"] = vill["maps"][0]["oil"]
        neigh["steel"] = vill["maps"][0]["steel"]
        neighbors += [neigh]
    # Agrega a otros jugadores guardados (clonando playerInfo para no alterar los datos en memoria)
    for key in __saves:
        vill = __saves[key]
        if vill["playerInfo"]["pid"] == USERID:
            continue
        neigh = json.loads(json.dumps(vill["playerInfo"]))
        neigh["xp"] = vill["maps"][0]["xp"]
        neigh["level"] = vill["maps"][0]["level"]
        neigh["gold"] = vill["maps"][0]["gold"]
        neigh["wood"] = vill["maps"][0]["wood"]
        neigh["oil"] = vill["maps"][0]["oil"]
        neigh["steel"] = vill["maps"][0]["steel"]
        neighbors += [neigh]
    return neighbors


# ==========================================
# VALIDACIÓN Y PERSISTENCIA EN DISCO
# ==========================================

def is_valid_village(save: dict):
    """Valida que el archivo JSON tenga estructura de Social Wars (y no de Social Empires por error)."""
    if "playerInfo" not in save or "maps" not in save or "privateState" not in save:
        return False
    for map in save["maps"]:
        # Social Wars usa 'oil' y 'steel', mientras que Social Empires usaba 'stone' y 'food'
        if "oil" not in map or "steel" not in map:
            return False
        if "stone" in map or "food" in map:
            return False
        if "items" not in map:
            return False
        if type(map["items"]) != dict:
            return False

    return True

def backup_session(USERID: str):
    """Función pendiente (TODO) para crear copias de seguridad de la partida."""
    return

def save_session(USERID: str):
    """Guarda en disco el estado actual de la base del jugador en formato JSON."""
    file = f"{USERID}.save.json"
    print(f" * Saving village at {file}... ", end='')
    village = session(USERID)
    with open(os.path.join(SAVES_DIR, file), 'w') as f:
        json.dump(village, f, indent=4)
    print("Done.")
