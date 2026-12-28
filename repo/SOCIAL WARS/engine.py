import time
import json
from get_game_config import get_attribute_from_item_id

def timestamp_now():
    """Devuelve la marca de tiempo Unix actual en segundos enteros."""
    return int(time.time())

# ==========================================
# GESTIÓN DE ÍTEMS Y EDIFICIOS EN EL MAPA
# ==========================================

def map_add_item(map: dict, index: int, item: int, x: int, y: int, orientation: int = 0, timestamp: int = None, attr: dict = None, store: list = None, player: int = 1):
    """Agrega un nuevo edificio o unidad al mapa en las coordenadas (x, y) con sus atributos iniciales."""
    if not attr:
        attr = {}
    if not store:
        store = []
    if not timestamp:
        timestamp = timestamp_now()
    if player == 1:
        # Si el edificio pertenece al jugador, activa sus propiedades de construcción correspondientes
        properties = get_attribute_from_item_id(item, "properties")
        # Habilita 'si' (construcción con ayuda social/amigos) si el edificio lo permite
        if properties:
            properties = json.loads(properties)
            if "friend_assistable" in properties:
                if int(properties["friend_assistable"]) > 0:
                    attr["si"] = []
        # Inicializa el contador de clics necesarios para completar la construcción ('nc')
        click_to_build = get_attribute_from_item_id(item, "clicks_to_build")
        if click_to_build:
            if int(click_to_build) > 0:
                attr["nc"] = 0

    # Estructura estándar de ítem en el mapa: [id_item, x, y, timestamp, orientación, unidades_guardadas, atributos, equipo]
    map["items"][str(index)] = [item, x, y, timestamp, orientation, store, attr, player]

def map_add_item_from_item(map: dict, index: int, item: list):
    """Inserta directamente en el mapa un arreglo de ítem ya construido."""
    map["items"][str(index)] = item

def map_get_item(map: dict, index: int):
    """Busca y devuelve un ítem del mapa por su índice único."""
    itemstr = str(index)
    if itemstr not in map["items"]:
        return None
    return map["items"][itemstr]

def map_pop_item(map: dict, index: int):
    """Extrae y elimina un ítem del mapa devolviendo sus datos."""
    itemstr = str(index)
    if itemstr not in map["items"]:
        return None
    return map["items"].pop(itemstr)

def map_delete_item(map: dict, index: int):
    """Elimina permanentemente un ítem del mapa sin devolverlo."""
    itemstr = str(index)
    if itemstr not in map["items"]:
        return None
    del map["items"][str(itemstr)]

# ==========================================
# GESTIÓN DE UNIDADES GUARDADAS Y ALMACÉN
# ==========================================

def push_unit(unit: dict, building: dict):
    """Guarda una unidad dentro del almacenamiento interno de un edificio (ej. cuarteles o refugios) y actualiza su tiempo."""
    building[5].append(unit)
    building[3] = timestamp_now()

def pop_unit(building: dict, item_id: int):
    """Saca la primera unidad que coincida con item_id del almacenamiento interno de un edificio."""
    index = None
    count = 0
    for item in building[5]:
        if item[0] == item_id:
            index = count
            break
        count += 1
    if index != None:
        return building[5].pop(index)
    return None

def add_store_item(map: dict, item: int, quantity: int = 1):
    """Añade una cantidad de edificios o unidades al almacén general del mapa (store)."""
    itemstr = str(item)
    if itemstr not in map["store"]:
        map["store"][itemstr] = quantity
    else:
        map["store"][itemstr] += quantity

def remove_store_item(map: dict, item: int, quantity: int = 1):
    """Resta una cantidad de ítems del almacén general del mapa; si llega a 0, elimina la entrada."""
    itemstr = str(item)
    if itemstr in map["store"]:
        new_quantity = map["store"][itemstr] - quantity
        if new_quantity <= 0:
            del map["store"][itemstr]
        else:
            map["store"][itemstr] = new_quantity

# ==========================================
# PROGRESO, COLECCIONES E INVENTARIO PRIVADO
# ==========================================

def bought_unit_add(save: dict, item: int):
    """Registra el ID de una unidad comprada en el historial privado del jugador."""
    boughtUnits = save["privateState"]["boughtUnits"]
    if item not in boughtUnits:
        boughtUnits.append(item)

def unit_collection_complete(save: dict, collection: int):
    """Marca una colección de unidades como completada en el estado privado del jugador."""
    unitCollectionsCompleted = save["privateState"]["unitCollectionsCompleted"]
    if collection not in unitCollectionsCompleted:
        unitCollectionsCompleted.append(collection)

def set_goals(privateState: dict, goal: int, progress: list):
    """Actualiza el progreso de una misión/objetivo específico expandiendo la lista si es necesario."""
    goals = privateState["goals"]
    while goal >= len(goals):
        goals.append(None)
    goals[goal] = progress

def inventory_set(privateState: dict, item: int, quantity: int):
    """Establece una cantidad exacta para un ítem consumible del inventario (o lo borra si es <= 0)."""
    itemstr = str(item)
    if quantity > 0:
        privateState["inventoryItems"][itemstr] = quantity
    else:
        del privateState["inventoryItems"][itemstr]

def inventory_add(privateState: dict, item: int, quantity: int):
    """Suma una cantidad a un ítem consumible dentro del inventario privado."""
    itemstr = str(item)
    if itemstr not in privateState["inventoryItems"]:
        privateState["inventoryItems"][itemstr] = quantity
    else:
        privateState["inventoryItems"][itemstr] += quantity

def inventory_remove(privateState: dict, item: int, quantity: int):
    """Descuenta una cantidad de un ítem del inventario privado y lo elimina si llega a 0."""
    itemstr = str(item)
    if itemstr in privateState["inventoryItems"]:
        new_quantity = privateState["inventoryItems"][itemstr] - quantity
        if new_quantity <= 0:
            del privateState["inventoryItems"][itemstr]
        else:
            privateState["inventoryItems"][itemstr] = new_quantity

# ==========================================
# CONSTRUCCIÓN, AYUDA SOCIAL Y COLAS
# ==========================================

def add_click(item: dict):
    """Incrementa el contador de clics ('nc') realizados sobre un edificio en construcción."""
    attr = item[6]
    if "nc" not in attr:
        attr["nc"] = 1
    else:
        attr["nc"] += 1

def activate_item_click(item: dict):
    """Elimina el contador de clics ('nc') una vez que el edificio termina de construirse."""
    attr = item[6]
    if "nc" in attr:
        del attr["nc"]

def buy_si_help(item: dict):
    """Añade una ayuda comprada (representada con 0) en la construcción social ('si') de un edificio."""
    attr = item[6]
    if "si" not in attr:
        attr["si"] = [ 0 ]
        return
    attr["si"].append(0)  # El 0 indica ayuda comprada en lugar de contratada a un amigo

def finish_si(item: dict):
    """Finaliza la fase de ayuda social ('si') eliminando el atributo del edificio."""
    attr = item[6]
    if "si" in attr:
        del attr["si"]

def push_dead_unit(privateState: dict, item: list):
    """Envía una unidad caída al cementerio/hospital ('deadHeroes') si pertenece al jugador y es resucitable."""
    if item[7] != 1:
        return False

    properties = get_attribute_from_item_id(item[0], "properties")
    if not properties:
        return False

    properties = json.loads(properties)
    if "resurrectable" not in properties:
        return False

    if int(properties["resurrectable"]) > 0:
        deadHeroes = privateState["deadHeroes"]
        if str(item[0]) in deadHeroes:
            deadHeroes[str(item[0])] += 1
        else:
            deadHeroes[str(item[0])] = 1
        return True

    return False

def resurrect_hero(privateState: dict, item: int):
    """Descuenta un héroe/unidad de la lista de caídos ('deadHeroes') tras ser resucitado."""
    deadHeroes = privateState["deadHeroes"]
    itemstr = str(item)
    if itemstr not in deadHeroes:
        return
    num_heroes = deadHeroes[itemstr] - 1
    if num_heroes <= 0:
        del deadHeroes[itemstr]
    else:
        deadHeroes[itemstr] -= 1

def push_queue_unit(item: dict):
    """Añade una unidad a la cola de entrenamiento de un cuartel ('nu') y actualiza su marca de tiempo ('ts')."""
    attr = item[6]
    if "nu" in attr:
        attr["nu"] += 1
    else:
        attr["nu"] = 1
    attr["ts"] = timestamp_now()

def pop_queue_unit(item: dict):
    """Retira una unidad terminada de la cola de entrenamiento y limpia atributos si la cola queda vacía."""
    attr = item[6]
    if "nu" not in attr:
        return
    nu = attr["nu"] - 1
    if nu > 0:
        attr["nu"] = nu
        attr["ts"] = timestamp_now()
    else:
        del attr["nu"]
        if "ts" in attr:
            del attr["ts"]
        if "ui" in attr:
            del attr["ui"]

def push_queue_unit2(item: dict, unit_id: int):
    """Añade una unidad específica ('ui') a la cola de entrenamiento de un edificio."""
    attr = item[6]
    if "nu" in attr:
        attr["nu"] += 1
    else:
        attr["nu"] = 1
    attr["ts"] = timestamp_now()
    attr["ui"] = unit_id

def map_lose_item(map: dict, privateState: dict, item: int, quantity: int):
    """Elimina del mapa una cantidad de unidades perdidas en batalla y las envía a deadHeroes si aplica."""
    qty = quantity
    map_items = map["items"]
    while qty > 0:
        deleted = False
        for index in map_items:
            if map_items[index][0] == item and map_items[index][7]:
                _item = map_pop_item(map, index)
                push_dead_unit(privateState, _item)
                deleted = True
                break
        if not deleted:
            return
        qty -= 1

# ==========================================
# REINICIOS PERIÓDICOS Y RECURSOS
# ==========================================

def reset_stuff(save: dict):
    """Ejecuta reinicios diarios y semanales automáticos al cargar la partida (mercado y minijuego de dardos)."""
    # 1 semana = 604800 segundos | 1 día = 86400 segundos
    now = timestamp_now()

    # Reinicia el contador de intercambios del mercado si ya cambió el día
    for map in save["maps"]:
        last_trade = map["timestampLastTrade"]
        if now // 86400 != last_trade // 86400:
            map["numTradesDone"] = 0

    # Reinicia los objetivos de dardos al iniciar una nueva semana (alineado al lunes restando 3 días desde el jueves epoch)
    privateState = save["privateState"]
    if "timeStampDartsReset" in privateState:
        # 3 días = 259200 segundos
        last_darts_reset = privateState["timeStampDartsReset"] + 259200
        temp = now + 259200
        if temp // 604800 != last_darts_reset // 604800:
            privateState["timeStampDartsReset"] = 0

def apply_resources(save: dict, map: dict, resource: list):
    """Suma o resta recursos (XP, oro, madera, petróleo, acero, cash y maná) evitando valores negativos."""
    unknown = resource[0]
    xp = resource[1]
    gold = resource[2]
    wood = resource[3]
    oil = resource[4]
    steel = resource[5]
    cash = resource[6]
    mana = resource[7]

    map["xp"] = max(map["xp"] + xp, 0)
    map["gold"] = max(map["gold"] + gold, 0)
    map["wood"] = max(map["wood"] + wood, 0)
    map["oil"] = max(map["oil"] + oil, 0)
    map["steel"] = max(map["steel"] + steel, 0)
    save["playerInfo"]["cash"] = max(save["playerInfo"]["cash"] + cash, 0)
    save["privateState"]["mana"] = max(save["privateState"]["mana"] + mana, 0)
