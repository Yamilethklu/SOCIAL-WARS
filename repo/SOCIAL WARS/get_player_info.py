# Importaciones internas para gestionar sesiones de jugadores, vecinos y funciones del motor del juego
from sessions import session, neighbors, neighbor_session
from engine import timestamp_now, reset_stuff

def get_player_info(USERID):
    """Construye y devuelve toda la información inicial del jugador al cargar su partida."""
    # Obtiene la marca de tiempo actual y actualiza la última conexión del jugador
    ts_now = timestamp_now()
    session(USERID)["playerInfo"]["last_logged_in"] = ts_now
    
    # Reinicia contadores y eventos temporales gestionados del lado del servidor (como dardos o regalos diarios)
    reset_stuff(session(USERID))
    
    # Estructura el diccionario de respuesta con los datos del perfil, mapa principal, estado privado y vecinos
    player_info = {
        "result": "ok",
        "processed_errors": 0,
        "timestamp": ts_now,
        "playerInfo": session(USERID)["playerInfo"],
        "map": session(USERID)["maps"][0],
        "privateState": session(USERID)["privateState"],
        "neighbors": neighbors(USERID)
    }
    
    return player_info

def get_neighbor_info(userid, map_number):
    """Obtiene y devuelve los datos de la base de un vecino o misión cuando el jugador la visita."""
    # Busca la sesión del vecino (puede ser otro jugador, un NPC estático o una misión)
    _session = neighbor_session(userid)
    
    # Valida que la sesión exista y tenga la estructura básica requerida
    if not _session:
        print(f"USERID {userid} not found.")
        return ""
    if "playerInfo" not in _session or "maps" not in _session or "privateState" not in _session:
        print(f"USERID {userid} not found.")
        return ""
        
    # Si no se especifica un número de mapa válido, carga por defecto el mapa principal (índice 0)
    _map_number = map_number
    if not map_number:
        _map_number = 0
        
    # Construye el diccionario de respuesta con los datos del mapa visitado
    neighbor_info = {
        "result": "ok",
        "processed_errors": 0,
        "timestamp": timestamp_now(),
        "playerInfo": neighbor_session(userid)["playerInfo"],
        "map": neighbor_session(userid)["maps"][_map_number],
        "privateState": neighbor_session(userid)["privateState"]
    }
    return neighbor_info
