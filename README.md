# Voorspellingsbot: odds-pipeline (fase 2)

Papieren experiment: er wordt nergens met echt geld gewed. Deze repo haalt elke dag odds op,
rekent strategie A (prijsjager) en B (model) uit met code, en legt slotkoersen vast. De
dagelijkse Claude-run leest de bestanden in `data/` en doet de rest (C, E, M, controle, logboek, tips).

## Wat er elke dag gebeurt (GitHub Action `Odds dagelijks`, 16:41 Nederlandse tijd)

1. `fetch_football_data.py`: uitslagen en slotkoersen van football-data.co.uk (gratis).
2. `fetch_odds.py`: momentopname van de odds bij Pinnacle (elke dag) en de Nederlandse sites
   TOTO, BetCity en Unibet NL (alleen dinsdag en vrijdag, om binnen het gratis quotum te blijven).
3. `compute.py`: eerlijke kans (Pinnacle, marge eruit), beste Nederlandse odd, EV voor A, B, F
   en I, een ondergrens per keuze, en voor elke wedstrijd de eigen modelkans naast de marktkans.
4. `score_predictions.py`: rekent de voorspellingen van afgelopen wedstrijden af (Brier-score)
   en schrijft `brier.md`: waar voorspelt het model beter dan de markt?
5. `closing.py`: slotkoers (laatste Pinnacle-odd voor de aftrap) van afgelopen wedstrijden.
   Kost geen quotum.
6. `timing.py`: vergelijkt elke bewaarde Nederlandse odd met de slotkoers en leert per
   competitie op welk moment (hoe lang vooraf, welke weekdag) de odds het hoogst staan.

## Strategieën in de code

- **A · Prijsjager (v2.0):** beste Nederlandse odd tegen de eerlijke Pinnacle-kans, maar alleen op
  odds onder 3,00 en met de favoriet-longshot-correctie (`config.FLB_CORRECTIE`, uit `scripts/lab.py`):
  favorieten krijgen er tot 3 procentpunt kans bij, longshots gaan omlaag. Inzet bij EV ≥ 2% na correctie.
- **L · Longshot-schaduw (v2.0):** de oude A-regel (EV ≥ 3% zonder correctie) op odds vanaf 3,00.
  Alleen om te meten wat we laten liggen; komt nooit in de tips.
- **S · Surebets (v2.0):** de beste odds van verschillende Nederlandse sites samen onder 100%
  (`data/surebets.csv`, met inzetverdeling en hoe ver de hoogste odd boven eerlijk ligt: een grote
  afwijking wijst op een prijsfout die de site waarschijnlijk schrapt).
- **B · Model:** Poisson op doelpunten (dit + vorig seizoen), 15% model / 85% markt, geen bet bij
  meer dan 10 procentpunt afwijking, EV ≥ 4%.
- **F · Odds-beweging:** Pinnacle-kans minstens 2 procentpunt gestegen sinds de vorige
  momentopname, terwijl de Nederlandse odd nog minstens 2% EV geeft (de site loopt achter).

- **I · Inconsistentie (v1.7):** dubbele kans en draw no bet van de Nederlandse sites tegen de
  eerlijke kans uit de Pinnacle-1X2, EV ≥ 3%. De kolom `eigen_1x2_eerlijke_odd` laat zien wat
  de site volgens zijn eigen 1X2 zou moeten geven: ligt de odd daarboven, dan spreekt de site
  zichzelf tegen. De marktids zoekt `discover.py` op (`markets_map.json`).

Elke keuze krijgt een **ondergrens**: de laagste odd waarbij hij nog 2% EV heeft. En een kolom
**signalen** (MOV = odds-beweging, INC = inconsistentie), zodat het dashboard per idee kan meten
of het werkt.

## Schaduwmeting

`python scripts/schaduw.py` (draait elke dag in de Action) telt elke kandidaat van A, L, F en I als
papieren bet: één keer per wedstrijd en strategie, tegen de beste Nederlandse odd op dat moment.
Na de wedstrijd komt de eerlijke Pinnacle-slotkoers erbij. `data/schaduw.md` geeft per strategie
het aantal metingen, de (gecorrigeerde) CLV, de 95%-marge en het oordeel volgens de stop- en
doorregels van het winstplan. Zo is er na een paar weken genoeg meting, ook als de dagelijkse run
maar weinig bets in het logboek zet.

## Marktfouten-lab

`python scripts/lab.py` toetst 18 vooraf vastgelegde hypotheses over fouten in de markt (train
2019-23, test 2023-26) en meet hoe goed de slotkoers klopt per kansklasse. Uitkomst in
`data/lab/rapport.md`. De kalibratie daaruit is de correctietabel van strategie A.

## Backtest

Actions > `Backtest` > Run workflow. Downloadt oude seizoenen van football-data en test A
(Max en alleen bet365), B en de controlegroep zonder in de toekomst te kijken. Sinds v1.7 ook
de kunstgras-test: blind op de thuisploeg op kunstgras tegenover gras (seizoenen in
`config.KUNSTGRAS`; vanaf 2025-26 ligt er geen kunstgras meer in de Eredivisie). Uitkomst:
`data/backtest/samenvatting.md` (ROI met 95%-marge, gemiddelde CLV) en `per_competitie.csv`.

## Uitvoer in `data/`

| Bestand | Inhoud |
| --- | --- |
| `candidates.csv` | Keuzes die A of B volgens de regels spelen, plus odds die eerst gecontroleerd moeten worden |
| `markets.csv` | Alle wedstrijden en markten met eerlijke kans, beste NL-odd en EV |
| `closing.csv` | Slotkoersen voor de CLV |
| `surebets.csv` | Surebets tussen Nederlandse sites (strategie S) |
| `schaduw.md`, `schaduw.csv`, `schaduw_open.csv` | Schaduwmeting van alle kandidaten tegen de slotkoers |
| `predictions.csv` | Eigen modelkans en eerlijke marktkans voor elke komende wedstrijd |
| `predictions_log.csv`, `brier.md` | Alle voorspellingen met uitslag en Brier-score, per competitie |
| `odds_history.csv`, `timing_points.csv`, `timing.csv`, `timing.md` | Timing-analyse |
| `summary.md` | Kort overzicht om zelf te lezen |
| `quota.json` | Hoeveel OddsPapi-requests deze maand al gebruikt zijn |

## Eenmalig instellen

1. Maak een gratis account op oddspapi.io en kopieer je API-key.
2. Repo > Settings > Secrets and variables > Actions > New repository secret:
   naam `ODDSPAPI_KEY`, waarde je key.
3. Repo > Actions > `Competities opzoeken` > Run workflow. Controleer daarna
   `data/tournaments.json`: staan je competities erin, en wat staat er onder `niet_gevonden`?
4. Repo > Actions > `Odds dagelijks` > Run workflow voor een eerste test.

## Quotum

Gratis plan: 250 requests per maand. Eén request geeft alle wedstrijden van maximaal
5 competities bij één site. Met 17 competities (4 groepen) kost Pinnacle 4 requests per dag
(ongeveer 120 per maand) en de 3 Nederlandse sites samen 12 requests per dinsdag en vrijdag
(ongeveer 105 per maand). `oddspapi.py` stopt bij 235 requests.

## Bekende beperkingen

- De marktid voor over/onder 2,5 is herkend op de uitkomstnaam (`2.5/over`). Slotkoersen
  voor over/onder komen niet uit OddsPapi, maar uit football-data (kolommen `AvgC>2.5`).
- Model B koppelt teamnamen tussen OddsPapi en football-data met fuzzy matching. Teams die
  niet gekoppeld kunnen worden, krijgen geen B-kans.
- Strategie E (darts) en C blijven bij de Claude-run: die vragen om lezen, niet om rekenen.
