"""Marktfouten-lab: toetst vooraf vastgelegde hypotheses over fouten in de voetbalmarkt.

Werkwijze (zoals een onderzoeker het zou doen):
- De lijst hypotheses staat hieronder vast, vóór er naar uitkomsten is gekeken.
- Elke hypothese = een groep wedstrijden + een uitkomst waarop we zouden inzetten.
- TRAIN (oudere seizoenen) en TEST (nieuwere seizoenen) apart gemeten.
- Per groep: rendement (ROI) tegen bet365 (Nederlandse vergunning) en tegen de hoogste odd in de
  markt (Max, een bovengrens voor prijsjagen), de CLV tegen de eerlijke slotkoers, en de vraag of
  zelfs de SLOTKOERS zich vergist: residu = werkelijke kans - eerlijke slotkans, met z-score.
- Een hypothese is 'veelbelovend' als het residu op TRAIN en TEST allebei positief is (z > 1,64,
  eenzijdig 5%) en de ROI tegen Max op beide sets positief is. 'Bewezen' vraagt daarnaast een
  positieve ROI tegen bet365 op TEST.

Daarnaast: kalibratie van de slotkoers per kansklasse (favoriet-longshot-effect) en strategie A
(hoogste odd tegen de eerlijke kans vooraf) per oddsklasse: CLV en ROI naast elkaar.

Gebruik: python scripts/lab.py --train 1920 2021 2122 2223 --test 2324 2425 2526
Schrijft data/lab/rapport.md en data/lab/hypotheses.csv.
"""

import argparse
import csv
import math
from collections import defaultdict
from datetime import datetime

import config

FD_DIR = config.DATA / "fd"
OUT = config.DATA / "lab"
SEL = ("H", "D", "A")
HIGHER = {"E1": "E0", "E2": "E1", "E3": "E2", "EC": "E3", "D2": "D1", "I2": "I1", "SP2": "SP1",
          "F2": "F1", "SC1": "SC0"}
TOP_DIVS = {"E0", "D1", "SP1", "I1", "F1", "N1", "P1", "B1", "T1", "G1", "SC0"}


def fnum(r, k):
    try:
        v = float(r.get(k) or "")
        return v if v > 1.0 else None
    except ValueError:
        return None


def nv(odds):
    if not odds or any(o is None for o in odds):
        return None
    inv = [1 / o for o in odds]
    t = sum(inv)
    return [x / t for x in inv] if 0.98 <= t <= 1.3 else None


def fair3(r, closing):
    c = "C" if closing else ""
    for p in ("PS", "Avg"):
        f = nv([fnum(r, f"{p}{c}{s}") for s in SEL])
        if f:
            return f
    return None


def fair_ou(r, closing):
    c = "C" if closing else ""
    for p in ("P", "Avg"):
        f = nv([fnum(r, f"{p}{c}>2.5"), fnum(r, f"{p}{c}<2.5")])
        if f:
            return f
    return None


def parse_date(s):
    for fmt in ("%d/%m/%Y", "%d/%m/%y"):
        try:
            return datetime.strptime(s, fmt)
        except (ValueError, TypeError):
            pass
    return None


def load(seasons):
    """Alle wedstrijden met odds, eerlijke kansen, uitslag en context (ronde, stand, reeksen)."""
    table_by = {}      # (season, div) -> eindstand [(team, pts, gd)]
    teams_by = {}      # (season, div) -> set van teams
    raw = defaultdict(list)
    for s in seasons:
        for div in config.FD_DIVISIONS:
            p = FD_DIR / f"{s}_{div}.csv"
            if not p.exists():
                continue
            with open(p, newline="", encoding="latin-1") as fh:
                for r in csv.DictReader(fh):
                    r = {k.lstrip("﻿"): v for k, v in r.items() if k}
                    d = parse_date(r.get("Date"))
                    if d and r.get("FTR") in SEL and r.get("FTHG") not in (None, ""):
                        r["_d"] = d
                        raw[(s, div)].append(r)
    out = []
    order = sorted(raw, key=lambda k: k[0])
    for (s, div) in order:
        rows = sorted(raw[(s, div)], key=lambda r: r["_d"])
        teams = {r["HomeTeam"] for r in rows} | {r["AwayTeam"] for r in rows}
        teams_by[(s, div)] = teams
        total = defaultdict(int)
        for r in rows:
            total[r["HomeTeam"]] += 1
            total[r["AwayTeam"]] += 1
        prev_s = f"{int(s[:2]) - 1:02d}{int(s[2:]) - 1:02d}"
        prev_teams = teams_by.get((prev_s, div), set())
        prev_higher = teams_by.get((prev_s, HIGHER.get(div, "")), set())
        prev_table = table_by.get((prev_s, div), [])
        top4 = {t for t, _, _ in prev_table[:4]}
        pts, gd, played, form = defaultdict(int), defaultdict(int), defaultdict(int), defaultdict(list)
        for r in rows:
            h, a = r["HomeTeam"], r["AwayTeam"]
            hg, ag = int(r["FTHG"]), int(r["FTAG"])
            # stand vóór deze wedstrijd
            standing = sorted(teams, key=lambda t: (-pts[t], -gd[t]))
            pos = {t: i + 1 for i, t in enumerate(standing)}
            n_teams = len(teams)
            m = {
                "season": s, "div": div, "date": r["_d"], "home": h, "away": a,
                "res": SEL.index(r["FTR"]), "goals": hg + ag,
                "b365": [fnum(r, f"B365{x}") for x in SEL], "max": [fnum(r, f"Max{x}") for x in SEL],
                "pre": fair3(r, False), "close": fair3(r, True),
                "b365_ou": [fnum(r, "B365>2.5"), fnum(r, "B365<2.5")],
                "max_ou": [fnum(r, "Max>2.5"), fnum(r, "Max<2.5")],
                "pre_ou": fair_ou(r, False), "close_ou": fair_ou(r, True),
                "k": {h: played[h] + 1, a: played[a] + 1},
                "left": {h: total[h] - played[h] - 1, a: total[a] - played[a] - 1},
                "pos": pos, "n_teams": n_teams, "pts": dict(pts),
                "new": {t: (t not in prev_teams) if prev_teams else None for t in (h, a)},
                "relegated": {t: (t in prev_higher) for t in (h, a)},
                "top4_prev": {t: (t in top4) for t in (h, a)},
                "form": {t: list(form[t][-3:]) for t in (h, a)},
                "last_margin": {t: (form[t][-1] if form[t] else None) for t in (h, a)},
                "wd": r["_d"].weekday(),
            }
            out.append(m)
            # bijwerken na de wedstrijd
            for t, gf, ga in ((h, hg, ag), (a, ag, hg)):
                played[t] += 1
                gd[t] += gf - ga
                pts[t] += 3 if gf > ga else 1 if gf == ga else 0
                form[t].append(gf - ga)
        table_by[(s, div)] = sorted(((t, pts[t], gd[t]) for t in teams), key=lambda x: (-x[1], -x[2]))
    return out


# ---------- hypotheses: (code, omschrijving, functie(m) -> lijst van (markt, uitkomst-index)) ----------

def side_idx(m, team):
    return 0 if team == m["home"] else 2


def H(m):
    return m["home"]


def A(m):
    return m["away"]


def streak(form, cond):
    return len(form) == 3 and all(cond(x) for x in form)


HYPOTHESES = [
    ("H01", "Zware thuisfavoriet (bet365 thuis < 1,40): op thuis",
     lambda m: [("1x2", 0)] if m["b365"][0] and m["b365"][0] < 1.40 else []),
    ("H02", "Uitfavoriet (bet365 uit < 1,80): op uit",
     lambda m: [("1x2", 2)] if m["b365"][2] and m["b365"][2] < 1.80 else []),
    ("H03", "Evenwichtige wedstrijd (kans thuis en uit < 8 procentpunt uit elkaar): op gelijk",
     lambda m: [("1x2", 1)] if m["pre"] and abs(m["pre"][0] - m["pre"][2]) < 0.08 else []),
    ("H04", "Weinig doelpunten verwacht (kans onder 2,5 >= 55%): op gelijk",
     lambda m: [("1x2", 1)] if m["pre_ou"] and m["pre_ou"][1] >= 0.55 else []),
    ("H05", "Grote underdog (bet365 >= 6,0): op de underdog",
     lambda m: [("1x2", i) for i in (0, 2) if m["b365"][i] and m["b365"][i] >= 6.0]),
    ("H06", "Promovendus in zijn eerste 6 wedstrijden: op de promovendus",
     lambda m: [("1x2", side_idx(m, t)) for t in (H(m), A(m))
                if m["new"][t] and not m["relegated"][t] and m["k"][t] <= 6]),
    ("H07", "Degradant (uit de hogere divisie) in zijn eerste 6 wedstrijden: op de degradant",
     lambda m: [("1x2", side_idx(m, t)) for t in (H(m), A(m)) if m["relegated"][t] and m["k"][t] <= 6]),
    ("H08", "Tegen een top-4-ploeg van vorig seizoen, als underdog (odd >= 3,0): op de underdog",
     lambda m: [("1x2", side_idx(m, t)) for t, o in ((H(m), A(m)), (A(m), H(m)))
                if m["top4_prev"][o] and not m["top4_prev"][t] and m["b365"][side_idx(m, t)]
                and m["b365"][side_idx(m, t)] >= 3.0]),
    ("H09", "Top-4-ploeg van vorig seizoen als favoriet (odd < 2,0): op de topper",
     lambda m: [("1x2", side_idx(m, t)) for t in (H(m), A(m))
                if m["top4_prev"][t] and m["b365"][side_idx(m, t)] and m["b365"][side_idx(m, t)] < 2.0]),
    ("H10", "Laatste 5 wedstrijden: degradatiekandidaat (onderste 4) tegen een middenmoter: op de degradatiekandidaat",
     lambda m: [("1x2", side_idx(m, t)) for t, o in ((H(m), A(m)), (A(m), H(m)))
                if m["left"][t] < 5 and m["pos"][t] > m["n_teams"] - 4
                and 7 <= m["pos"][o] <= m["n_teams"] - 6]),
    ("H11", "Eerste 6 speelrondes van het seizoen: op onder 2,5",
     lambda m: [("ou", 1)] if max(m["k"].values()) <= 6 else []),
    ("H12", "Laatste 5 speelrondes: op over 2,5",
     lambda m: [("ou", 0)] if min(m["left"].values()) < 5 else []),
    ("H13", "Na een nederlaag met 3 of meer doelpunten verschil: op die ploeg",
     lambda m: [("1x2", side_idx(m, t)) for t in (H(m), A(m))
                if m["last_margin"][t] is not None and m["last_margin"][t] <= -3]),
    ("H14", "Na 3 nederlagen op rij: op die ploeg",
     lambda m: [("1x2", side_idx(m, t)) for t in (H(m), A(m)) if streak(m["form"][t], lambda x: x < 0)]),
    ("H15", "Tegen een ploeg met 3 zeges op rij: op de tegenstander",
     lambda m: [("1x2", side_idx(m, o)) for t, o in ((H(m), A(m)), (A(m), H(m)))
                if streak(m["form"][t], lambda x: x > 0)]),
    ("H16", "Midweek (dinsdag t/m donderdag) in de lagere divisies: op uit",
     lambda m: [("1x2", 2)] if m["wd"] in (1, 2, 3) and m["div"] not in TOP_DIVS else []),
    ("H17", "Hoge kans op over 2,5 (>= 60%): op over",
     lambda m: [("ou", 0)] if m["pre_ou"] and m["pre_ou"][0] >= 0.60 else []),
    ("H18", "Hoge kans op onder 2,5 (>= 55%): op onder",
     lambda m: [("ou", 1)] if m["pre_ou"] and m["pre_ou"][1] >= 0.55 else []),
]


def bets_for(matches, fn):
    out = []
    for m in matches:
        for market, i in fn(m):
            if market == "1x2":
                b, mx, close, y = m["b365"][i], m["max"][i], m["close"], (1.0 if m["res"] == i else 0.0)
                p = close[i] if close else None
            else:
                b, mx, close = m["b365_ou"][i], m["max_ou"][i], m["close_ou"]
                over = m["goals"] > 2.5
                y = 1.0 if (over if i == 0 else not over) else 0.0
                p = close[i] if close else None
            if not b or p is None:
                continue
            out.append({"b365": b, "max": mx or b, "p": p, "y": y})
    return out


def stats(bets):
    n = len(bets)
    if n < 30:
        return None
    r_b = [b["b365"] * b["y"] - 1 for b in bets]
    r_m = [b["max"] * b["y"] - 1 for b in bets]
    mean = lambda xs: sum(xs) / len(xs)
    sd = lambda xs: math.sqrt(sum((x - mean(xs)) ** 2 for x in xs) / (len(xs) - 1))
    resid = sum(b["y"] - b["p"] for b in bets)
    var = sum(b["p"] * (1 - b["p"]) for b in bets)
    return {"n": n, "roi_b365": mean(r_b), "se_b365": sd(r_b) / math.sqrt(n),
            "roi_max": mean(r_m), "se_max": sd(r_m) / math.sqrt(n),
            "clv_b365": mean([b["b365"] * b["p"] - 1 for b in bets]),
            "resid": resid / n, "z": resid / math.sqrt(var) if var > 0 else 0.0}


def pct(x, sign=True):
    return "" if x is None else (f"{x:+.1%}" if sign else f"{x:.1%}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--train", nargs="+", default=["1920", "2021", "2122", "2223"])
    ap.add_argument("--test", nargs="+", default=["2324", "2425", "2526"])
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    allm = load(args.train + args.test)
    tr = [m for m in allm if m["season"] in args.train]
    te = [m for m in allm if m["season"] in args.test]
    lines = [f"# Marktfouten-lab: train {', '.join(args.train)}, test {', '.join(args.test)}", "",
             f"{len(tr)} wedstrijden om te trainen, {len(te)} om te testen.", ""]

    # 1. Kalibratie van de slotkoers per kansklasse (favoriet-longshot-effect).
    bands = [(0, .1), (.1, .2), (.2, .3), (.3, .4), (.4, .5), (.5, .6), (.6, .7), (.7, .8), (.8, 1.01)]
    lines += ["## 1. Klopt de slotkoers? (favoriet-longshot-effect)", "",
              "Per klasse van de eerlijke slotkans (alle uitkomsten, alle wedstrijden, alle seizoenen): hoe vaak "
              "het echt gebeurde. Een negatief verschil betekent dat de markt die uitkomsten overschat.", "",
              "| Eerlijke slotkans | Uitkomsten | Gemiddelde slotkans | Werkelijk | Verschil | z |",
              "|---|---|---|---|---|---|"]
    cal_rows = []
    for lo, hi in bands:
        ps, ys = [], []
        for m in allm:
            if not m["close"]:
                continue
            for i in range(3):
                if lo <= m["close"][i] < hi:
                    ps.append(m["close"][i]); ys.append(1.0 if m["res"] == i else 0.0)
        if not ps:
            continue
        mp, my = sum(ps) / len(ps), sum(ys) / len(ys)
        z = (sum(ys) - sum(ps)) / math.sqrt(sum(p * (1 - p) for p in ps))
        cal_rows.append((lo, hi, len(ps), mp, my, z))
        lines.append(f"| {lo:.0%}-{min(hi, 1):.0%} | {len(ps)} | {mp:.1%} | {my:.1%} | {my - mp:+.1%} | {z:+.1f} |")
    lines.append("")

    # 2. Strategie A (hoogste odd tegen eerlijke kans vooraf, EV >= 3%) per oddsklasse: CLV en ROI.
    def a_bets(ms, price):
        out = []
        for m in ms:
            if not m["pre"] or not m["close"]:
                continue
            odds = m[price]
            if not all(odds):
                continue
            for i in range(3):
                ev = m["pre"][i] * odds[i] - 1
                if 0.03 <= ev <= 0.15:
                    out.append({"o": odds[i], "clv": odds[i] * m["close"][i] - 1,
                                "r": (odds[i] - 1) if m["res"] == i else -1.0})
        return out
    obands = [(1, 2), (2, 3), (3, 5), (5, 10), (10, 1000)]
    lines += ["## 2. Strategie A per oddsklasse", "",
              "Inzet als de odd minstens 3% boven de eerlijke kans vooraf ligt. 'Max' = de hoogste odd in de "
              "markt (bovengrens voor prijsjagen), bet365 = één Nederlandse site. Wordt een positieve CLV ook winst?",
              "", "| Prijs | Set | Odds | Bets | Gem. CLV | ROI | 95%-marge ROI |", "|---|---|---|---|---|---|---|"]
    a_rows = []
    for price in ("max", "b365"):
        for setname, ms in (("train", tr), ("test", te)):
            bs = a_bets(ms, price)
            for lo, hi in obands:
                sub = [b for b in bs if lo <= b["o"] < hi]
                if len(sub) < 30:
                    continue
                n = len(sub)
                roi = sum(b["r"] for b in sub) / n
                sd = math.sqrt(sum((b["r"] - roi) ** 2 for b in sub) / (n - 1))
                clv = sum(b["clv"] for b in sub) / n
                a_rows.append((price, setname, lo, hi, n, clv, roi, 1.96 * sd / math.sqrt(n)))
                lines.append(f"| {'Max' if price == 'max' else 'bet365'} | {setname} | {lo}-{hi if hi < 1000 else '+'} | "
                             f"{n} | {clv:+.1%} | {roi:+.1%} | ±{1.96 * sd / math.sqrt(n):.1%} |")
    lines.append("")

    # 3. Hypotheses.
    lines += ["## 3. Hypotheses", "",
              "Vooraf vastgelegd. Residu = werkelijke kans min eerlijke slotkans: positief én z > 1,64 op beide "
              "sets betekent dat zelfs de slotkoers zich structureel vergist. Veelbelovend = residu en ROI tegen "
              "Max positief op beide sets; bewezen = daarnaast ROI tegen bet365 positief op de test.", "",
              "| Code | Hypothese | Set | Bets | ROI bet365 | ROI Max | CLV bet365 | Residu | z | Oordeel |",
              "|---|---|---|---|---|---|---|---|---|---|"]
    hyp_rows = []
    for code, desc, fn in HYPOTHESES:
        st_tr, st_te = stats(bets_for(tr, fn)), stats(bets_for(te, fn))
        verdict = "te weinig data"
        if st_tr and st_te:
            prom = st_tr["z"] > 1.64 and st_te["z"] > 1.64 and st_tr["roi_max"] > 0 and st_te["roi_max"] > 0
            verdict = ("bewezen" if prom and st_te["roi_b365"] > 0 else "veelbelovend" if prom else
                       "train ja, test nee" if st_tr["z"] > 1.64 else "nee")
        for setname, st in (("train", st_tr), ("test", st_te)):
            if not st:
                continue
            lines.append(f"| {code} | {desc} | {setname} | {st['n']} | {pct(st['roi_b365'])} | {pct(st['roi_max'])} | "
                         f"{pct(st['clv_b365'])} | {pct(st['resid'])} | {st['z']:+.1f} | "
                         f"{verdict if setname == 'test' else ''} |")
        hyp_rows.append({"code": code, "hypothese": desc, "oordeel": verdict,
                         **{f"train_{k}": (round(v, 4) if isinstance(v, float) else v) for k, v in (st_tr or {}).items()},
                         **{f"test_{k}": (round(v, 4) if isinstance(v, float) else v) for k, v in (st_te or {}).items()}})
    lines.append("")
    keys = sorted({k for r in hyp_rows for k in r}, key=lambda k: (k not in ("code", "hypothese", "oordeel"), k))
    with open(OUT / "hypotheses.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader()
        w.writerows(hyp_rows)
    with open(OUT / "kalibratie.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["klasse_laag", "klasse_hoog", "uitkomsten", "gem_slotkans", "werkelijk", "z"])
        w.writerows([(lo, hi, n, round(mp, 4), round(my, 4), round(z, 2)) for lo, hi, n, mp, my, z in cal_rows])
    with open(OUT / "a_per_odds.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["prijs", "set", "odds_laag", "odds_hoog", "bets", "gem_clv", "roi", "roi_marge95"])
        w.writerows([(p, s, lo, hi, n, round(c, 4), round(r, 4), round(mg, 4)) for p, s, lo, hi, n, c, r, mg in a_rows])
    (OUT / "rapport.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
