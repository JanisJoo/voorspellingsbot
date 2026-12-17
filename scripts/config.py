"""Instellingen voor de odds-pipeline van de voorspellingsbot."""

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"

ODDSPAPI_BASE = "https://api.oddspapi.io/v4"
ODDSPAPI_KEY = os.environ.get("ODDSPAPI_KEY", "")

# Gratis plan: 250 requests per maand. We stoppen ruim daarvoor.
MONTHLY_REQUEST_BUDGET = 235

# Scherpe meetlat (Pinnacle op self-serve plannen) en de Nederlandse sites.
SHARP_BOOK = "pinnacle+30"
NL_BOOKS = ["toto.nl", "betcity.nl", "unibet.nl"]
# Extra sites alleen als het budget het toelaat: elke site kost
# een request per groep van 5 competities per momentopname.
EXTRA_NL_BOOKS = ["bet365.nl", "jacks.nl"]
# Budget: Pinnacle elke dag (ca. 4 requests), de Nederlandse sites alleen op deze
# weekdagen (0 = maandag): dinsdag en vrijdag, voor midweek en weekend.
# Op de andere dagen haalt de bot de Nederlandse odds van bettingodds.com.
NL_BOOK_WEEKDAYS = [1, 4]

# Competities die we volgen: (categoryName, tournamentName) zoals OddsPapi ze noemt.
# discover.py zoekt de ids op en schrijft data/tournaments.json.
TARGET_TOURNAMENTS = [
    ("International Clubs", "UEFA Champions League"),
    ("England", "Premier League"),
    ("England", "Championship"),
    ("England", "League One"),
    ("Spain", "LaLiga"),
    ("Italy", "Serie A"),
    ("Germany", "Bundesliga"),
    ("Germany", "2. Bundesliga"),
    ("France", "Ligue 1"),
    ("Netherlands", "Eredivisie"),
    ("Netherlands", "Eerste Divisie"),
    ("Portugal", "Liga Portugal"),
    ("Belgium", "Pro League"),
    ("Scotland", "Premiership"),
    ("Turkey", "Super Lig"),
]
# Welke football-data-divisie hoort bij welke competitie (voor model B en slotkoersen).
FD_DIVISION_OF = {
    "Premier League": "E0", "Championship": "E1", "League One": "E2",
    "LaLiga": "SP1", "Serie A": "I1", "Bundesliga": "D1", "2. Bundesliga": "D2",
    "Ligue 1": "F1", "Eredivisie": "N1", "Liga Portugal": "P1", "Pro League": "B1",
    "Premiership": "SC0", "Super Lig": "T1",
}

# Darts: alle PDC-toernooien met komende partijen worden automatisch meegenomen.
DARTS_NAME_HINTS = ["PDC", "World Championship", "Premier League"]
MAX_DARTS_TOURNAMENTS = 2

# Marktids (uit de OddsPapi-quickstart): 101 = 1X2, uitkomsten 101/102/103.
MARKET_1X2 = "101"
OUTCOMES_1X2 = {"101": "1", "102": "X", "103": "2"}

# football-data.co.uk: competities voor model B en voor slotkoersen.
FD_SEASON = "2627"
FD_PREV_SEASON = "2526"
FD_DIVISIONS = ["E0", "E1", "E2", "E3", "EC", "SC0", "SC1", "D1", "D2", "I1", "I2",
                "SP1", "SP2", "F1", "F2", "N1", "B1", "P1", "T1", "G1"]

# Drempels per strategie (zie het plan). Sinds v2.0 (winstplan) rekent A met de gecorrigeerde kans
# (FLB_CORRECTIE hieronder) en alleen onder A_MAX_ODDS; de oude regel op hogere odds heet nu L.
EV_A = 0.02
EV_B = 0.04
B_MODEL_WEIGHT = 0.15
B_MAX_GAP = 0.10
ODDS_SANITY_MAX_DEV = 0.15   # max afwijking beste NL-odd t.o.v. eerlijke odd

# Strategie F (odds-beweging): Pinnacle-kans minstens 2 procentpunt gestegen sinds de
# vorige momentopname, en de beste NL-odd geeft dan nog minstens 2% EV.
F_MIN_MOVE = 0.02
EV_F = 0.02

# Strategie I (inconsistentie, v1.7): afgeleide markten van Nederlandse sites (dubbele kans,
# draw no bet) tegen de eerlijke kans uit de Pinnacle-1X2. Sites prijzen die markten soms
# los van hun eigen 1X2, waardoor ze goedkoper zijn dan ze zouden moeten zijn.
EV_I = 0.03

# Ondergrens per tip (v1.7): de laagste odd waarbij de tip nog minstens 2% EV heeft.
ONDERGRENS_EV = 0.02

# Kunstgras (v1.7), alleen voor de backtest: thuisclubs op kunstgras per (seizoen, divisie).
# Sinds 2025-26 speelt de hele Eredivisie op natuur- of hybridegras; kunstgras zit nu vooral
# in de Keuken Kampioen Divisie (geen football-data-bestand) en bij een paar Schotse clubs.
# De backtest meet dus of het thuisvoordeel op kunstgras vroeger groter was dan de markt dacht.
# Bronnen: FCUpdate okt 2022 (2022-23), NOS en Voetbalprimeur (2023-24, 2024-25).
# Aanvullen mag: namen zoals football-data ze schrijft.
KUNSTGRAS = {
    ("2223", "N1"): ["Cambuur", "Emmen", "Volendam", "Excelsior"],
    ("2324", "N1"): ["Heracles", "Volendam", "Excelsior"],
    ("2425", "N1"): ["Heracles"],
}

# ---------- v2.0: winstplan ----------
# Favoriet-longshot-correctie: werkelijke kans min eerlijke slotkans, per klasse van de eerlijke kans
# (ondergrens van de klasse, correctie). Gemeten op 50.034 wedstrijden in 20 competities,
# 2019-20 t/m 2025-26 (scripts/lab.py, data/lab/kalibratie.csv). Alleen voor 1X2-uitkomsten.
FLB_CORRECTIE = [(0.0, -0.0180), (0.1, -0.0065), (0.2, -0.0046), (0.3, 0.0007), (0.4, 0.0067),
                 (0.5, 0.0020), (0.6, 0.0281), (0.7, 0.0312), (0.8, 0.0207)]
A_MAX_ODDS = 3.0        # A alleen op odds onder deze grens
MAX_ODDS_OVERIG = 5.0   # F en I (en in de Claude-run ook C en E): geen bets op of boven deze odd
EV_L = 0.03             # L (schaduw, nooit in de tips): de oude A-regel op odds vanaf A_MAX_ODDS
