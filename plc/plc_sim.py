#!/usr/bin/env python3
"""
============================================================
 SkyGuard OT — Simulateur d'automate (PLC) Modbus/TCP
 Procédé simulé : circuit de refroidissement (cuve tampon)
------------------------------------------------------------
 Cet automate expose un serveur Modbus/TCP SANS aucune
 authentification ni chiffrement — comportement natif du
 protocole Modbus (RFC public, 1979). C'est précisément ce
 que le TP illustre : n'importe qui sur le réseau peut lire
 ET écrire les registres du procédé.

 CARTE DES REGISTRES (Holding Registers, adressage base 0)
   HR0  Consigne pompe d'alimentation  [0-100 %]   (R/W)  <- cible
   HR1  Consigne vanne d'évacuation     [0-100 %]   (R/W)  <- cible
   HR2  Niveau mesuré de la cuve        [0-100 %]   (R)    mesure
   HR3  État système                    [0-4]       (R)    voir ÉTATS
   HR4  Température du circuit           [°C]        (R)    mesure

 ÉTATS (HR3)
   0 = NORMAL         1 = ALARME NIVEAU HAUT
   2 = DÉBORDEMENT    3 = ALARME NIVEAU BAS
   4 = SURCHAUFFE
============================================================
"""

import threading
import time
import random
import logging

from pymodbus.server import StartTcpServer
from pymodbus.datastore import (
    ModbusSequentialDataBlock,
    ModbusSlaveContext,
    ModbusServerContext,
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s  %(message)s")
log = logging.getLogger("PLC")

# Code fonction Modbus pour les Holding Registers
FC_HOLDING = 3

# --- Valeurs initiales (point de fonctionnement nominal) --------------------
#      HR0  HR1  HR2  HR3  HR4
INIT = [50,  50,  50,  0,   35]

# Un seul esclave (unit id), 5 registres suffisent pour le procédé
_block = ModbusSequentialDataBlock(0, INIT)
store = ModbusSlaveContext(hr=_block, zero_mode=True)
context = ModbusServerContext(slaves=store, single=True)


def _clamp(v, lo, hi):
    return max(lo, min(hi, v))


def simulation_loop():
    """Boucle 'physique' : met à jour niveau + température à partir
    des consignes pompe/vanne écrites dans les registres."""
    level = float(INIT[2])
    temp = float(INIT[4])
    log.info("Boucle de simulation du procédé démarrée (tick = 0.5 s).")

    while True:
        # Lecture des consignes (écrites par l'IHM légitime… ou par l'attaquant)
        pump = _clamp(store.getValues(FC_HOLDING, 0, count=1)[0], 0, 100)
        valve = _clamp(store.getValues(FC_HOLDING, 1, count=1)[0], 0, 100)

        # Physique du niveau : bilan entrée (pompe) - sortie (vanne)
        level += (pump - valve) * 0.015 + random.uniform(-0.15, 0.15)
        level = _clamp(level, 0.0, 100.0)

        # Physique thermique : sous ~40 % de niveau, le refroidissement se
        # dégrade et la température grimpe (d'où le risque de surchauffe).
        target_temp = 35.0 + max(0.0, 40.0 - level) * 1.8
        temp += (target_temp - temp) * 0.06 + random.uniform(-0.2, 0.2)
        temp = _clamp(temp, 20.0, 150.0)

        # Détermination de l'état (priorité aux situations critiques)
        if level >= 99.5:
            state = 2      # DÉBORDEMENT
        elif temp >= 90.0:
            state = 4      # SURCHAUFFE
        elif level > 90.0:
            state = 1      # ALARME NIVEAU HAUT
        elif level < 15.0:
            state = 3      # ALARME NIVEAU BAS
        else:
            state = 0      # NORMAL

        # Écriture des mesures dans les registres
        store.setValues(FC_HOLDING, 2, [int(round(level))])
        store.setValues(FC_HOLDING, 3, [state])
        store.setValues(FC_HOLDING, 4, [int(round(temp))])

        time.sleep(0.5)


def main():
    sim = threading.Thread(target=simulation_loop, daemon=True)
    sim.start()
    log.info("=" * 52)
    log.info(" SkyGuard OT — PLC circuit de refroidissement")
    log.info(" Serveur Modbus/TCP sur 0.0.0.0:502  (aucune auth)")
    log.info("=" * 52)
    # Bloquant : sert les requêtes Modbus jusqu'à l'arrêt du conteneur
    StartTcpServer(context=context, address=("0.0.0.0", 502))


if __name__ == "__main__":
    main()
