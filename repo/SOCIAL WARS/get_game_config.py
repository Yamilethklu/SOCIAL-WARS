import json
import os
import jsonpatch
import time
import datetime

# Importa las rutas de directorios para mods, configuración base y parches
from bundle import MODS_DIR, CONFIG_DIR, CONFIG_PATCH_DIR

# Carga el archivo principal de configuración del juego en memoria
__game_config = json.load(open(os.path.join(CONFIG_DIR, "main.json"), 'r', encoding='utf-8'))

def remove_duplicate_items():
    """Elimina ítems duplicados en la configuración principal basándose en su 'id'."""
    indexes = {}
    items = __game_config["items"]
    num_duplicate = 0

    while True:
        index = 0
        duplicate = False
        for item in items:
            # Si el ID ya fue registrado previamente, elimina el duplicado y reinicia el escaneo
            if item["id"] in indexes:
                del items[indexes[item["id"]]]
                indexes.clear()
                duplicate = True
                num_duplicate += 1
                break

            indexes[item["id"]] = index
            index += 1

        if duplicate:
            continue

        print(f" * Removed {num_duplicate} duplicate items.")
        break

def apply_config_patch(filename):
    """Aplica un archivo de parche JSON (formato RFC 6902) directamente sobre __game_config."""
    patch = json.load(open(filename, 'r'))
    jsonpatch.apply_patch(__game_config, patch, in_place=True)

def patch_game_config():
    """Lee la lista patches.txt y aplica en orden los parches oficiales de configuración."""
    if os.path.exists(os.path.join(CONFIG_PATCH_DIR, "patches.txt")):
        with open(os.path.join(CONFIG_PATCH_DIR, "patches.txt"), "r") as f:
            lines = f.readlines()
            f.close()

        for line in lines:
            patch = line.strip()
            # Ignora líneas comentadas con '#' o vacías
            if patch.startswith("#"):
                continue
            if patch != "":
                patch = patch.replace(".json", "")
                patch_path = f"{CONFIG_PATCH_DIR}/{patch}.json"
                if os.path.exists(patch_path):
                    apply_config_patch(patch_path)
                    print(" * Patch applied:", patch)
                else:
                    print(" * Patch ERROR: Could not find", patch)

def modify_game_config():
    """Lee la lista mods.txt y aplica modificaciones personalizadas encima de la configuración."""
    if os.path.exists(os.path.join(MODS_DIR, "mods.txt")):
        with open(os.path.join(MODS_DIR, "mods.txt"), "r") as f:
            lines = f.readlines()
            f.close()

        for line in lines:
            mod = line.strip()
            # Ignora líneas comentadas con '#' o vacías
            if mod.startswith("#"):
                continue
            if mod != "":
                mod = mod.replace(".json", "")
                mod_path = f"{MODS_DIR}/{mod}.json"
                if os.path.exists(mod_path):
                    apply_config_patch(mod_path)
                    print(" * Mod applied:", mod)
                else:
                    print(" * Mod ERROR: Could not find", mod)

# Ejecuta la secuencia de inicialización al arrancar el módulo: parches -> mods -> limpieza
print (" [+] Applying config patches...")
patch_game_config()

print (" [+] Applying config mods...")
modify_game_config()

print (" [+] Cleaning config duplicates...")
remove_duplicate_items()

def get_game_config() -> dict:
    """Actualiza las fechas dinámicas de eventos y devuelve el diccionario de configuración."""
    make_dynamic(__game_config)
    return __game_config

def game_config() -> dict:
    """Alias para obtener la configuración completa del juego."""
    return get_game_config()

###########
# JUGADOR #
###########

def get_xp_from_level(level: int) -> int:
    """Devuelve la experiencia (XP) requerida para alcanzar un nivel específico."""
    return __game_config["levels"][int(level)]["exp_required"]

def get_level_from_xp(xp: int) -> int:
    """Calcula y devuelve el nivel correspondiente a una cantidad de experiencia dada."""
    i = 0
    for lvl in __game_config["levels"]:
        if lvl["exp_required"] > int(xp):
            return i
        i += 1
    return 0

#########
# ÍTEMS #
#########

# Índice rápido en memoria que mapea el ID de cada ítem/unidad con su posición en la lista
items_dict_id_to_items_index = {int(item["id"]): i for i, item in enumerate(__game_config["items"])}

def get_item_from_id(id: int) -> dict:
    """Busca y devuelve los datos completos de un edificio o unidad por su ID numérico."""
    items_index = items_dict_id_to_items_index[int(id)] if int(id) in items_dict_id_to_items_index else None
    return __game_config["items"][items_index] if items_index is not None else None

def get_attribute_from_item_id(id: int, attribute_name: str) -> str:
    """Obtiene el valor de un atributo específico (ej. costo, vida, nombre) de un ítem por su ID."""
    item = get_item_from_id(id)
    return item[attribute_name] if item and attribute_name in item else None

def get_name_from_item_id(id: int) -> str:
    """Devuelve el nombre de una unidad o edificio a partir de su ID."""
    return get_attribute_from_item_id(id, "name")

# Índice rápido por subcategoría funcional (subcat_functional)
items_dict_subcat_functional_to_items_index = {int(item["subcat_functional"]): i for i, item in enumerate(__game_config["items"])}

def get_item_from_subcat_functional(subcat_functional: int) -> dict:
    """Busca un ítem utilizando su identificador de subcategoría funcional."""
    items_index = items_dict_subcat_functional_to_items_index[int(subcat_functional)] if int(subcat_functional) in items_dict_subcat_functional_to_items_index else None
    return __game_config["items"][items_index] if items_index is not None else None

#############
# OBJETIVOS #
#############

# Índice rápido en memoria para misiones/objetivos (goals)
goals_id_to_goals_index = {int(item["id"]): i for i, item in enumerate(__game_config["goals"])}

def get_goal_from_id(id: int) -> dict:
    """Obtiene los datos de un objetivo o misión secundaria por su ID."""
    items_index = goals_id_to_goals_index[int(id)] if int(id) in goals_id_to_goals_index else None
    return __game_config["goals"][items_index] if items_index is not None else None

def get_attribute_from_goal_id(id: int, attribute_name: str) -> str:
    """Devuelve un atributo puntual de un objetivo a partir de su ID."""
    goal = get_goal_from_id(id)
    return goal[attribute_name] if goal and attribute_name in goal else None

#######################
# ÍTEMS DE INVENTARIO #
#######################

def get_inventory_item_name(item: int):
    """Devuelve el nombre de un objeto consumible o de almacén (como licencias o jeringas)."""
    itemstr = str(item)
    items = __game_config["inventory_items"]
    if itemstr in items:
        return items[itemstr]["name"]
    return None

def get_collection_name(collection: int):
    """Devuelve el nombre de una colección de objetos coleccionables por su número."""
    index = max(0, collection - 1)
    collections = __game_config["collections"]
    if index < len(collections):
        return collections[index]["name"]
    return None

def get_collection_prize(collection: int):
    """Devuelve el premio decodificado (JSON) que se otorga al completar una colección."""
    index = max(0, collection - 1)
    collections = __game_config["collections"]
    if index < len(collections):
        return json.loads(collections[index]["prize"])
    return None

##################
# CUENTA PREMIUM #
##################

def get_premium_days(package_index: int):
    """Devuelve la duración en días de un paquete de cuenta VIP/Premium según su índice."""
    packages = __game_config["globals"]["PREMIUM_ACCOUNTS"]
    index = package_index
    if index >= len(packages):
        index = len(packages) - 1
    package = packages[index]
    if "time" in package:
        return package["time"]
    return 0

##################################
# RECOMPENSA SEMANAL (BONO LUNES) #
##################################

def get_weekly_reward_length() -> int:
    """Calcula la cantidad máxima de pasos/días en la tabla de recompensas semanales (Monday Bonus)."""
    rewards = __game_config["globals"]["MONDAY_BONUS_REWARDS"]
    length = 1
    for reward in rewards:
        value = reward["value"]
        if type(value) == list:
            length = max(length, len(value))

    return length

##################################
# CONFIGURACIÓN DINÁMICA (DARDOS) #
##################################

def timestamp_now():
    """Devuelve la marca de tiempo Unix actual en segundos enteros."""
    return int(time.time())

def make_dynamic(config):
    """Actualiza automáticamente las fechas de rotación del minijuego de dardos para que nunca caduquen."""
    if "darts_items" in config:
        # Niveles de depuración: 0 = apagado, 1 = fechas, 2 = fechas y premios, 3 = todo
        debug = 0

        # Toma la fecha de inicio del último evento de dardos como punto de referencia para reiniciar el ciclo
        darts_items = config["darts_items"]
        last_game = darts_items[-1]
        ts_last = time.mktime(datetime.datetime.strptime(last_game["start_date"], "%Y-%m-%d %H:%M:%S").timetuple())
        ts_now = timestamp_now()

        # Avanza el ciclo semana a semana hasta alcanzar la fecha actual del servidor
        last_ts = ts_last
        wraps = 0
        while ts_now >= last_ts:
            last_ts = update_darts(darts_items, last_ts, 0, ts_now, debug - 1)
            wraps += 1
            if debug > 0:
                next_wrap = datetime.datetime.fromtimestamp(last_ts).strftime("%Y-%m-%d %H:%M:%S")
                print(f"[DEBUG] Next darts date wrap is on {next_wrap}")

        if wraps > 0:
            print(f"[CONFIG] Darts minigame is now dynamic again! - Wrapped {wraps} time(s)!")

def update_darts(darts_items, ts_first, seconds, ts_now, debug = 0):
    """Recalcula las fechas semanales de cada ronda del minijuego de dardos alineándolas al lunes."""
    week_length = 604800  # 7 días en segundos
    shift = seconds
    last_ts = 0
    for game in darts_items:
        # Calcula la nueva fecha sumando el desplazamiento acumulado
        ts = time.mktime(datetime.datetime.strptime(game["start_date"], "%Y-%m-%d %H:%M:%S").timetuple())
        new_date = datetime.datetime.fromtimestamp(ts_first + shift)

        # Ajusta posibles desfases de 1 hora por horario de verano (Daylight Savings)
        if new_date.hour == 23:
            shift += 3600
            new_date = datetime.datetime.fromtimestamp(ts_first + shift)
        elif new_date.hour == 1:
            shift -= 3600
            new_date = datetime.datetime.fromtimestamp(ts_first + shift)
            
        # Alinea la fecha resultante al lunes más cercano (isoweekday 1 = Lunes)
        weekday = new_date.isoweekday()
        if weekday == 2:
            shift -= 86400
            new_date = datetime.datetime.fromtimestamp(ts_first + shift)
        elif weekday == 3:
            shift -= 86400 * 2
            new_date = datetime.datetime.fromtimestamp(ts_first + shift)
        elif weekday == 4:
            shift -= 86400 * 3
            new_date = datetime.datetime.fromtimestamp(ts_first + shift)
        elif weekday == 5:
            shift += 86400 * 3
            new_date = datetime.datetime.fromtimestamp(ts_first + shift)
        elif weekday == 6:
            shift += 86400 * 2
            new_date = datetime.datetime.fromtimestamp(ts_first + shift)
        elif weekday == 7:
            shift += 86400
            new_date = datetime.datetime.fromtimestamp(ts_first + shift)

        weekday = new_date.isoweekday()
        new_date = new_date.strftime("%Y-%m-%d %H:%M:%S")
        
        # Imprime registros de depuración de premios menores y premio mayor si debug está activo
        if debug >= 1:
            test = game["start_date"]
            
            if debug >= 2:
                game_id = game["id"]
                print(f"Darts minigame ID: {game_id}")

                idx = 1
                for unit in game["items"]:
                    item_id = int(unit)
                    item = get_item_from_id(item_id)
                    if item:
                        item_name = item["name"]
                    else:
                        item_name = "INVALID UNIT"

                    print(f"[DEBUG] Minor Prize {idx} = ({item_id}) {item_name}")
                    idx += 1

            major_prize = int(game["extra_item"])
            item = get_item_from_id(major_prize)
            item_name = "INVALID MAJOR PRIZE"
            if item:
                item_name = item["name"]

            print(f"[DEBUG] {test} -> {new_date} (weekday = {weekday}) -> ({major_prize}) {item_name}")

        # Asigna la nueva fecha actualizada al evento de dardos y avanza 7 días para el siguiente
        game["start_date"] = new_date
        last_ts = ts_first + shift
        shift += week_length

    return last_ts

# Ejecuta la actualización dinámica de fechas inmediatamente al cargar el módulo
make_dynamic(__game_config)
