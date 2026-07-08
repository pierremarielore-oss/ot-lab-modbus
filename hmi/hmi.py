#!/usr/bin/env python3
"""
============================================================
 SkyGuard OT — IHM / poste de conduite (SCADA)
------------------------------------------------------------
 - Lecture : interroge le PLC (~800 ms) et expose l'état.
 - Écriture : les curseurs du poste opérateur écrivent les
   consignes HR0/HR1. C'est EXACTEMENT ce qu'un attaquant
   fait aussi depuis le réseau — mais sans passer par l'IHM
   et sans authentification. D'où l'intérêt pédagogique.
============================================================
"""

import os
import logging

from flask import Flask, jsonify, render_template, request
from pymodbus.client import ModbusTcpClient

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("HMI")

PLC_HOST = os.environ.get("PLC_HOST", "plc")
PLC_PORT = int(os.environ.get("PLC_PORT", "502"))
FC_COUNT = 5  # HR0..HR4

STATE_LABELS = {
    0: ("NORMAL", "ok"),
    1: ("ALARME NIVEAU HAUT", "warn"),
    2: ("DÉBORDEMENT CUVE", "crit"),
    3: ("ALARME NIVEAU BAS", "warn"),
    4: ("SURCHAUFFE CIRCUIT", "crit"),
}

# Seuls les registres de consigne sont pilotables depuis l'IHM
WRITABLE = {0: "pompe", 1: "vanne"}

app = Flask(__name__)


def read_process():
    """Lit HR0..HR4 sur le PLC. Renvoie un dict ou {'online': False}."""
    client = ModbusTcpClient(PLC_HOST, port=PLC_PORT, timeout=2)
    try:
        if not client.connect():
            return {"online": False}
        rr = client.read_holding_registers(0, count=FC_COUNT)
        if rr.isError():
            return {"online": False}
        pump, valve, level, state, temp = rr.registers[:FC_COUNT]
        label, severity = STATE_LABELS.get(state, ("INCONNU", "warn"))
        return {
            "online": True,
            "pump": pump,
            "valve": valve,
            "level": level,
            "temp": temp,
            "state": state,
            "state_label": label,
            "severity": severity,
        }
    except Exception as exc:  # noqa: BLE001 - démonstrateur, on tolère tout
        log.warning("Lecture PLC impossible : %s", exc)
        return {"online": False}
    finally:
        client.close()


def write_setpoint(reg, value):
    """Écrit une consigne (HR0 pompe / HR1 vanne), bornée à 0-100 %."""
    try:
        reg = int(reg)
    except (TypeError, ValueError):
        return False, "registre invalide"
    if reg not in WRITABLE:
        return False, "registre non autorisé"
    try:
        value = max(0, min(100, int(value)))
    except (TypeError, ValueError):
        return False, "valeur invalide"

    client = ModbusTcpClient(PLC_HOST, port=PLC_PORT, timeout=2)
    try:
        if not client.connect():
            return False, "PLC injoignable"
        rr = client.write_register(reg, value)
        if rr.isError():
            return False, "écriture refusée par le PLC"
        return True, value
    except Exception as exc:  # noqa: BLE001
        return False, str(exc)
    finally:
        client.close()


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/state")
def api_state():
    return jsonify(read_process())


@app.route("/api/set", methods=["POST"])
def api_set():
    data = request.get_json(force=True, silent=True) or {}
    ok, res = write_setpoint(data.get("reg"), data.get("value"))
    if ok:
        return jsonify(ok=True, reg=int(data.get("reg")), value=res)
    return jsonify(ok=False, error=res), 400


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8090)
