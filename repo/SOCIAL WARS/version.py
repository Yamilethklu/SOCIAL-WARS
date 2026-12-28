from engine import timestamp_now

# Versión del juego
version_name = "alpha 0.02"
version_code = "0.02a"

# Función que migra el estado guardado del jugador
def migrate_loaded_save(save: dict):
    
    _changed = False

    # Se verifica si la versión del estado guardado existe
    if "version" not in save or save["version"] is None:
        _changed = True
        save["version"] = "0.01a"

        print(" [!] Se ha aplicado la versión al estado guardado")

    # Se obtienen los estados privados y las mapas del estado guardado
    privateState = save["privateState"]
    maps = save["maps"]


    # Se aplican correcciones específicas a los estados guardados de versión 0.01a
    if save["version"] == "0.01a":
        # Se asegura que la lista de objetos de inventario esté inicializada
        if "inventoryItems" not in privateState:
            privateState["inventoryItems"] = None
        # Se convierte la lista de objetos de inventario en un diccionario
        if type(privateState["inventoryItems"]) != dict:
            _changed = True
            privateState["inventoryItems"] = {}

            print(" [!] Se ha aplicado la corrección del inventario")
        # Se asegura que la lista de héroes fallecidos esté inicializada
        if "deadHeroes" not in privateState:
            privateState["deadHeroes"] = None
        # Se convierte la lista de héroes fallecidos en un diccionario
        if type(privateState["deadHeroes"]) != dict:
            _changed = True
            privateState["deadHeroes"] = {}

            print(" [!] Se ha aplicado la corrección del hospital")
        # Se asegura que la lista de hechizos esté inicializada
        if "magics" not in privateState:
            privateState["magics"] = None
        # Se convierte la lista de hechizos en un diccionario
        if type(privateState["magics"]) != dict:
            _changed = True
            privateState["magics"] = {}

            print(" [!] Se ha aplicado la corrección de los hechizos")
        # Se asegura que el diccionario de tiempos de misiones por mapa esté inicializado
        for map in maps:
            if "questTimes" not in map:
                map["questTimes"] = None
            # Se convierte la lista de tiempos de misiones por mapa en un diccionario
            if type(map["questTimes"]) != dict:
                _changed = True
                map["questTimes"] = {}



                print(" [!] Se ha aplicado la corrección de las misiones")

    # Se actualiza la versión del estado guardado a 0.02a
    if save["version"] == "0.01a":
        _changed = True
        save["version"] = "0.02a"

    # Se devuelve un valor booleano que indica si el estado guardado ha sido modificado
    return _changed
