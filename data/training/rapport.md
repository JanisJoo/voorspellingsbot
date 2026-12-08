# Training: trainen op 2223, 2324, testen op 2425, 2526

## 1. Model

Beste instelling op de trainingsseizoenen: 50% doelpunten en 50% schoten op doel, halfwaardetijd 480 dagen, krimp 6. Ter vergelijking staat de log-loss van de markt (vooraf) ernaast: zolang het model daar boven zit, weet de markt meer.

| Aandeel doelpunten | Halfwaardetijd (dagen) | Krimp | Wedstrijden | Log-loss model | Log-loss markt |
|---|---|---|---|---|---|
| 1.0 | 120 | 6 | 13813 | 1.0200 | 0.9959 |
| 1.0 | 120 | 12 | 13813 | 1.0212 | 0.9959 |
| 1.0 | 120 | 24 | 13813 | 1.0284 | 0.9959 |
| 1.0 | 240 | 6 | 13813 | 1.0186 | 0.9959 |
| 1.0 | 240 | 12 | 13813 | 1.0185 | 0.9959 |
| 1.0 | 240 | 24 | 13813 | 1.0236 | 0.9959 |
| 1.0 | 480 | 6 | 13813 | 1.0187 | 0.9959 |
| 1.0 | 480 | 12 | 13813 | 1.0180 | 0.9959 |
| 1.0 | 480 | 24 | 13813 | 1.0218 | 0.9959 |
| 1.0 | nooit | 6 | 13813 | 1.0196 | 0.9959 |
| 1.0 | nooit | 12 | 13813 | 1.0182 | 0.9959 |
| 1.0 | nooit | 24 | 13813 | 1.0207 | 0.9959 |
| 0.5 | 120 | 6 | 13813 | 1.0153 | 0.9959 |
| 0.5 | 120 | 12 | 13813 | 1.0202 | 0.9959 |
| 0.5 | 120 | 24 | 13813 | 1.0296 | 0.9959 |
| 0.5 | 240 | 6 | 13813 | 1.0139 | 0.9959 |
| 0.5 | 240 | 12 | 13813 | 1.0172 | 0.9959 |
| 0.5 | 240 | 24 | 13813 | 1.0247 | 0.9959 |
| 0.5 | 480 | 6 | 13813 | 1.0138 | 0.9959 |
| 0.5 | 480 | 12 | 13813 | 1.0163 | 0.9959 |
| 0.5 | 480 | 24 | 13813 | 1.0226 | 0.9959 |
| 0.5 | nooit | 6 | 13813 | 1.0142 | 0.9959 |
| 0.5 | nooit | 12 | 13813 | 1.0160 | 0.9959 |
| 0.5 | nooit | 24 | 13813 | 1.0211 | 0.9959 |
| 0.0 | 120 | 6 | 13813 | 1.0198 | 0.9959 |
| 0.0 | 120 | 12 | 13813 | 1.0251 | 0.9959 |
| 0.0 | 120 | 24 | 13813 | 1.0343 | 0.9959 |
| 0.0 | 240 | 6 | 13813 | 1.0184 | 0.9959 |
| 0.0 | 240 | 12 | 13813 | 1.0223 | 0.9959 |
| 0.0 | 240 | 24 | 13813 | 1.0297 | 0.9959 |
| 0.0 | 480 | 6 | 13813 | 1.0182 | 0.9959 |
| 0.0 | 480 | 12 | 13813 | 1.0213 | 0.9959 |
| 0.0 | 480 | 24 | 13813 | 1.0277 | 0.9959 |
| 0.0 | nooit | 6 | 13813 | 1.0185 | 0.9959 |
| 0.0 | nooit | 12 | 13813 | 1.0209 | 0.9959 |
| 0.0 | nooit | 24 | 13813 | 1.0262 | 0.9959 |

## 2. Gewicht van het model per competitie

Algemeen beste gewicht op de trainingsseizoenen: 0.00. Per competitie gekozen op de trainingsseizoenen (naar het algemene gewicht getrokken) en daarna getoetst op de testseizoenen. Verbetering = hoeveel dichter de mengkans bij de eerlijke slotkoers (en bij de uitslag) ligt dan de marktkans vooraf, in duizendsten log-loss. Positief = het model voegt iets toe.

| Divisie | Train | Test | Gewicht | Test: dichter bij slotkoers | Test: dichter bij uitslag | B actief |
|---|---|---|---|---|---|---|
| B1 | 572 | 614 | 0.00 | +0.00 | +0.00 | nee |
| D1 | 563 | 603 | 0.00 | +0.00 | +0.00 | nee |
| D2 | 556 | 597 | 0.05 | -0.05 | -0.18 | nee |
| E0 | 711 | 754 | 0.00 | +0.00 | +0.00 | nee |
| E1 | 1045 | 1089 | 0.00 | +0.00 | +0.00 | nee |
| E2 | 1039 | 1070 | 0.00 | +0.00 | +0.00 | nee |
| E3 | 1040 | 1074 | 0.00 | +0.00 | +0.00 | nee |
| EC | 1040 | 1068 | 0.00 | +0.00 | +0.00 | nee |
| F1 | 631 | 606 | 0.00 | +0.00 | +0.00 | nee |
| F2 | 703 | 587 | 0.00 | +0.00 | +0.00 | nee |
| G1 | 434 | 463 | 0.00 | +0.00 | +0.00 | nee |
| I1 | 711 | 748 | 0.05 | -0.09 | -0.47 | nee |
| I2 | 701 | 729 | 0.00 | +0.00 | +0.00 | nee |
| N1 | 562 | 603 | 0.00 | +0.00 | +0.00 | nee |
| P1 | 563 | 601 | 0.00 | +0.00 | +0.00 | nee |
| SC0 | 413 | 453 | 0.00 | +0.00 | +0.00 | nee |
| SC1 | 313 | 349 | 0.00 | +0.00 | +0.00 | nee |
| SP1 | 711 | 751 | 0.00 | +0.00 | +0.00 | nee |
| SP2 | 862 | 900 | 0.10 | -0.08 | -1.43 | nee |
| T1 | 643 | 634 | 0.00 | +0.00 | +0.00 | nee |

## 3. Drempels

Gekozen op de trainingsseizoenen (meeste CLV in totaal, minstens 60 bets), daarna één keer gemeten op de testseizoenen. Inzet tegen bet365. CLV is de hoofdmaat; ROI is over zo weinig bets nog grotendeels geluk.

| Strategie | Instelling | Set | Bets | Gem. CLV | 95%-marge CLV | ROI | 95%-marge ROI |
|---|---|---|---|---|---|---|---|
| B (geleerd) | te weinig bets | | | | | | |
| B (huidig: 15% overal) | EV ≥ 4%, afwijking ≤ 10% | train | 817 | -0.6% | ±1.0% | -7.2% | ±15.1% |
| B (huidig: 15% overal) | EV ≥ 4%, afwijking ≤ 10% | TEST | 650 | -2.8% | ±1.1% | -6.1% | ±19.2% |
| A (geleerd) | EV ≥ 2% | train | 890 | +1.2% | ±0.8% | -1.5% | ±13.7% |
| A (geleerd) | EV ≥ 2% | TEST | 676 | -0.9% | ±1.0% | -1.1% | ±17.9% |
| A (huidig) | EV ≥ 3% | train | 594 | +1.4% | ±1.1% | -5.4% | ±17.3% |
| A (huidig) | EV ≥ 3% | TEST | 493 | -1.2% | ±1.3% | +4.5% | ±22.9% |

## 4. A per competitie

Waar haalt A (tegen bet365) op beide sets een positieve CLV (minstens 15 bets per set)? Let op: per competitie zijn het weinig bets, dus dit is een aanwijzing, geen bewijs.

| Divisie | Train bets | Train CLV | Test bets | Test CLV | Beide positief |
|---|---|---|---|---|---|
| B1 | 25 | -4.1% | 18 | -2.2% |  |
| D1 | 37 | +1.2% | 12 | +2.6% |  |
| D2 | 33 | +0.9% | 7 | -0.2% |  |
| E0 | 38 | +0.5% | 16 | -3.0% |  |
| E1 | 38 | +1.6% | 39 | +2.8% | ja |
| E2 | 54 | +2.5% | 37 | +0.8% | ja |
| E3 | 84 | +1.1% | 31 | +0.4% | ja |
| EC | 89 | +1.1% | 71 | -2.4% |  |
| F1 | 27 | +0.5% | 19 | +0.5% | ja |
| F2 | 39 | +3.2% | 19 | -1.1% |  |
| G1 | 77 | +3.4% | 67 | -4.0% |  |
| I1 | 19 | +3.2% | 35 | +5.7% | ja |
| I2 | 40 | +2.7% | 47 | +1.2% | ja |
| N1 | 88 | -2.5% | 62 | +1.2% |  |
| P1 | 21 | -0.6% | 38 | -7.3% |  |
| SC0 | 47 | +1.1% | 38 | -5.2% |  |
| SC1 | 9 | +5.3% | 16 | +3.9% |  |
| SP1 | 25 | -1.2% | 33 | +1.8% |  |
| SP2 | 76 | +2.1% | 40 | -0.8% |  |
| T1 | 24 | +3.5% | 31 | -6.5% |  |

Per bron van de eerlijke kans:

- Test, eerlijke kans uit PS: 560 bets, gem. CLV -0.5%
- Test, eerlijke kans uit BFE: 85 bets, gem. CLV -5.5%
- Test, eerlijke kans uit Avg: 31 bets, gem. CLV +4.1%

## Conclusie

- Model: 50% doelpunten / 50% schoten op doel, halfwaardetijd 480 dagen, krimp 6.
- B actief in 0 van 20 divisies: geen.
- Op de testseizoenen: B 0 bets, gem. CLV ; A 676 bets, gem. CLV -0.9%.
- De bot gebruikt deze instellingen pas als ze in de repo staan (data/training/aanbevolen.json).
