import json

# Importaciones internas para gestión de sesiones, configuración del juego y manipulación del mapa
from sessions import session, save_session
from get_game_config import get_name_from_item_id, get_attribute_from_item_id, get_attribute_from_goal_id, get_xp_from_level, get_weekly_reward_length, get_inventory_item_name, get_collection_name, get_collection_prize, get_premium_days
from constants import Constant
from engine import timestamp_now, apply_resources, map_add_item, map_add_item_from_item, map_get_item, map_pop_item, map_delete_item, push_unit, pop_unit, add_store_item, remove_store_item, bought_unit_add, unit_collection_complete, set_goals, inventory_set, inventory_add, inventory_remove, add_click, activate_item_click, buy_si_help, finish_si, push_dead_unit, resurrect_hero, push_queue_unit, pop_queue_unit, map_lose_item, push_queue_unit2
from math import ceil

def command(USERID, data):
    """Recibe el lote de comandos enviados por el cliente Flash, los ejecuta en orden y guarda la partida."""
    first_number = data["first_number"]
    publishActions = data["publishActions"]
    timestamp = data["ts"]
    tries = data["tries"]
    accessToken = data["accessToken"]
    commands = data["commands"]

    # Itera sobre cada acción enviada en la cola del cliente
    for i, comm in enumerate(commands):
        map_id = comm[0]
        cmd = comm[1]
        args = comm[2]
        resources_changed = comm[3]

        do_command(USERID, map_id, cmd, args, resources_changed)

    # Guarda los cambios resultantes en el archivo .save.json del jugador
    save_session(USERID)

def do_command(USERID, map_id, cmd, args, resources_changed):
    """Procesa y ejecuta individualmente cada comando de acción del juego."""
    save = session(USERID)
    time_now = timestamp_now()
    map = save["maps"][map_id]
    print (" [+] COMMAND: ", cmd, "(", args, ") -> ", sep='', end='')

    # Aplica primero las variaciones de recursos (oro, madera, petróleo, acero, cash, XP, maná)
    apply_resources(save, map, resources_changed)

    # Compra y colocación de una nueva unidad o edificio en el mapa
    if cmd == "buy":
        item_index = args[0]
        item_id = args[1]
        x = args[2]
        y = args[3]
        playerID = args[4]  # Equipo del jugador (1 = jugador)
        orientation = args[5]
        unknown = args[6]
        reason = args[7]

        if playerID == 1:
            bought_unit_add(save, item_id)

        map_add_item(map, item_index, item_id, x, y, orientation=orientation, player=playerID)

        print("Add", str(get_name_from_item_id(item_id)), "at", f"({x},{y})")
        return

    # Actualiza el avance del tutorial inicial y lo marca como completado al llegar al paso final
    elif cmd == "complete_tutorial":
        tutorial_step = args[0]
        print("Tutorial step", tutorial_step, "reached.")
        if tutorial_step >= 25 or tutorial_step == 15:
            print("Tutorial COMPLETED!")
            save["playerInfo"]["completed_tutorial"] = 1
        return
    
    # Registra el progreso parcial de una misión secundaria (goal)
    elif cmd == "set_goals":
        goal_id = args[0]
        progress = json.loads(args[1])  # formato: [visitado, pasoActual]

        set_goals(save["privateState"], goal_id, progress)

        print(f"Goal '", get_attribute_from_goal_id(goal_id, "title"), "' progressed.", sep='')
    
    # Notifica que una misión secundaria ha sido completada
    elif cmd == "complete_goal":
        goal_id = args[0]

        print(f"Goal '", get_attribute_from_goal_id(goal_id, "title"), "' completed.", sep='')

    # Actualiza el nivel del mapa cuando el jugador sube de nivel
    elif cmd == "level_up":
        new_level = args[0]

        map["level"] = new_level
        print("Level up! New level:", new_level)

    # Guarda variables internas de estado de la misión o capítulo actual
    elif cmd == "set_quest_var":
        key = args[0]
        value = args[1]

        if key == "idSimpleChapter":
            # Ignora esta clave para evitar que el juego reinicie los capítulos después del capítulo 9
            print(f"Ignored {key}")
            return

        questVars = map["currentQuestVars"]

        if key == "id":
            map["idCurrentMission"] = value
        if not map["currentQuestVars"]:
            map["currentQuestVars"] = {}
        map["currentQuestVars"][key] = value
        print(f"Set current quest {key} to '{value}'")

    # Cambia las coordenadas (x, y) de un edificio o unidad movida en el mapa
    elif cmd == "move":
        item_index = args[0]
        x = args[1]
        y = args[2]
        frame = args[3]
        string = args[4]

        item = map_get_item(map, item_index)
        if not item:
            print("Error: item not found.")
            return

        item[1] = x
        item[2] = y
        print("Move", str(get_name_from_item_id(item[0])), "to", f"({x},{y})")
    
    # Reinicia el temporizador de producción de un edificio tras recolectar sus recursos
    elif cmd == "collect":
        item_index = args[0]

        item = map_get_item(map, item_index)
        if not item:
            print("Error: item not found.")
            return

        item[3] = time_now

        print("Collect", str(get_name_from_item_id(item[0])))
    
    # Elimina un ítem vendido o destruido (si murió en batalla y es resucitable, lo envía a deadHeroes)
    elif cmd == "sell":
        item_index = args[0]
        reason = args[1]

        item = map_get_item(map, item_index)
        if not item:
            print("Error: item not found.")
            return
        
        resurrectable = False
        if reason == "KILL":
            resurrectable = push_dead_unit(save["privateState"], item)
        name = str(get_name_from_item_id(item[0]))
        map_delete_item(map, item_index)

        if resurrectable:
            print(f"Remove {name} (Resurrectable). Reason: {reason}")
        else:
            print(f"Remove {name}. Reason: {reason}")
    
    # Elimina una unidad o estructura destruida del mapa
    elif cmd == "kill":
        item_index = args[0]
        reason = args[1]
        
        item = map_get_item(map, item_index)
        if not item:
            print("Error: item not found.")
            return
        
        name = str(get_name_from_item_id(item[0]))
        map_delete_item(map, item_index)

        print(f"Kill {name}. Reason: {reason}")
    
    # Registra en consola la muerte de una unidad por su ID de tipo (sin índice de mapa)
    elif cmd == "kill_iid":
        item_id = args[0]
        reason_str = args[1]

        print("Killed", str(get_name_from_item_id(item_id)))
    # Elimina múltiples ítems del mapa en una sola operación (ej. limpiar escombros o árboles)
    elif cmd == "batch_remove":
        index_list = json.loads(args[0])

        for index in index_list:
            map_delete_item(map, index)
        
        print(f"Removed {len(index_list)} items.")

    # Cambia la orientación/rotación visual de un edificio o unidad
    elif cmd == "orient":
        item_index = args[0]
        orientation = args[1]

        item = map_get_item(map, item_index)
        if not item:
            print("Error: item not found.")
            return
        
        item[4] = int(orientation)

        print("Rotate", str(get_name_from_item_id(item[0])))

    # Desbloquea una nueva expansión de terreno en el mapa
    elif cmd == "expand":
        expansion = args[0]

        map["expansions"] += [int(expansion)]

        print("Unlocked Expansion", expansion)

    # Guarda un edificio o unidad del mapa dentro del almacén general (store)
    elif cmd == "store_item":
        item_index = args[0]

        item = map_pop_item(map, item_index)
        if not item:
            print("Error: item not found.")
            return

        item_id = item[0]
        name = str(get_name_from_item_id(item_id))

        add_store_item(map, item_id)

        print(f"Store {name}.")
    
    # Saca un ítem del almacén y lo coloca en el mapa en las coordenadas indicadas
    elif cmd == "place_stored_item":
        item_index = args[0]
        item_id = args[1]
        x = args[2]
        y = args[3]
        playerID = args[4]
        orientation = args[5]
        unknown_autoactivable_bool = args[6]
        unknown_imgIndex = args[7]
        name = str(get_name_from_item_id(item_id))

        remove_store_item(map, item_id)
        map_add_item(map, item_index, item_id, x, y, orientation=orientation)
        bought_unit_add(save, item_id)

        print(f"Placed stored {name}.")
    
    # Vende directamente un ítem que estaba guardado en el almacén
    elif cmd == "sell_stored_item":
        item_id = args[0]
        name = str(get_name_from_item_id(item_id))

        remove_store_item(map, item_id)

        print(f"Sell stored {name}.")

    # Añade directamente una lista de ítems al almacén (ej. recompensas de eventos o paquetes)
    elif cmd == "store_add_items":
        item_id_list = args[0]

        for item_id in item_id_list:
            add_store_item(map, item_id)
            bought_unit_add(save, item_id)

        print("Add to store", ", ".join([get_name_from_item_id(item_id) for item_id in item_id_list]))

    # Avanza un paso en la investigación del Área 51 (0) o Centro Robótico (1)
    elif cmd == "next_research_step":
        _type = args[0]  # 0: TYPE_AREA_51, 1: TYPE_ROBOTIC

        save["privateState"]["researchStepNumber"][_type] += 1
        save["privateState"]["timeStampDoResearch"][_type] = time_now

        print("Research step for", ["Area 51", "Robotic Center"][_type])

    # Acelera con Cash el tiempo de espera del paso de investigación actual
    elif cmd == "research_buy_step_cash":
        cash = args[0]
        _type = args[1]  # 0: TYPE_AREA_51, 1: TYPE_ROBOTIC

        save["privateState"]["timeStampDoResearch"][_type] = 0

        print("Buy research step for", ["Area 51", "Robotic Center"][_type])

    # Completa la unidad investigada actual y avanza a la siguiente en el árbol de investigación
    elif cmd == "next_research_item":
        _type = args[0]  # 0: TYPE_AREA_51, 1: TYPE_ROBOTIC

        save["privateState"]["researchItemNumber"][_type] += 1
        save["privateState"]["researchStepNumber"][_type] = 0
        save["privateState"]["timeStampDoResearch"][_type] = 0

        print("Finished research for", ["Area 51", "Robotic Center"][_type])

    # Reinicia el progreso de investigación al inicio del árbol
    elif cmd == "reset_research_item":
        _type = args[0]  # 0: TYPE_AREA_51, 1: TYPE_ROBOTIC

        save["privateState"]["researchItemNumber"][_type] = 0
        save["privateState"]["researchStepNumber"][_type] = 0
        save["privateState"]["timeStampDoResearch"][_type] = 0

        print("Reset research for", ["Area 51", "Robotic Center"][_type])

    # Sincroniza los recursos del servidor con los valores enviados por el cliente Flash
    elif cmd == "flash_debug":
        cash = args[0]
        unknown = args[1]
        xp = args[2]
        gold = args[3]
        oil = args[4]
        steel = args[5]
        wood = args[6]
        playerInfo = save["playerInfo"]

        playerInfo["cash"] = cash
        map["xp"] = xp
        map["gold"] = gold
        map["oil"] = oil
        map["steel"] = steel
        map["wood"] = wood

        print("Keep up with resources.")
    
    # Suma puntos de experiencia (XP) a una unidad específica en el mapa (o al subirla con Cash)
    elif cmd == "add_xp_unit":
        item_index = args[0]
        xp_gain = args[1]
        level = None
        if len(args) > 2:
            level = args[2]
        
        item = map_get_item(map, item_index)
        if not item:
            print("Error: item not found.")
            return

        attr = item[6]
        if "xp" not in attr:
            attr["xp"] = xp_gain
        else:
            attr["xp"] += xp_gain

        if level:
            print(f"{get_name_from_item_id(item[0])} +{xp_gain}xp BOUGHT LEVEL UP -> {level}")
        else:
            print(f"{get_name_from_item_id(item[0])} +{xp_gain}xp")

    # Entrega el premio semanal (Monday Bonus) y bloquea el reclamo hasta el próximo lunes
    elif cmd == "weekly_reward":
        if len(args) > 4:
            item_index = args[0]
            item_id = args[1]
            x = args[2]
            y = args[3]
            playerID = args[4]

            map_add_item(map, item_index, item_id, x, y, player=playerID)
            bought_unit_add(save, item_id)

            print("Won", str(get_name_from_item_id(item_id)))
        else:
            print("Won resources")

        save["privateState"]["timeStampMondayBonus"] = time_now
        save["privateState"]["weeklyRewardIndex"] = (save["privateState"]["weeklyRewardIndex"] + 1) % get_weekly_reward_length()

    # Mete una unidad del mapa dentro de un edificio (cuartel, búnker, transporte)
    elif cmd == "push_unit":
        index_unit = args[0]
        index_building = args[1]

        unit = map_pop_item(map, index_unit)
        building = map_get_item(map, index_building)

        if not unit:
            print("Error: unit not found.")
            return
        if not building:
            print("Error: building not found.")
            return

        push_unit(unit, building)

        print("Pushed", str(get_name_from_item_id(unit[0])), "to", str(get_name_from_item_id(building[0])))

    # Saca una unidad alojada dentro de un edificio y la despliega en el mapa
    elif cmd == "pop_unit":
        index_building = args[0]
        index_unit = args[1]
        item_id = args[2]
        x = args[3]
        y = args[4]
        playerID = args[5]
        unknown = args[6]

        building = map_get_item(map, index_building)
        if not building:
            print("Error: building not found.")
            return

        unit = pop_unit(building, item_id)
        if not unit:
            print("Error: no units in building.")
            return

        unit[0] = item_id
        unit[1] = x
        unit[2] = y
        unit[7] = playerID

        map_add_item_from_item(map, index_unit, unit)

        print("Popped", str(get_name_from_item_id(unit[0])), "from", str(get_name_from_item_id(building[0])))

    # Activa o desactiva un edificio especial (ej. radares o potenciadores temporales)
    elif cmd == "activate":
        item_id = args[0]
        activate = args[1]

        item = map_get_item(map, item_id)
        if not item:
            print("Error: item not found.")
            return

        if activate > 0:
            item[3] = time_now
            item[6]["cp"] = args[1]
            print("Activated", str(get_name_from_item_id(item[0])), "Set CP to", str(activate))
        else:
            item[3] = time_now
            item[6] = {}
            print("Deactivated", str(get_name_from_item_id(item[0])))

    # Avanza al siguiente capítulo de la campaña principal (reiniciando al 1 después del 99)
    elif cmd == "collect_mission":
        next_mission = args[0]
        if next_mission > 99:
            next_mission = 1

        map["idCurrentMission"] = str(next_mission)
        map["timestampLastChapter"] = time_now
        map["currentQuestVars"] = {}

        print("Advanced to mission", str(next_mission))

    # Entrega la recompensa diaria consecutiva (días 1 al 5)
    elif cmd == "win_daily_bonus":
        item = args[0]
        next_id = args[1] + 1

        privateState = save["privateState"]

        if next_id > 5:
            next_id = 1

        privateState["timestampLastBonus"] = time_now
        privateState["bonusNextId"] = next_id

        if item > 0:
            bought_unit_add(save, item)
            add_store_item(map, item)
            print("Put", str(get_name_from_item_id(item)), "in storage")
        else:
            print("Rewarded resources")
    # Registra un intercambio en el mercado con un límite máximo de 20 intercambios diarios
    elif cmd == "trade_resource":
        resource_type = args[0]
        sold = args[1]  # 1 si se vendió, 2 si se compró

        num_trades = map["numTradesDone"] + 1
        map["numTradesDone"] = min(20, num_trades)
        map["timestampLastTrade"] = time_now

        print(f"Remaining trades: {20-num_trades}")

    # Compra directa con Cash de una unidad desde el álbum de colecciones
    elif cmd == "buy_stored_item_cash":
        item_id = args[0]

        bought_unit_add(save, item_id)
        add_store_item(map, item_id)
        print("Bought", str(get_name_from_item_id(item_id)), "from unit collection")

    # Marca como completada una colección de unidades en el álbum
    elif cmd == "unit_collections_completed":
        collection_id = args[0]

        unit_collection_complete(save, collection_id)
        print("Completed unit collection", str(collection_id))

    # Suma ítems consumibles al inventario privado (licencias, jeringas, piezas)
    elif cmd == "add_inventory_item":
        item = args[0]
        quantity = args[1]

        inventory_add(save["privateState"], item, quantity)
        name = get_inventory_item_name(item)
        print(f"Added {quantity} {name} to inventory")

    # Descuenta ítems consumibles del inventario privado
    elif cmd == "remove_inventory_item":
        item = args[0]
        quantity = args[1]

        inventory_remove(save["privateState"], item, quantity)
        name = get_inventory_item_name(item)
        print(f"Removed {quantity} {name} from inventory")

    # Entrega el premio al completar (o comprar con Cash) una colección de objetos
    elif cmd == "complete_collection":
        collection_id = args[0]
        bought = args[1]

        privateState = save["privateState"]

        prize = get_collection_prize(collection_id)

        for key in prize:
            add_store_item(map, int(key), prize[key])

        collection_name = get_collection_name(collection_id)

        if collection_id not in privateState["collections"]:
            privateState["collections"].append(collection_id)

        if bought:
            print(f"Bought {collection_name}")
        else:
            print(f"Completed {collection_name}")

    # Suma un clic de progreso a un edificio que requiere varios clics para construirse
    elif cmd == "add_click":
        index = args[0]

        item = map_get_item(map, index)
        if not item:
            print("Error: item not found.")
            return

        add_click(item)

        print("Added click to", str(get_name_from_item_id(item[0])))

    # Finaliza la construcción por clics de un edificio
    elif cmd == "activate_item_click":
        index = args[0]

        item = map_get_item(map, index)
        if not item:
            print("Error: item not found.")
            return

        activate_item_click(item)

        print("Click to build finished for", str(get_name_from_item_id(item[0])))

    # Compra un espacio de ayuda social (SI) con Cash para terminar un edificio sin esperar amigos
    elif cmd == "buy_si_help":
        index = args[0]

        item = map_get_item(map, index)
        if not item:
            print("Error: item not found.")
            return

        buy_si_help(item)

        print("Bought SI help for", str(get_name_from_item_id(item[0])))

    # Completa la fase de ayuda social de un edificio y lo deja operativo
    elif cmd == "finish_si":
        index = args[0]

        item = map_get_item(map, index)
        if not item:
            print("Error: item not found.")
            return

        finish_si(item)

        print("Finished SI for", str(get_name_from_item_id(item[0])))

    # Reinicia el tablero del minijuego de dardos con una nueva semilla aleatoria
    elif cmd == "darts_reset":
        seed = args[0]

        privateState = save["privateState"]
        privateState["dartsRandomSeed"] = seed
        privateState["dartsBalloonsShot"] = []
        privateState["dartsHasFree"] = True
        privateState["dartsGotExtra"] = False
        privateState["timeStampDartsReset"] = time_now
        privateState["timeStampDartsNewFree"] = time_now

        print(f"Reset Targets (SEED: {seed})")

    # Otorga un tiro gratuito adicional en el minijuego de dardos
    elif cmd == "darts_new_free":
        privateState = save["privateState"]
        privateState["dartsHasFree"] = True
        privateState["timeStampDartsNewFree"] = time_now

        print(f"Given free Targets shot")

    # Registra el disparo a un globo/objetivo en dardos y marca si ganó el premio mayor
    elif cmd == "darts_shoot_balloon":
        index = args[0]
        won_extra = args[1]

        privateState = save["privateState"]
        targets = privateState["dartsBalloonsShot"]
        if index not in targets:
            targets.append(index)
        
        privateState["dartsHasFree"] = False
        privateState["timeStampDartsNewFree"] = time_now
        if won_extra:
            privateState["dartsGotExtra"] = True

        if won_extra:
            print(f"Shot Target {index} and won the game!")
        else:
            print(f"Shot Target {index}")

    # Activa o extiende la duración de la cuenta VIP/Premium según el paquete comprado
    elif cmd == "buy_premium_account":
        package_index = args[0]
        days = get_premium_days(package_index)

        privateState = save["privateState"]
        ts_premium = privateState["timeStampEndPremium"]
        if time_now >= ts_premium:
            privateState["timeStampEndPremium"] = time_now + days * 86400
            print(f"Bought Premium Account for {days} day(s)")
        else:
            privateState["timeStampEndPremium"] += days * 86400
            print(f"Extended Premium Account for {days} day(s)")

    # Resucita un héroe/unidad caída y la vuelve a colocar en el mapa
    elif cmd == "resurrect_hero":
        index = args[0]
        item_id = args[1]
        x = args[2]
        y = args[3]
        used_syringe = args[4]

        resurrect_hero(save["privateState"], item_id)
        map_add_item(map, index, item_id, x, y)

        print(f"Resurrected", str(get_name_from_item_id(item_id)))

    # Configura el recurso seleccionado en el Mercado de Aliados
    elif cmd == "set_resource_allies":
        resource = args[0]
        index = args[1]

        item = map_get_item(map, index)
        if item:
            item[3] = time_now
            finish_si(item)
        
        map["resourceAlliesMarket"] = resource
        print("Set Allies Market resource")

    # Registra la compra de maná (el descuento de Cash ya se aplicó en apply_resources)
    elif cmd == "buy_mana_new":
        print("Bought mana")

    # Compra y añade un hechizo mágico al inventario de magias del jugador
    elif cmd == "buy_magic":
        magic_id = args[0]

        privateState = save["privateState"]
        magics = privateState["magics"]
        if str(magic_id) in magics:
            magics[str(magic_id)] += min(50, magics[str(magic_id)] + 1)
        else:
            magics[str(magic_id)] = 0

        print("Bought magic spell")

    # Registra el uso de un hechizo mágico en batalla
    elif cmd == "use_magic":
        magic_id = args[0]

        privateState = save["privateState"]
        magics = privateState["magics"]
        if str(magic_id) in magics:
            magics[str(magic_id)] = min(50, magics[str(magic_id)] + 1)
        else:
            magics[str(magic_id)] = 0
        
        print("Used magic spell")
    # Añade una unidad a la cola de entrenamiento de un cuartel
    elif cmd == "push_queue_unit":
        index = args[0]

        item = map_get_item(map, index)
        if not item:
            print("Error: item not found.")
            return

        push_queue_unit(item)
        print("Pushed unit.")
    
    # Añade una unidad específica a la cola de fusión del edificio Atom Fusion
    elif cmd == "push_queue_unit2":
        atom_fusion_index = args[0]
        unit_id = args[1]

        atom_fusion = map_get_item(map, atom_fusion_index)
        if not atom_fusion:
            print("Error: Atom Fusion not found.")
            return
        
        push_queue_unit2(atom_fusion, unit_id)
        print("Pushed", get_name_from_item_id(unit_id), "to Atom Fusion.")

    # Retira una unidad ya entrenada de la cola de producción de un edificio
    elif cmd == "pop_queue_unit":
        index = args[0]

        item = map_get_item(map, index)
        if not item:
            print("Error: item not found.")
            return

        pop_queue_unit(item)
        print("Popped unit.")

    # Entrega todas las unidades incluidas en un paquete de oferta especial comprado
    elif cmd == "buy_offer_pack":
        package_id = args[0]
        item_list = args[1]

        items = json.loads(item_list)
        for item in items:
            add_store_item(map, item)

        print("Bought Offer Pack")
    
    # Compra potenciadores para Atom Fusion (pendiente de implementación detallada)
    elif cmd == "buy_powerups":
        powerup_index = args[0]

        print("Buy Atom Fusion PowerUP")
    
    # Acelera con Cash el tiempo de fusión en Atom Fusion poniendo su temporizador en 0
    elif cmd == "soulmixer_speedup":
        atom_fusion_index = args[0]

        atom_fusion = map_get_item(map, atom_fusion_index)

        start = atom_fusion[6]["ts"]
        now = timestamp_now()
        sm_training_time = int(get_attribute_from_item_id(atom_fusion[6]["ui"], "sm_training_time"))

        remaining_time = sm_training_time - (now - start)
        cash_cost = ceil(remaining_time / 3600)

        atom_fusion[6]["ts"] = 0

        print(f"Buy Atom Fusion Speedup for {get_name_from_item_id(atom_fusion[6]['ui'])}. Cost: {cash_cost} cash.")

    # Guarda el rango/dificultad completada de una misión (comando de administrador)
    elif cmd == "admin_set_quest_rank":
        quest_index = args[0]
        difficulty = args[1]

        privateState = save["privateState"]
        privateState["questsRank"][str(quest_index)] = difficulty 

    # Procesa el resultado al terminar una misión PvE: descuenta bajas y guarda el tiempo de enfriamiento
    elif cmd == "end_quest":
        response = None

        try:
            response = json.loads(args[0])
        except:
            print("Error: Failed to parse command.")
            return

        if not response:
            print("Error: Failed to parse command.")
            return

        win = False
        duration = 0
        units = None
        _map = 0
        difficulty = None
        voluntary_end = True
        quest_id = None

        if "win" in response:
            win = response["win"]
        if "duration" in response:
            duration = response["duration"]
        if "units" in response:
            units = response["units"]
        if "map" in response:
            _map = response["map"]
        if "difficulty" in response:
            difficulty = max(1, min(3, response["difficulty"]))
        if "voluntary_end" in response:
            voluntary_end = response["voluntary_end"]
        if "quest_id" in response:
            quest_id = response["quest_id"]

        # Calcula las unidades perdidas en la misión (enviadas - sobrevivientes) y las elimina del mapa
        privateState = save["privateState"]
        for unit in units:
            lost = max(0, unit[2] - unit[3])
            if lost > 0:
                item = unit[0]
                print(f"Lost {lost} {get_name_from_item_id(unit[0])}(s)")
                map_lose_item(map, privateState, unit[0], lost)

        if not quest_id:
            print("Error: No quest played.")
            return
        
        map["questTimes"][str(quest_id)] = time_now
        if win:
            print(f"Won quest {quest_id}")
        else:
            print(f"Failed quest {quest_id}")

    # Procesa el resultado de un ataque PvP contra otro jugador o vecino
    elif cmd == "end_attack":
        response = None
        unknown = args[1]

        try:
            response = json.loads(args[0])
        except:
            print("Error: Failed to parse command.")
            return

        if not response:
            print("Error: Failed to parse command.")
            return

        voluntary_end = True
        victim = None
        attacker = None
        resources = None
        honor = 0
        duration = 0
        townhall_gold = 0
        win = False
        different_island = True
        victim_units = None
        attacker_units = None
        resources_victim = None

        if "voluntary_end" in response:
            voluntary_end = response["voluntary_end"]
        if "victim" in response:
            victim = response["victim"]
        if "attacker" in response:
            attacker = response["attacker"]
        if "resources" in response:
            resources = response["resources"]
        if "honor" in response:
            honor = response["honor"]
        if "duration" in response:
            duration = response["duration"]
        if "townhall_gold" in response:
            townhall_gold = response["townhall_gold"]
        if "win" in response:
            win = response["win"]
        if "different_island" in response:
            different_island = response["different_island"]
        if "victim_units" in response:
            victim_units = response["victim_units"]
        if "attacker_units" in response:
            attacker_units = response["attacker_units"]
        if "resources_victim" in response:
            resources_victim = response["resources_victim"]
        
        # Descuenta del mapa las tropas que el atacante perdió durante el combate
        privateState = save["privateState"]
        for unit in attacker_units:
            lost = max(0, unit[2] - unit[3])
            if lost > 0:
                item = unit[0]
                print(f"Lost {lost} {get_name_from_item_id(unit[0])}(s)")
                map_lose_item(map, privateState, unit[0], lost)

        if "name" in victim:
            name = victim["name"]
            if win:
                print(f"Won battle against {name}")
            else:
                print(f"Lost battle against {name}")
        else:
            if win:
                print(f"Won battle")
            else:
                print(f"Lost battle")

    # Registra que se publicó una unidad en Facebook Open Graph
    elif cmd == "rt_open_graph_unit":
        item = args[0]

        privateState = save["privateState"]
        if "publishedOpenGraphUnit" not in privateState:
            privateState["publishedOpenGraphUnit"] = []
        if type(privateState["publishedOpenGraphUnit"]) != list:
            privateState["publishedOpenGraphUnit"] = []
        if str(item) not in privateState["publishedOpenGraphUnit"]:
            privateState["publishedOpenGraphUnit"].append(str(item))
        
        print(f"Open Unit Graph for {get_name_from_item_id(item)}")

    # Marca que el jugador ya abrió por primera vez la Casa de Subastas (Marketplace)
    elif cmd == "first_time_marketplace":
        privateState = save["privateState"]
        privateState["marketPlaceFirstTime"] = True
        
        print("Seen Auction House")

    # Adelanta el reloj interno de todos los edificios, investigaciones y misiones (comando de depuración/aceleración)
    elif cmd == "fast_forward":
        seconds = args[0]

        privateState = save["privateState"]

        map["timestamp"] = max(0, map["timestamp"] - seconds)
        map["timestampLastChapter"] = max(0, map["timestampLastChapter"] - seconds)
        map["timestampLastTreasure"] = max(0, map["timestampLastTreasure"] - seconds)
        map["timestampLastTrade"] = max(0, map["timestampLastTrade"] - seconds)
        privateState["timestampLastBonus"] = max(0, privateState["timestampLastBonus"] - seconds)
        privateState["timestampLastAllianceBonus"] = max(0, privateState["timestampLastAllianceBonus"] - seconds)
        privateState["timeStampDartsNewFree"] = max(0, privateState["timeStampDartsNewFree"] - seconds)
        privateState["tsAttacksReset"] = max(0, privateState["tsAttacksReset"] - seconds)
        privateState["tsSpyingsReset"] = max(0, privateState["tsSpyingsReset"] - seconds)

        # Adelanta los temporizadores de investigación activos
        research_timers = privateState["timeStampDoResearch"]
        num_research_timers = len(research_timers)
        i = 0
        while i < num_research_timers:
            research_timers[i] = max(0, research_timers[i] - seconds)
            i += 1

        # Adelanta los tiempos de producción y fusión de cada edificio del mapa
        items = map["items"]
        for index in items:
            data = items[index]
            data[3] = max(0, data[3] - seconds)

            if data[6]:
                if "ts" in data[6]:
                    data[6]["ts"] = max(0, data[6]["ts"] - seconds)

        # Adelanta los tiempos de enfriamiento de las misiones
        questTimes = map["questTimes"]
        for key in questTimes:
            questTimes[key] = max(0, questTimes[key] - seconds)

        print(f"Fast forwarded {seconds} seconds")

    # Comando de comprobación de conexión activa con el servidor
    elif cmd == "ping":
        print("Pong")

    # Sincronización periódica de variables del jugador
    elif cmd == "set_variables":
        print("Set player resources")

    # Captura cualquier comando no reconocido para evitar fallos en el servidor
    else:
        print(f"Unhandled command '{cmd}' -> args", args)
        return
