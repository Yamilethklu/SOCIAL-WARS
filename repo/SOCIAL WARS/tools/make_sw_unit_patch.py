import os
import json
import copy

# ==============================================================================
# CONFIGURACIÓN DE RUTAS DE ENTRADA Y SALIDA
# ==============================================================================

patch_filename = "../config/patch/unit_patch.json"  # Archivo de salida que leerá el servidor al arrancar
output_storage = "unit_patch_storage.json"          # Listado auxiliar (ID: cantidad) para pruebas en el almacén
input_csv = "sw_unit_patch.csv"                     # Tabla fuente con las estadísticas de las unidades (separada por tabuladores)

# Carga las plantillas base de cada categoría/grupo de unidad (ej. infantería, tanques, héroes, etc.)
templates = json.load(open("unit_templates.json", 'r', encoding='utf-8'))

lines = []    # Almacenará las filas leídas del CSV
patch = []    # Lista de operaciones JSON Patch (RFC 6902) que se escribirán al final
storage = {}  # Diccionario para registrar cada unidad creada con cantidad 1

# Lee todas las filas del archivo CSV si existe en la carpeta actual
if os.path.exists(input_csv):
    with open(input_csv, "r") as f:
        lines = f.readlines()
        f.close()

def trimquotes(inputstr: str):
    """
    Limpia comillas exteriores o caracteres basura alrededor de una cadena JSON
    (por ejemplo, cuando Excel o LibreOffice envuelven una celda JSON entre comillas extra)
    hasta dejar únicamente el bloque válido entre '{' y '}'.
    """
    new = inputstr
    while not new.startswith("{"):
        new = inputstr[1:]
    while not new.endswith("}"):
        new = new[:-1]
    return new

# ==============================================================================
# PROCESAMIENTO DEL CSV Y GENERACIÓN DE PARCHE JSON
# ==============================================================================

for line in lines:
    # Divide la fila en columnas usando el carácter de tabulación (\t)
    col = line.split("\t")

    # Mapeo de cada columna del CSV a su variable correspondiente
    ITEM_ID = col[0]                                # ID numérico único de la unidad
    ITEM_ASSET = col[1]                             # Nombre del archivo gráfico/animación (.swf)
    ITEM_NAME = col[2]                              # Nombre visible de la unidad en el juego
    ITEM_HEALTH = col[3]                            # Puntos de vida (life)
    ITEM_ATTACK = col[4]                            # Daño de ataque (attack)
    ITEM_RANGE = col[5]                             # Alcance de disparo/ataque (attack_range)
    ITEM_SPEED = col[6]                             # Velocidad de desplazamiento (velocity)
    ITEM_INTERVAL = col[7]                          # Tiempo de recarga entre ataques (attack_interval)
    ITEM_POPULATION = col[8]                        # Espacio de población que ocupa
    ITEM_SYRINGES = col[9]                          # Costo o recompensa en jeringas/mutágenos
    ITEM_XP = col[10]                               # Experiencia otorgada al construir/entrenar
    ITEM_COST = trimquotes(col[11])                 # Objeto JSON con el costo de compra (oro, petróleo, cash, etc.)
    ITEM_GROUP = col[12]                            # Nombre de la plantilla base en unit_templates.json
    ITEM_PROPERTIES = trimquotes(col[13])           # Objeto JSON con habilidades especiales y propiedades extra

    # Validación 1: Descarta la unidad si no tiene asignado un recurso gráfico (asset)
    if ITEM_ASSET == "":
        print(f"{ITEM_NAME} Failed - Asset missing")
        continue

    # Validación 2: Descarta la unidad si su plantilla de grupo no existe en unit_templates.json
    if ITEM_GROUP not in templates:
        print(f"{ITEM_NAME} Failed - Template {ITEM_GROUP} not found")
        continue

    # Crea una copia independiente (deepcopy) de la plantilla para no sobrescribir el molde original
    template = templates[ITEM_GROUP]
    item = copy.deepcopy(template)

    # Rellena la plantilla clonada con los datos específicos de la unidad actual
    item["id"] = str(ITEM_ID)
    item["img_name"] = str(ITEM_ASSET)
    item["name"] = str(ITEM_NAME)
    item["life"] = str(ITEM_HEALTH)
    item["attack"] = str(ITEM_ATTACK)
    item["attack_range"] = str(ITEM_RANGE)
    item["velocity"] = str(ITEM_SPEED)
    item["attack_interval"] = str(ITEM_INTERVAL)
    item["population"] = str(ITEM_POPULATION)
    item["syringes"] = str(ITEM_SYRINGES)
    item["xp"] = str(ITEM_XP)
    item["costs"] = ITEM_COST.replace("\\", "")           # Elimina barras invertidas de escape sobrantes
    item["properties"] = ITEM_PROPERTIES.replace("\\", "")

    # Construye la instrucción JSON Patch ("path": "/items/-" indica agregar al final del arreglo items)
    p = {}
    p["op"] = "add"
    p["path"] = "/items/-"
    p["value"] = item

    # Añade la operación a la lista de parches y registra la unidad en el inventario de prueba
    patch.append(p)
    storage[str(ITEM_ID)] = 1

    print(f"Made patch for {ITEM_NAME}")

# ==============================================================================
# ESCRITURA DE ARCHIVOS FINALES EN DISCO
# ==============================================================================

# Solo escribe los archivos si se logró procesar al menos una unidad válida
if len(patch) > 0:
    with open(patch_filename, 'w') as f:
        json.dump(patch, f)
    with open(output_storage, 'w') as f:
        json.dump(storage, f)
        print(f"Created patch for {len(patch)} items to {patch_filename}!")
else:
    print("Patch creation failed!")
