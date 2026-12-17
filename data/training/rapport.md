# Training: trainen op 1920, 2021, 2122, 2223, testen op 2324, 2425, 2526

## 1. Model

Beste instelling op de trainingsseizoenen: 50% doelpunten en 50% schoten op doel, halfwaardetijd 240 dagen, krimp 6. Ter vergelijking staat de log-loss van de markt (vooraf) ernaast: zolang het model daar boven zit, weet de markt meer.

| Aandeel doelpunten | Halfwaardetijd (dagen) | Krimp | Wedstrijden | Log-loss model | Log-loss markt |
|---|---|---|---|---|---|
| 1.0 | 120 | 6 | 27616 | 1.0254 | 1.0038 |
| 1.0 | 120 | 12 | 27616 | 1.0263 | 1.0038 |
| 1.0 | 120 | 24 | 27616 | 1.0326 | 1.0038 |
| 1.0 | 240 | 6 | 27616 | 1.0240 | 1.0038 |
| 1.0 | 240 | 12 | 27616 | 1.0239 | 1.0038 |
| 1.0 | 240 | 24 | 27616 | 1.0277 | 1.0038 |
| 1.0 | 480 | 6 | 27616 | 1.0252 | 1.0038 |
| 1.0 | 480 | 12 | 27616 | 1.0244 | 1.0038 |
| 1.0 | 480 | 24 | 27616 | 1.0266 | 1.0038 |
| 1.0 | nooit | 6 | 27616 | 1.0287 | 1.0038 |
| 1.0 | nooit | 12 | 27616 | 1.0272 | 1.0038 |
| 1.0 | nooit | 24 | 27616 | 1.0280 | 1.0038 |
| 0.5 | 120 | 6 | 27616 | 1.0215 | 1.0038 |
| 0.5 | 120 | 12 | 27616 | 1.0258 | 1.0038 |
| 0.5 | 120 | 24 | 27616 | 1.0343 | 1.0038 |
| 0.5 | 240 | 6 | 27616 | 1.0209 | 1.0038 |
| 0.5 | 240 | 12 | 27616 | 1.0234 | 1.0038 |
| 0.5 | 240 | 24 | 27616 | 1.0293 | 1.0038 |
| 0.5 | 480 | 6 | 27616 | 1.0220 | 1.0038 |
| 0.5 | 480 | 12 | 27616 | 1.0236 | 1.0038 |
| 0.5 | 480 | 24 | 27616 | 1.0279 | 1.0038 |
| 0.5 | nooit | 6 | 27616 | 1.0248 | 1.0038 |
| 0.5 | nooit | 12 | 27616 | 1.0256 | 1.0038 |
| 0.5 | nooit | 24 | 27616 | 1.0284 | 1.0038 |
| 0.0 | 120 | 6 | 27616 | 1.0262 | 1.0038 |
| 0.0 | 120 | 12 | 27616 | 1.0309 | 1.0038 |
| 0.0 | 120 | 24 | 27616 | 1.0393 | 1.0038 |
| 0.0 | 240 | 6 | 27616 | 1.0255 | 1.0038 |
| 0.0 | 240 | 12 | 27616 | 1.0286 | 1.0038 |
| 0.0 | 240 | 24 | 27616 | 1.0347 | 1.0038 |
| 0.0 | 480 | 6 | 27616 | 1.0264 | 1.0038 |
| 0.0 | 480 | 12 | 27616 | 1.0286 | 1.0038 |
| 0.0 | 480 | 24 | 27616 | 1.0332 | 1.0038 |
| 0.0 | nooit | 6 | 27616 | 1.0288 | 1.0038 |
| 0.0 | nooit | 12 | 27616 | 1.0301 | 1.0038 |
| 0.0 | nooit | 24 | 27616 | 1.0333 | 1.0038 |

## 2. Gewicht van het model per competitie

Algemeen beste gewicht op de trainingsseizoenen: 0.05. Per competitie gekozen op de trainingsseizoenen (naar het algemene gewicht getrokken) en daarna getoetst op de testseizoenen. Verbetering = hoeveel dichter de mengkans bij de eerlijke slotkoers (en bij de uitslag) ligt dan de marktkans vooraf, in duizendsten log-loss. Positief = het model voegt iets toe.

B gaat alleen aan als het op de testseizoenen ook dichter bij de slotkoers komt én de B-bets daar een positieve CLV halen (minstens 30 bets).

| Divisie | Train | Test | Gewicht | Test: dichter bij slotkoers | Test: dichter bij uitslag | B-bets test | B-CLV test | B actief |
|---|---|---|---|---|---|---|---|---|
| B1 | 1093 | 926 | 0.05 | +0.02 | -0.13 | 31 | -2.2% | nee |
| D1 | 1170 | 903 | 0.00 | +0.00 | +0.00 | 0 |  | nee |
| D2 | 1154 | 903 | 0.00 | +0.00 | +0.00 | 0 |  | nee |
| E0 | 1466 | 1131 | 0.00 | +0.00 | +0.00 | 0 |  | nee |
| E1 | 2136 | 1636 | 0.00 | +0.00 | +0.00 | 0 |  | nee |
| E2 | 1969 | 1618 | 0.00 | +0.00 | +0.00 | 0 |  | nee |
| E3 | 2007 | 1630 | 0.00 | +0.00 | +0.00 | 0 |  | nee |
| EC | 1905 | 1613 | 0.05 | -0.01 | +0.15 | 137 | -0.6% | nee |
| F1 | 1363 | 912 | 0.00 | +0.00 | +0.00 | 0 |  | nee |
| F2 | 1345 | 969 | 0.00 | +0.00 | +0.00 | 0 |  | nee |
| G1 | 906 | 700 | 0.05 | +0.02 | -0.06 | 141 | -0.1% | nee |
| I1 | 1456 | 1131 | 0.00 | +0.00 | +0.00 | 0 |  | nee |
| I2 | 1424 | 1112 | 0.05 | -0.06 | -0.90 | 54 | +2.8% | nee |
| N1 | 1093 | 909 | 0.05 | -0.03 | -0.37 | 126 | -2.2% | nee |
| P1 | 1165 | 909 | 0.00 | +0.00 | +0.00 | 0 |  | nee |
| SC0 | 815 | 681 | 0.00 | +0.00 | +0.00 | 0 |  | nee |
| SC1 | 575 | 526 | 0.00 | +0.00 | +0.00 | 0 |  | nee |
| SP1 | 1463 | 1134 | 0.00 | +0.00 | +0.00 | 0 |  | nee |
| SP2 | 1756 | 1371 | 0.10 | -0.04 | -0.93 | 99 | +1.4% | nee |
| T1 | 1355 | 1014 | 0.05 | -0.03 | -1.03 | 57 | -4.0% | nee |

## 3. Drempels

Gekozen op de trainingsseizoenen (meeste CLV in totaal, minstens 60 bets), daarna één keer gemeten op de testseizoenen. Inzet tegen bet365. CLV is de hoofdmaat; ROI is over zo weinig bets nog grotendeels geluk.

| Strategie | Instelling | Set | Bets | Gem. CLV | 95%-marge CLV | ROI | 95%-marge ROI |
|---|---|---|---|---|---|---|---|
| B (gewichten uit train) | EV ≥ 2%, afwijking ≤ 15% | train | 1118 | +1.8% | ±0.8% | -1.9% | ±12.1% |
| B (gewichten uit train) | EV ≥ 2%, afwijking ≤ 15% | TEST | 645 | -0.6% | ±1.1% | +7.0% | ±17.8% |
| B (huidig: 15% overal) | EV ≥ 4%, afwijking ≤ 10% | train | 1850 | -0.1% | ±0.6% | -5.1% | ±10.5% |
| B (huidig: 15% overal) | EV ≥ 4%, afwijking ≤ 10% | TEST | 1191 | -1.8% | ±0.8% | -8.5% | ±13.6% |
| A (geleerd) | EV ≥ 2% | train | 2194 | +2.1% | ±0.5% | +0.7% | ±9.0% |
| A (geleerd) | EV ≥ 2% | TEST | 1188 | -0.2% | ±0.7% | -3.3% | ±12.6% |
| A (huidig) | EV ≥ 3% | train | 1503 | +2.5% | ±0.6% | +5.9% | ±11.4% |
| A (huidig) | EV ≥ 3% | TEST | 839 | -0.3% | ±0.9% | -1.9% | ±16.2% |

## 4. A per competitie

Waar haalt A (tegen bet365) op beide sets een positieve CLV (minstens 15 bets per set)? Let op: per competitie zijn het weinig bets, dus dit is een aanwijzing, geen bewijs.

| Divisie | Train bets | Train CLV | Test bets | Test CLV | Beide positief |
|---|---|---|---|---|---|
| B1 | 123 | -0.5% | 31 | -3.4% |  |
| D1 | 96 | +3.1% | 30 | +0.0% | ja |
| D2 | 93 | +2.4% | 24 | +1.0% | ja |
| E0 | 70 | +6.6% | 38 | -3.1% |  |
| E1 | 49 | +3.0% | 67 | +2.3% | ja |
| E2 | 168 | +2.2% | 67 | +0.7% | ja |
| E3 | 194 | +2.5% | 76 | +0.3% | ja |
| EC | 223 | +2.4% | 126 | -1.3% |  |
| F1 | 85 | +2.1% | 33 | +1.6% | ja |
| F2 | 133 | +1.7% | 31 | -0.1% |  |
| G1 | 184 | +2.8% | 114 | +0.0% | ja |
| I1 | 46 | +0.1% | 47 | +4.4% | ja |
| I2 | 90 | +1.1% | 66 | +2.1% | ja |
| N1 | 149 | +2.0% | 111 | -1.4% |  |
| P1 | 82 | +2.3% | 53 | -5.3% |  |
| SC0 | 62 | -2.5% | 66 | -2.2% |  |
| SC1 | 31 | +3.6% | 23 | +5.2% | ja |
| SP1 | 59 | -1.0% | 50 | +0.9% |  |
| SP2 | 157 | +1.4% | 87 | +1.3% | ja |
| T1 | 100 | +4.9% | 48 | -3.5% |  |

Per niveau:

| Set | Niveau | Bets | Gem. CLV | 95%-marge |
|---|---|---|---|---|
| train | hoogste divisies | 1056 | +2.0% | ±0.8% |
| train | lagere divisies | 1138 | +2.1% | ±0.6% |
| TEST | hoogste divisies | 621 | -1.1% | ±1.2% |
| TEST | lagere divisies | 567 | +0.8% | ±0.8% |

Per seizoen (trend):

| Seizoen | Bets | Gem. CLV |
|---|---|---|
| 2019-20 | 634 | +3.3% |
| 2020-21 | 573 | +2.0% |
| 2021-22 | 545 | +1.0% |
| 2022-23 | 442 | +1.7% |
| 2023-24 | 503 | +0.9% |
| 2024-25 | 452 | -0.6% |
| 2025-26 | 233 | -1.6% |

Per bron van de eerlijke kans:

- Test, eerlijke kans uit PS: 1072 bets, gem. CLV +0.1%
- Test, eerlijke kans uit BFE: 85 bets, gem. CLV -5.5%
- Test, eerlijke kans uit Avg: 31 bets, gem. CLV +4.1%

## Conclusie

- Model: 50% doelpunten / 50% schoten op doel, halfwaardetijd 240 dagen, krimp 6.
- B actief in 0 van 20 divisies: geen.
- Op de testseizoenen: B 0 bets, gem. CLV ; A 1188 bets, gem. CLV -0.2%.
- De bot gebruikt deze instellingen pas als ze in de repo staan (data/training/aanbevolen.json).
