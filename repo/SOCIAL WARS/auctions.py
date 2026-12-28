import json
import os

# Importaciones internas para rutas de archivos, marcas de tiempo y nombres de unidades
from bundle import AUCTIONS_DIR, CONFIG_DIR
from engine import timestamp_now
from get_game_config import get_name_from_item_id

class AuctionHouse():
    """Gestiona la Casa de Subastas (Auction House): creación, actualización, pujas y guardado de estado."""

    def __init__(self):
        # Definición de rutas para el archivo de configuración base y el estado activo de las subastas
        self.PATH_AH_CONFIG = CONFIG_DIR
        self.FILE_AH_CONFIG = os.path.join(self.PATH_AH_CONFIG, "auctionhouse.json")

        self.PATH_AH_STATE = AUCTIONS_DIR
        self.FILE_AH_STATE = os.path.join(self.PATH_AH_STATE, "auctions.json")

        # Carga la configuración de las subastas disponibles desde auctionhouse.json
        self.config = {
            "auctions": []
        }
        if os.path.exists(self.FILE_AH_CONFIG):
            self.config = json.load(open(self.FILE_AH_CONFIG))
        else:
            print("No Auction House config exists")

        # Carga o inicializa el estado persistente de las subastas en auctions.json
        self.auction_state = {
            "auctions": {}
        }
        if not os.path.exists(self.PATH_AH_STATE):
            os.makedirs(self.PATH_AH_STATE)
        if os.path.exists(self.FILE_AH_CONFIG):
            self.auction_state = json.load(open(self.FILE_AH_STATE))
            self.auctions = self.auction_state["auctions"]

        self.init_auctions()

    def init_auctions(self):
        """Inicializa la casa de subastas limpiando subastas obsoletas y actualizando sus tiempos."""
        updated = self._remove_auctions()
        updated |= self.update_all_auctions(timestamp_now(), update=False)

        if updated:
            self._write_state()

    def update_all_auctions(self, time_now: int, update: bool = True):
        """Recorre todas las subastas configuradas y verifica si alguna expiró o debe crearse."""
        updated = False
        for auction in self.config["auctions"]:
            updated |= self.update_auction(auction, time_now)

        if update and updated:
            self._write_state()

        return updated

    def _remove_auctions(self):
        """Elimina del estado activo las subastas que ya no existen en el archivo de configuración."""
        to_delete = []
        for uuid in self.auctions:
            if not self.get_auction_config(uuid):
                to_delete.append(uuid)
        for uuid in to_delete:
            name = get_name_from_item_id(self.auctions[uuid]["idUnit"])
            print(f"Deleted auction for {name} -> UUID: {uuid}")
            del self.auctions[uuid]
        return len(to_delete) > 0

    def get_auction_config(self, uuid: str):
        """Busca y devuelve la configuración base de una subasta específica mediante su UUID."""
        for auction in self.config["auctions"]:
            if auction["uuid"] == uuid:
                return auction

        return None

    def update_auction(self, auction: dict, time_now: int):
        """Crea una subasta si es nueva o la actualiza si ya existe en memoria."""
        uuid = str(auction["uuid"])
        seconds = auction["interval"] * 60

        updated = False
        if uuid in self.auctions:
            updated |= self._update_auction(self.auctions[uuid], uuid, auction, seconds, time_now)
        else:
            updated |= self._create_auction(uuid, auction, seconds, time_now)

        return updated    

    def _create_auction(self, uuid: str, auction: dict, seconds: int, time_now: int):
        """Crea una nueva entrada de subasta desde cero con sus precios iniciales y listas de pujas vacías."""
        bet = {
            "uuid": uuid,
            "idUnit": auction["unit"],
            "level": auction["level"],
            "beginDate": time_now,
            "endDate": time_now + seconds,
            "beginPrice": auction["price"],
            "currentPrice": auction["price"],
            "priceIncrement": auction["priceIncrement"],
            "betPrice": auction["betPrice"],
            "round": 1,
            "betUsers": [],
            "betUsersPrev": [],
            "bidders": [],
            "prevRoundBidders": [],
            "userRounds": []
        }

        self.auctions[uuid] = bet

        name = get_name_from_item_id(auction["unit"])
        print(f"Created auction for {name} as it didn't exist! -> UUID: {uuid}")
        return True

    def _update_auction(self, bet: dict, uuid: str, auction: dict, seconds: int, time_now: int):
        """Reinicia una subasta cuando su tiempo ha expirado, recalculando su nueva ventana de tiempo."""
        # Si la unidad configurada cambió respecto al estado guardado, recrea la subasta
        if bet["idUnit"] != auction["unit"]:
            return self._create_auction(uuid, auction, seconds, time_now)

        # Verifica si el tiempo límite (endDate) ya pasó
        if time_now > bet["endDate"]:
            # Da un margen de gracia de 60 segundos si hubo pujas activas antes de reiniciar
            if len(bet["betUsers"]) > 0 and time_now - bet["endDate"] < 60:
                return False
            difference = time_now - bet["endDate"]

            # Calcula cuántos ciclos completos pasaron y el tiempo transcurrido del ciclo actual
            count_expired = difference // seconds
            remaining = difference % seconds

            # Restablece los precios, fechas y listas de postores para la nueva ronda
            bet["level"] = auction["level"]
            bet["beginDate"] = time_now - remaining
            bet["endDate"] = bet["beginDate"] + seconds
            bet["beginPrice"] = auction["price"]
            bet["currentPrice"] = auction["price"]
            bet["priceIncrement"] = auction["priceIncrement"]
            bet["betPrice"] = auction["betPrice"]
            bet["round"] = 1
            bet["betUsers"] = []
            bet["betUsersPrev"] = []
            bet["bidders"] = []
            bet["prevRoundBidders"] = []
            bet["userRounds"] = []

            name = get_name_from_item_id(auction["unit"])
            print(f"Restarted auction for {name} as it expired! -> UUID: {uuid}")
            return True

        return False

    def _write_state(self):
        """Guarda en disco el estado actual de todas las subastas en formato JSON."""
        try:
            with open(self.FILE_AH_STATE, 'w') as f:
                json.dump(self.auction_state, f, indent="\t")
        except:
            print("Error: Could not write Auction House state to disk!")

    def _set_bet_flags(self, bet: dict, user_id: str, checkFinish: int = 0):
        """Asigna banderas de estado (si va ganando, si terminó, ganador) para la respuesta al cliente."""
        bet["isPrivate"] = 0
        bet["isWinning"] = 0
        bet["won"] = 1
        bet["finished"] = timestamp_now() >= bet["endDate"]
        bet["betDetail"] = []

        betUsers = bet["betUsers"]
        if len(betUsers) > 0:
            last = max(0, len(betUsers) - 1)
            user = betUsers[last]
            # Comprueba si el último usuario que pujó es el jugador actual
            if user["user_id"] == user_id:
                bet["isWinning"] = 1
            if checkFinish:
                if bet["isWinning"]:
                    bet["betWinner"] = user_id

    # ==========================================
    # MÉTODOS PÚBLICOS PARA EL SERVIDOR
    # ==========================================

    def set_bet(self, user_id: str, uuid: str, bet_amount: int, bet_round: int):
        """Registra una nueva puja de un jugador en una subasta e incrementa el precio actual."""
        if uuid in self.auctions:
            auction = self.auctions[uuid]

            user = {
                "user_id": user_id,
                "fb_name": "Test",
                "bet": bet_amount,
                "fb_picture": ""
            }
            bidder = {
                "user_id": user_id,
                "fb_name": "Test",
                "bet": bet_amount,
                "fb_picture": ""
            }

            auction["betUsers"].append(user)
            auction["bidders"].append(bidder)
            auction["currentPrice"] = bet_amount + auction["priceIncrement"]

        pass

    def get_auctions(self, user_id: str, level: int):
        """Actualiza y devuelve la lista completa de subastas activas formateadas para el jugador."""
        self.update_all_auctions(timestamp_now())

        bets = []

        for uuid in self.auctions:
            bet = json.loads(json.dumps(self.auctions[uuid]))

            self._set_bet_flags(bet, user_id)

            bets.append(bet)

        return bets

    def get_auction_detail(self, user_id: str, uuid: str, checkFinish: int):
        """Devuelve el detalle actualizado de una subasta puntual y verifica si ya tiene ganador."""
        if uuid in self.auctions:
            auction_data = self.get_auction_config(uuid)
            if not auction_data:
                return None
            if self.update_auction(auction_data, timestamp_now()):
                self._write_state()
            bet = json.loads(json.dumps(self.auctions[uuid]))

            self._set_bet_flags(bet, user_id, checkFinish)

            return bet

        return None
