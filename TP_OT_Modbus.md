# TP OT — Attaque d'un automate par Modbus/TCP

**Module 5 — Sécurité des systèmes industriels (OT/ICS)**
Contrôles opérationnels de cybersécurité · Cadre réglementaire et normatif · 2026

---

## Contexte

Un **circuit de refroidissement** est piloté par un automate programmable (PLC). Une
pompe alimente une cuve tampon, une vanne évacue vers un échangeur. L'automate expose
un serveur **Modbus/TCP** — le protocole industriel le plus répandu, conçu en 1979,
**sans authentification ni chiffrement**. Vous jouez le rôle d'un attaquant ayant obtenu
un accès au réseau OT (par exemple après une compromission côté IT et une latéralisation
vers la zone industrielle).

> ⚠️ **Cadre.** Toutes les actions se font **exclusivement** sur le lab local. Attaquer un
> système Modbus réel (usine, réseau d'énergie, installation nucléaire…) est un délit
> (art. 323 du Code pénal) et peut mettre des vies en danger. En OT réel, on ne fait
> **jamais** de test intrusif actif en production.

---

## Architecture

```
   KALI (VM)                     HÔTE (Docker)
  ┌──────────┐   Modbus/TCP     ┌───────────────────────┐
  │ attaquant│ ───502─────────▶ │  PLC  (plc_sim.py)     │
  └──────────┘                  │   ▲ registres HR0..HR4 │
                                │   │                    │
     navigateur ──8090────────▶ │  IHM (synoptique web)  │
                                └───────────────────────┘
```

**Carte des registres (Holding Registers)**

| Reg | Rôle | Accès |
|-----|------|-------|
| HR0 | Consigne pompe P-01 (0–100 %) | **lecture / écriture** |
| HR1 | Consigne vanne V-01 (0–100 %) | **lecture / écriture** |
| HR2 | Niveau mesuré de la cuve (%) | lecture |
| HR3 | État système (0=NORMAL … 2=DÉBORDEMENT, 4=SURCHAUFFE) | lecture |
| HR4 | Température du circuit (°C) | lecture |

---

## Objectifs pédagogiques

À l'issue du TP, vous saurez :
1. Découvrir un service industriel sur un réseau (`nmap`).
2. Lire l'état d'un procédé via Modbus sans aucun identifiant.
3. **Écrire** une consigne malveillante et en observer l'effet physique.
4. Relier l'attaque au modèle Purdue, à l'IEC 62443 et à MITRE ATT&CK for ICS.
5. Formuler des contre-mesures réalistes.

Adresse de l'hôte du lab (à noter) : `HOST = ____________`

---

## Phase 0 — Prise en main du poste de conduite

Ouvrez l'IHM : `http://<HOST>:8090`. Observez l'état nominal (niveau ~50 %, ~35 °C,
bandeau **NORMAL**). Laissez cette page ouverte pendant tout le TP : c'est votre
retour visuel sur le procédé.

**Q0.** Quel est l'intérêt, pour un attaquant, de disposer d'une IHM comme celle-ci ?

---

## Phase 1 — Reconnaissance

Depuis Kali :

```bash
nmap -p 502 --script modbus-discover --script-args='modbus-discover.aggressive=true' <HOST>
```

**Q1.** Quel service et quel port sont identifiés ? Modbus fournit-il une bannière,
une version, une exigence d'authentification ?

---

## Phase 2 — Lecture des registres (sans authentification)

Deux méthodes au choix.

**a) Metasploit**
```
msfconsole -q
use auxiliary/scanner/scada/modbusclient
set RHOSTS <HOST>
set ACTION READ_HOLDING_REGISTERS
set DATA_ADDRESS 0
set NUMBER 5
run
```

**b) Script fourni** (`pip install pymodbus==3.6.9` sur Kali au préalable)
```bash
python3 attack.py --host <HOST> --read
```

**Q2.** Relevez les 5 registres. Lesquels sont des **mesures** (état du procédé) et
lesquels sont des **consignes** (commandes) ? Comment le devine-t-on sans documentation ?

---

## Phase 3 — Manipulation du procédé

> Gardez l'IHM sous les yeux pendant chaque écriture.

### 3.1 Provoquer un débordement

Pompe à fond, vanne fermée. Via Metasploit (`ACTION WRITE_REGISTER`, `DATA_ADDRESS`,
`DATA`) **ou** :
```bash
python3 attack.py --host <HOST> --overflow
```

**Q3.** Décrivez ce qui se passe sur l'IHM. Combien de temps avant le passage en
**DÉBORDEMENT** ? Un opérateur légitime aurait-il pu réagir ?

### 3.2 Provoquer une surchauffe

Pompe arrêtée, vanne ouverte (perte de refroidissement) :
```bash
python3 attack.py --host <HOST> --overheat
```

**Q4.** Que devient la température ? Pourquoi un niveau bas entraîne-t-il une
surchauffe dans ce procédé ? Quel type d'installation critique cela évoque-t-il ?

### 3.3 Rétablir

Réécrivez HR0 = 50 et HR1 = 50 pour revenir au point nominal.

**Q5.** L'attaquant a-t-il eu besoin de « pirater » quoi que ce soit, ou a-t-il
simplement **utilisé le protocole comme prévu** ? Quelle est la différence, ici,
entre une commande légitime et une commande malveillante ?

---

## Phase 4 — Analyse & remédiation

**Q6 — Modèle Purdue.** À quel(s) niveau(x) du modèle Purdue se situent le PLC et
l'IHM ? Où l'attaquant a-t-il dû arriver pour mener l'attaque ?

**Q7 — IEC 62443.** Citez deux mesures qui auraient limité l'attaque
(pensez : segmentation en zones & conduits, filtrage/diode de données,
passerelle Modbus authentifiée, détection d'anomalies, principe de moindre privilège).
Pourquoi ne peut-on pas simplement « mettre un mot de passe sur Modbus » ?

**Q8 — Détection.** Quel signal aurait pu déclencher une alerte dans un SOC OT
(écriture inhabituelle sur HR0/HR1, source non autorisée, variation trop rapide
d'une consigne) ?

---

## Correspondances (pour le rapport)

| Étape TP | MITRE ATT&CK for ICS | Note |
|----------|----------------------|------|
| Phase 1 | T0846 – Remote System Discovery | découverte du service |
| Phase 2 | T0861 – Point & Tag Identification | cartographie des registres |
| Phase 3 | T0855 – Unauthorized Command Message | écriture non autorisée |
| Phase 3 | T0836 – Modify Parameter | modification de consigne |
| Effet | T0831 – Manipulation of Control | impact sur le procédé |

**IEC 62443 :** l'attaque exploite l'absence de contrôle d'accès au niveau
protocole ; la remédiation relève de la définition de **zones et conduits**
(IEC 62443-3-2) et de l'atteinte d'un **niveau de sécurité (SL)** cible.

---

## Pour aller plus loin

- **Falsification de mesure :** et si l'attaquant réécrivait HR2 (niveau) pour
  *mentir* à l'IHM pendant qu'il agit ? (piste : c'est le principe de Stuxnet)
- **Rejeu / déni de service :** saturer le PLC de requêtes d'écriture.
- **Défense :** placer une passerelle qui n'autorise HR0/HR1 en écriture que depuis
  l'IP de l'IHM, et journaliser toute écriture.
