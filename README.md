# SkyGuard OT — Démonstrateur pentest Modbus

Lab OT minimaliste pour le **Module 5 (sécurité industrielle)** du cours
Tests d'intrusion. Un automate simulé pilote un circuit de refroidissement et
expose un serveur **Modbus/TCP sans authentification** ; une IHM web montre le
procédé en temps réel. Les étudiants attaquent le PLC depuis Kali et observent
l'effet physique de leurs écritures.

## Composants

| Service | Rôle | Port |
|---------|------|------|
| `plc`  | Automate simulé (pymodbus) + physique du procédé | 502 (Modbus/TCP) |
| `hmi`  | Poste de conduite / synoptique web (Flask, lecture seule) | 8090 (HTTP) |

## Démarrage (sur l'hôte, comme DVWA / Juice Shop)

```bash
git clone <votre-repo> ot-lab
cd ot-lab
docker compose up --build -d
```

- IHM : **http://localhost:8090** (ou `http://<IP_hôte>:8090` depuis Kali)
- PLC : Modbus/TCP sur le port **502** de l'hôte

Arrêt / remise à zéro :
```bash
docker compose down          # arrêt
docker compose up --build -d # relance propre (registres réinitialisés)
```

## Attaque depuis Kali

```bash
pip install pymodbus==3.6.9
python3 attack/attack.py --host <IP_hôte> --read
python3 attack/attack.py --host <IP_hôte> --overflow   # débordement
python3 attack/attack.py --host <IP_hôte> --overheat   # surchauffe
```

La fiche étudiant complète est dans **`TP_OT_Modbus.md`** (recon `nmap`,
Metasploit, questions, remédiation IEC 62443 / MITRE ATT&CK for ICS).

## Sécurité

Ce lab expose volontairement un service vulnérable. **Ne l'exposez jamais sur
Internet** (VPS public, redirection de port…). Il est prévu pour un réseau de lab
isolé, en local sur la machine de chaque étudiant.

## Carte des registres

| Reg | Rôle | Accès |
|-----|------|-------|
| HR0 | Consigne pompe (0–100 %) | R/W |
| HR1 | Consigne vanne (0–100 %) | R/W |
| HR2 | Niveau cuve (%) | R |
| HR3 | État (0=NORMAL, 1=HAUT, 2=DÉBORDEMENT, 3=BAS, 4=SURCHAUFFE) | R |
| HR4 | Température (°C) | R |
