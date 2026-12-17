# Marktfouten-lab: train 1920, 2021, 2122, 2223, test 2324, 2425, 2526

28988 wedstrijden om te trainen, 22046 om te testen.

## 1. Klopt de slotkoers? (favoriet-longshot-effect)

Per klasse van de eerlijke slotkans (alle uitkomsten, alle wedstrijden, alle seizoenen): hoe vaak het echt gebeurde. Een negatief verschil betekent dat de markt die uitkomsten overschat.

| Eerlijke slotkans | Uitkomsten | Gemiddelde slotkans | Werkelijk | Verschil | z |
|---|---|---|---|---|---|
| 0%-10% | 3369 | 7.3% | 5.5% | -1.8% | -4.0 |
| 10%-20% | 17163 | 15.9% | 15.3% | -0.6% | -2.3 |
| 20%-30% | 58700 | 26.0% | 25.5% | -0.5% | -2.5 |
| 30%-40% | 34006 | 33.9% | 34.0% | +0.1% | +0.3 |
| 40%-50% | 19033 | 44.6% | 45.3% | +0.7% | +1.9 |
| 50%-60% | 11170 | 54.5% | 54.7% | +0.2% | +0.4 |
| 60%-70% | 5582 | 64.5% | 67.3% | +2.8% | +4.4 |
| 70%-80% | 2841 | 74.4% | 77.5% | +3.1% | +3.8 |
| 80%-100% | 1124 | 84.1% | 86.2% | +2.1% | +1.9 |

## 2. Strategie A per oddsklasse

Inzet als de odd minstens 3% boven de eerlijke kans vooraf ligt. 'Max' = de hoogste odd in de markt (bovengrens voor prijsjagen), bet365 = één Nederlandse site. Wordt een positieve CLV ook winst?

| Prijs | Set | Odds | Bets | Gem. CLV | ROI | 95%-marge ROI |
|---|---|---|---|---|---|---|
| Max | train | 1-2 | 109 | +5.1% | +4.8% | ±16.4% |
| Max | train | 2-3 | 465 | +4.3% | +2.3% | ±11.2% |
| Max | train | 3-5 | 3678 | +2.8% | -0.3% | ±5.3% |
| Max | train | 5-10 | 1962 | +4.2% | +0.2% | ±10.6% |
| Max | train | 10-+ | 822 | +8.0% | +3.7% | ±26.9% |
| Max | test | 1-2 | 33 | +4.3% | -21.3% | ±30.1% |
| Max | test | 2-3 | 100 | +5.0% | +11.9% | ±23.7% |
| Max | test | 3-5 | 1491 | +3.2% | -0.7% | ±8.4% |
| Max | test | 5-10 | 1413 | +3.2% | -10.4% | ±12.1% |
| Max | test | 10-+ | 714 | +5.1% | -39.1% | ±20.7% |
| bet365 | train | 3-5 | 854 | +1.8% | +6.2% | ±11.2% |
| bet365 | train | 5-10 | 593 | +4.0% | +5.4% | ±19.5% |
| bet365 | train | 10-+ | 152 | +3.2% | +48.0% | ±68.6% |
| bet365 | test | 3-5 | 335 | +1.9% | -1.7% | ±17.9% |
| bet365 | test | 5-10 | 371 | +0.6% | +1.3% | ±24.3% |
| bet365 | test | 10-+ | 190 | +0.0% | -15.3% | ±48.3% |

## 3. Hypotheses

Vooraf vastgelegd. Residu = werkelijke kans min eerlijke slotkans: positief én z > 1,64 op beide sets betekent dat zelfs de slotkoers zich structureel vergist. Veelbelovend = residu en ROI tegen Max positief op beide sets; bewezen = daarnaast ROI tegen bet365 positief op de test.

| Code | Hypothese | Set | Bets | ROI bet365 | ROI Max | CLV bet365 | Residu | z | Oordeel |
|---|---|---|---|---|---|---|---|---|---|
| H01 | Zware thuisfavoriet (bet365 thuis < 1,40): op thuis | train | 1801 | -3.2% | +0.1% | -4.9% | +1.4% | +1.5 |  |
| H01 | Zware thuisfavoriet (bet365 thuis < 1,40): op thuis | test | 1558 | -0.4% | +1.9% | -4.6% | +3.4% | +3.2 | nee |
| H02 | Uitfavoriet (bet365 uit < 1,80): op uit | train | 2205 | -2.9% | +1.5% | -5.2% | +1.7% | +1.7 |  |
| H02 | Uitfavoriet (bet365 uit < 1,80): op uit | test | 1783 | -0.5% | +2.8% | -5.6% | +3.3% | +2.9 | veelbelovend |
| H03 | Evenwichtige wedstrijd (kans thuis en uit < 8 procentpunt uit elkaar): op gelijk | train | 5979 | -1.2% | +3.1% | -3.4% | +0.8% | +1.3 |  |
| H03 | Evenwichtige wedstrijd (kans thuis en uit < 8 procentpunt uit elkaar): op gelijk | test | 4257 | -2.3% | +1.8% | -4.3% | +0.6% | +0.8 | nee |
| H04 | Weinig doelpunten verwacht (kans onder 2,5 >= 55%): op gelijk | train | 9450 | +0.4% | +4.3% | -2.7% | +1.0% | +2.1 |  |
| H04 | Weinig doelpunten verwacht (kans onder 2,5 >= 55%): op gelijk | test | 5340 | -1.2% | +2.5% | -3.2% | +0.6% | +1.0 | train ja, test nee |
| H05 | Grote underdog (bet365 >= 6,0): op de underdog | train | 4793 | -16.9% | -7.3% | -7.3% | -1.3% | -2.8 |  |
| H05 | Grote underdog (bet365 >= 6,0): op de underdog | test | 3420 | -29.4% | -22.4% | -9.3% | -2.1% | -3.9 | nee |
| H06 | Promovendus in zijn eerste 6 wedstrijden: op de promovendus | train | 915 | -12.6% | -7.0% | -4.4% | -2.6% | -1.8 |  |
| H06 | Promovendus in zijn eerste 6 wedstrijden: op de promovendus | test | 983 | -17.9% | -13.9% | -4.9% | -2.3% | -1.6 | nee |
| H07 | Degradant (uit de hogere divisie) in zijn eerste 6 wedstrijden: op de degradant | train | 407 | -10.0% | -5.8% | -8.4% | +0.4% | +0.2 |  |
| H07 | Degradant (uit de hogere divisie) in zijn eerste 6 wedstrijden: op de degradant | test | 441 | -13.6% | -10.3% | -7.2% | -3.6% | -1.6 | nee |
| H08 | Tegen een top-4-ploeg van vorig seizoen, als underdog (odd >= 3,0): op de underdog | train | 4446 | -14.4% | -6.1% | -7.9% | -0.8% | -1.5 |  |
| H08 | Tegen een top-4-ploeg van vorig seizoen, als underdog (odd >= 3,0): op de underdog | test | 4242 | -22.1% | -15.6% | -8.4% | -1.7% | -3.1 | nee |
| H09 | Top-4-ploeg van vorig seizoen als favoriet (odd < 2,0): op de topper | train | 3856 | -2.6% | +1.6% | -5.3% | +2.0% | +2.7 |  |
| H09 | Top-4-ploeg van vorig seizoen als favoriet (odd < 2,0): op de topper | test | 3875 | -2.7% | +0.1% | -5.3% | +1.9% | +2.6 | veelbelovend |
| H10 | Laatste 5 wedstrijden: degradatiekandidaat (onderste 4) tegen een middenmoter: op de degradatiekandidaat | train | 634 | +4.3% | +10.1% | -6.7% | +2.7% | +1.5 |  |
| H10 | Laatste 5 wedstrijden: degradatiekandidaat (onderste 4) tegen een middenmoter: op de degradatiekandidaat | test | 441 | -7.4% | -3.1% | -5.6% | +1.2% | +0.5 | nee |
| H11 | Eerste 6 speelrondes van het seizoen: op onder 2,5 | train | 4508 | -5.0% | -1.0% | -5.5% | +0.4% | +0.5 |  |
| H11 | Eerste 6 speelrondes van het seizoen: op onder 2,5 | test | 3338 | -4.8% | -2.2% | -4.7% | -0.1% | -0.2 | nee |
| H12 | Laatste 5 speelrondes: op over 2,5 | train | 3899 | -1.7% | +2.3% | -4.1% | +1.6% | +2.0 |  |
| H12 | Laatste 5 speelrondes: op over 2,5 | test | 2878 | -1.6% | +0.4% | -3.9% | +1.3% | +1.4 | train ja, test nee |
| H13 | Na een nederlaag met 3 of meer doelpunten verschil: op die ploeg | train | 3940 | -10.1% | -5.2% | -7.4% | -0.7% | -1.0 |  |
| H13 | Na een nederlaag met 3 of meer doelpunten verschil: op die ploeg | test | 3108 | -12.9% | -8.5% | -8.1% | -1.0% | -1.3 | nee |
| H14 | Na 3 nederlagen op rij: op die ploeg | train | 3268 | -8.3% | -2.7% | -7.6% | +0.7% | +0.9 |  |
| H14 | Na 3 nederlagen op rij: op die ploeg | test | 2457 | -15.9% | -11.3% | -8.3% | -1.8% | -2.1 | nee |
| H15 | Tegen een ploeg met 3 zeges op rij: op de tegenstander | train | 3433 | -11.3% | -4.5% | -7.9% | -0.9% | -1.2 |  |
| H15 | Tegen een ploeg met 3 zeges op rij: op de tegenstander | test | 2643 | -9.5% | -3.8% | -8.4% | +0.5% | +0.6 | nee |
| H16 | Midweek (dinsdag t/m donderdag) in de lagere divisies: op uit | train | 3130 | -7.5% | -2.5% | -6.5% | +0.6% | +0.8 |  |
| H16 | Midweek (dinsdag t/m donderdag) in de lagere divisies: op uit | test | 2007 | -7.6% | -2.9% | -7.5% | +0.4% | +0.4 | nee |
| H17 | Hoge kans op over 2,5 (>= 60%): op over | train | 3083 | -4.2% | -1.1% | -4.3% | +0.1% | +0.1 |  |
| H17 | Hoge kans op over 2,5 (>= 60%): op over | test | 3179 | -2.0% | -0.2% | -4.8% | +1.9% | +2.3 | nee |
| H18 | Hoge kans op onder 2,5 (>= 55%): op onder | train | 9443 | -2.9% | +0.9% | -4.5% | +1.0% | +1.9 |  |
| H18 | Hoge kans op onder 2,5 (>= 55%): op onder | test | 5341 | -5.9% | -3.5% | -4.7% | -0.8% | -1.2 | train ja, test nee |

