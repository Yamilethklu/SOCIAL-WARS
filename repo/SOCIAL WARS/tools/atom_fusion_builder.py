import json
import jsonpatch
import math

# Carga el archivo principal de configuración del juego (donde están todos los ítems/unidades)
config = json.load(open("../config/main.json"))

# Aplica parches previos necesarios antes de calcular (el edificio Atom Fusion y correcciones de unidades)
patch = json.load(open("../config/patch/atom_fusion_item.json", 'r'))
jsonpatch.apply_patch(config, patch, in_place=True)
patch = json.load(open("../config/patch/unit_patch.json", 'r'))
jsonpatch.apply_patch(config, patch, in_place=True)

# Carga la lista manual de IDs de unidades que no deben aparecer en Atom Fusion (ej. jefes o unidades especiales)
exclude_list = json.load(open("atom_fusion_excluded_units.json", 'r'))

def must_exclude(item):
	"""
	Filtra qué ítems quedan fuera de la Fusión Atómica.
	Excluye:
	- Todo lo que no sea una unidad (type != "u", como edificios o decoraciones).
	- Unidades bloqueadas o encadenadas ("chained" en su nombre).
	- Obreros/trabajadores (group_type == "WORKER").
	- Cualquier ID incluido en atom_fusion_excluded_units.json.
	"""
	if item["type"] != "u" \
	  or "chained" in item["name"].lower() \
	  or item["group_type"] == "WORKER" \
	  or item["id"] in exclude_list:
		return True
	return False

# ==============================================================================
# FÓRMULAS DE CÁLCULO DE PODER (BREEDING ORDER)
# Parámetros recibidos:
#   a  = ataque (attack)
#   ar = rango de ataque (attack_range)
#   ai = intervalo entre ataques (attack_interval)
#   d  = defensa (defense)
#   l  = puntos de vida (life)
#   v  = velocidad de movimiento (velocity)
# ==============================================================================

def breeding_order_simple(a, ar, ai, d, l, v):
	"""Fórmula lineal experimental (en desuso) que combina todas las estadísticas."""
	return int( (10 * a * ar)/(ai + 1) + (10 * d) + (l/100) + v )

def breeding_order_tier_based(a, ar, ai, d, l, v):
	"""Fórmula escalonada experimental (en desuso) dividida en 4 rangos (Tier 1 a 4) según vida y DPS."""
	dps = a / (ai / 30)
	breeding_order = 1
	if l > 8000: # TIER 4
		breeding_order = int(max(220, min(2000, -510 + pow(l / 900, 3) + pow(dps * 1, 0.5))))
	elif l > 2500: # TIER 3
		breeding_order = int(max(150, min(219, 150 + pow(l / 1100, 2) + pow(dps * 1, 0.5))))
	elif l > 1600: # TIER 2
		breeding_order = int(max(75, min(149, 10 + pow(l / 225, 2) + pow(dps * 5, 0.5))))
	else: # TIER 1
		breeding_order = int(max(1, min(74, -4 + pow(l / 200, 2) + pow(dps * 5, 0.5))))
	sm_training_time = 1000 * breeding_order # en segundos
	return breeding_order

def breeding_order_health(a, ar, ai, d, l, v):
	"""
	FÓRMULA ACTIVA: Calcula el orden/nivel de fusión dividiendo la vida entre 20,
	estableciendo un límite máximo de 240 para unidades muy resistentes.
	"""
	return min(int(l/20), 240)

def breeding_order_simple2(a, ar, ai, d, l, v):
	"""Variante experimental (en desuso) que además imprime los valores por consola."""
	print("attack", a, "range", ar, "interval", ai, "defense", d, "life", l, "vel", v)
	return int( (10 * a * ar)/(ai + 1) + (l/10) + v )

# ==============================================================================
# GENERACIÓN DEL ARCHIVO DE PARCHE JSON (RFC 6902)
# ==============================================================================

patch_str = ""
bool_first = True

# Recorre cada ítem de la configuración principal junto con su posición (index)
for index, item in enumerate(config["items"]):

	# Salta el ítem si no es elegible para Atom Fusion
	if must_exclude(item):
		continue

	# Extrae las estadísticas base de combate de la unidad
	a = int(item["attack"])
	ar = int(item["attack_range"])
	ai = int(item["attack_interval"])
	d = int(item["defense"])
	l = int(item["life"])
	v = int(item["velocity"])

	# Calcula el rango de fusión (breeding_order) y el tiempo que tardará en fusionarse (en segundos)
	breeding_order = breeding_order_health(a, ar, ai, d, l, v)
	sm_training_time = 2000 * breeding_order # Ej. breeding_order 10 = 20,000 segundos

	# Crea las dos instrucciones JSON Patch para inyectar ambos valores en el ítem correspondiente
	patch_breeding_order = {
		"op": "add",
		"path": f"/items/{index}/breeding_order",
		"value": f"{breeding_order}"
	}
	sm_training_time_order = {
		"op": "add",
		"path": f"/items/{index}/sm_training_time",
		"value": f"{sm_training_time}"
	}

	# Muestra en consola el resultado calculado para cada unidad procesada
	print(f'{breeding_order} = [{item["id"]}]{item["name"]}')

	# Concatena las operaciones formateadas como un arreglo JSON válido
	patch_str += ("[" if bool_first else ",") + "\n\n" + json.dumps(patch_breeding_order) + ",\n" + json.dumps(sm_training_time_order)
	bool_first = False

patch_str += "\n\n]"

# Guarda el resultado final en config/patch/ para que el servidor lo cargue automáticamente
fd = open("../config/patch/atom_fusion_items_data.json", 'w')
fd.write(patch_str)
fd.close()
