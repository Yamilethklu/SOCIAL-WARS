print (" [+] Loading basics...")
import os
import json
import urllib
import requests
import io
import argparse

# Procesa los argumentos de línea de comandos antes de cargar módulos pesados (para responder rápido a --help)
_argparser = argparse.ArgumentParser(description="Social Wars Server")
_argparser.add_argument("--host", "--ip", dest="host", default="127.0.0.1", help="Host/IP address to bind to (default: 127.0.0.1)")
_argparser.add_argument("--port", dest="port", type=int, default=5055, help="Port to listen on (default: 5055)")
_argparser.add_argument("--public-url", dest="public_url", default=None, help="URL the client reaches the server at, e.g. when behind a reverse proxy (default: http://<host>:<port>)")
_args = _argparser.parse_args()

# Configura el título de la ventana de consola según el sistema operativo (Windows o Linux/Mac)
if os.name == 'nt':
    os.system("color")
    os.system("title Social Wars Server")
else:
    import sys
    sys.stdout.write("\x1b]2;Social Wars Server\x07")

print (" [+] Loading game config...")
from get_game_config import get_game_config

print (" [+] Loading players...")
from get_player_info import get_player_info, get_neighbor_info
from sessions import load_saves, load_static_villages, load_quests, all_saves_userid, all_saves_info, save_info, new_village, fb_friends_str

# Carga en memoria las partidas guardadas, vecinos estáticos y mapas de misiones al iniciar
load_saves()
print (" [+] Loading static villages...")
load_static_villages()
print (" [+] Loading quests...")
load_quests()

# Módulo de Casa de Subastas (desactivado temporalmente por defecto)
# print (" [+] Loading auction house data...")
# from auctions import AuctionHouse
# auction_house = AuctionHouse()

print (" [+] Loading server...")
from flask import Flask, render_template, send_from_directory, request, redirect, session, send_file, jsonify
from flask.debughelpers import attach_enctype_error_multidict
from command import command
from engine import timestamp_now
from version import version_name
from bundle import ASSETS_DIR, STUB_DIR, TEMPLATES_DIR, BASE_DIR
from constants import Quests

# Define la dirección IP, puerto y URL pública del servidor
BIND_HOST = _args.host
BIND_PORT = _args.port
PUBLIC_URL = (_args.public_url or f"http://{BIND_HOST}:{BIND_PORT}").rstrip("/")

# Inicializa la aplicación web Flask apuntando a la carpeta de plantillas HTML
app = Flask(__name__, template_folder=TEMPLATES_DIR)

print (" [+] Configuring server routes...")

#################
# RUTAS DEL WEB #
#################

# Prefijos de rutas que espera el cliente Flash (.swf) de Social Wars
__STATIC_ROOT = "/static/socialwars"
__DYNAMIC_ROOT = "/dynamic/menvswomen/srvsexwars"

## PÁGINAS Y RECURSOS WEB

@app.route("/", methods=['GET', 'POST'])
def login():
    """Página principal de inicio de sesión: cierra sesión previa, recarga guardados y muestra el selector de partidas."""
    session.pop('USERID', default=None)
    session.pop('GAMEVERSION', default=None)
    session.pop('LANGUAGE', default=None)
    # Recarga las partidas desde disco permitiendo editar archivos .save.json sin reiniciar el servidor
    load_saves()
    # Si se envía el formulario, guarda el usuario, versión SWF e idioma en la sesión y redirige al juego
    if request.method == 'POST':
        session['USERID'] = request.form['USERID']
        session['GAMEVERSION'] = request.form['GAMEVERSION']
        session['LANGUAGE'] = request.form.get('LANGUAGE', 'en')
        print("[LOGIN] USERID:", request.form['USERID'])
        print("[LOGIN] GAMEVERSION:", request.form['GAMEVERSION'])
        print("[LOGIN] LANGUAGE:", session['LANGUAGE'])
        return redirect("/play.html")
    # Si es petición GET, renderiza la pantalla de selección de partida (login.html)
    if request.method == 'GET':
        saves_info = all_saves_info()
        return render_template("login.html", saves_info=saves_info, version=version_name)

@app.route("/play.html")
def play():
    """Carga la pantalla principal del juego incrustando el cliente Flash con los datos de sesión."""
    if 'USERID' not in session:
        return redirect("/")
    if 'GAMEVERSION' not in session:
        return redirect("/")

    if session['USERID'] not in all_saves_userid():
        return redirect("/")
    
    USERID = session['USERID']
    GAMEVERSION = session['GAMEVERSION']
    LANGUAGE = session.get('LANGUAGE', 'en')
    print("[PLAY] USERID:", USERID)
    print("[PLAY] GAMEVERSION:", GAMEVERSION)
    print("[PLAY] LANGUAGE:", LANGUAGE)
    return render_template("play.html", save_info=save_info(USERID), serverTime=timestamp_now(), friendsInfo=fb_friends_str(USERID), version=version_name, GAMEVERSION=GAMEVERSION, LANGUAGE=LANGUAGE, public_url=PUBLIC_URL)

@app.route("/play_v2.html")
def play_v2():
    """Carga la nueva versión del cliente en HTML5/PixiJS sin necesidad de Flash."""
    if 'USERID' not in session:
        return redirect("/")
    if session['USERID'] not in all_saves_userid():
        return redirect("/")
    
    USERID = session['USERID']
    LANGUAGE = session.get('LANGUAGE', 'en')
    print("[PLAY V2 HTML5] USERID:", USERID, "| LANGUAGE:", LANGUAGE)
    return render_template(
        "play_v2.html",
        userid=USERID,
        language=LANGUAGE,
        version=version_name,
        public_url=PUBLIC_URL
    )

@app.route("/health")
def health():
    """Endpoint de diagnóstico para comprobar que el servidor está activo y su versión."""
    return jsonify({"status": "ok", "version": version_name})

@app.route("/new.html")
def new():
    """Crea una nueva partida desde cero y redirige automáticamente a play.html."""
    session['USERID'] = new_village()
    session['GAMEVERSION'] = "Basesec_1.5.4.swf"
    session['LANGUAGE'] = "en"
    return redirect("play.html")

@app.route("/crossdomain.xml")
def crossdomain():
    """Sirve el archivo de permisos de seguridad crossdomain.xml requerido por Adobe Flash Player."""
    return send_from_directory(STUB_DIR, "crossdomain.xml")

@app.route("/img/<path:path>")
def images(path):
    """Sirve las imágenes de la interfaz web."""
    return send_from_directory(TEMPLATES_DIR + "/img", path)

@app.route("/avatars/<path:path>")
def avatars(path):
    """Sirve las imágenes de avatares de los jugadores."""
    return send_from_directory(TEMPLATES_DIR + "/avatars", path)

@app.route("/css/<path:path>")
def css(path):
    """Sirve las hojas de estilo CSS de la interfaz web."""
    return send_from_directory(TEMPLATES_DIR + "/css", path)

@app.route("/pixi.min.js")
def pixi_js():
    """Sirve la librería local PixiJS para el cliente HTML5 (búscala en BASE_DIR o TEMPLATES_DIR)."""
    if os.path.exists(os.path.join(BASE_DIR, "pixi.min.js")):
        return send_from_directory(BASE_DIR, "pixi.min.js")
    return send_from_directory(TEMPLATES_DIR, "pixi.min.js")

## ARCHIVOS ESTÁTICOS DEL JUEGO (ASSETS / SWF / XML)

@app.route(__STATIC_ROOT + "/<path:path>")
def static_assets_loader(path):
    """Entrega los recursos del juego (gráficos, sonidos, SWF) desde la carpeta local ASSETS_DIR."""
    return send_from_directory(ASSETS_DIR, path)

## ENDPOINTS DINÁMICOS DEL JUEGO (SIMULACIÓN DE BACKEND PHP)

@app.route(__DYNAMIC_ROOT + "/track_game_status.php", methods=['POST'])
def track_game_status_response():
    """Recibe reportes de estado y telemetría enviados por el cliente Flash durante la carga."""
    status = request.values['status']
    installId = request.values['installId']
    user_id = request.values['user_id']
    print(f"[STATUS] USERID {user_id}: {status}")
    return ("", 200)

@app.route(__DYNAMIC_ROOT + "/get_game_config.php")
def get_game_config_response():
    """Envía al cliente Flash toda la configuración del juego (unidades, edificios, precios, eventos)."""
    return get_game_config()

@app.route(__DYNAMIC_ROOT + "/get_player_info.php", methods=['POST'])
def get_player_info_response():
    """Devuelve los datos del jugador actual o de un vecino/misión cuando el jugador visita otro mapa."""
    USERID = request.values['USERID']
    user = request.values.get('user')
    map = int(request.values.get('map')) if 'map' in request.values else None

    if user is None:
        return (get_player_info(USERID), 200)
    elif user in ["100000030","100000031"]:
        return (get_neighbor_info("100000030", map), 200)
    elif user.startswith("100000"):
        return (get_neighbor_info(user, map), 200)
    else:
        return (get_neighbor_info(user, map), 200)

## RUTAS DE CASA DE SUBASTAS (DESACTIVADAS POR DEFECTO)
# Se han omitido temporalmente las funciones get_bets_list, get_bet_detail y set_bet del sistema de subastas para mantener el archivo limpio.

## SINCRONIZACIÓN, COMANDOS Y ALIANZAS

@app.route(__DYNAMIC_ROOT + "/sync_error_track.php", methods=['POST'])
def sync_error_track_response():
    """Recibe notificaciones de errores de sincronización del cliente sin interrumpir la partida."""
    return ("", 200)

@app.route("/null")
def flash_sync_error_response():
    """Maneja las recargas forzadas del cliente Flash tras un error de sincronización, misión o ataque."""
    return redirect("/play.html")

@app.route(__DYNAMIC_ROOT + "/command.php", methods=['POST'])
def command_response():
    """Recibe cada acción del jugador (construir, mover, atacar, recolectar), valida el hash y la ejecuta en command()."""
    data_str = request.values['data']
    data_payload = data_str[65:]
    data = json.loads(data_payload)
    command(request.values['USERID'], data)
    return ({"result": "success"}, 200)

@app.route(__DYNAMIC_ROOT + "/alliance/", methods=['POST'])
def alliance():
    """Responde con un objeto vacío a los botones de Mundo y Alianzas para evitar errores en el cliente."""
    return ({}, 200)

#############
# PRINCIPAL #
#############

print (" [+] Running server...")

if __name__ == '__main__':
    # Genera una clave secreta aleatoria para las cookies de sesión de Flask e inicia el servidor HTTP
    app.secret_key = os.urandom(24)
    app.run(host=BIND_HOST, port=BIND_PORT, debug=False, threaded=True)