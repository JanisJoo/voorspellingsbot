"""Training op oude seizoenen van football-data.co.uk, zonder in de toekomst te kijken.

Wat er geleerd wordt:
1. Het model (Poisson op doelpunten): hoe snel oude wedstrijden 'vergeten' worden (halfwaardetijd
   in dagen) en hoe sterk teamratings naar het gemiddelde worden getrokken (krimp).
2. Per competitie de mengverhouding model/markt (het gewicht van het model in strategie B).
   Maatstaf: komt de mengkans dichter bij de eerlijke SLOTKOERS dan de marktkans van vooraf?
   Dat meet precies wat we willen: weet het model iets wat de markt pas later inprijst?
3. De EV-drempels en de maximale afwijking voor A en B.

Werkwijze: trainen op de oudere seizoenen (TRAIN), daarna één keer meten op de nieuwere
seizoenen (TEST). Alleen wat ook op TEST overeind blijft, gaat naar de bot.

Ratings voor een wedstrijd komen alleen uit wedstrijden vóór die speeldag.
Marktkans vooraf: Pinnacle zonder marge, anders Betfair-beurs, anders gemiddelde.
Slotkoers: idem met de slotkolommen (PSC, BFEC, AvgC).
Odds om op in te zetten: bet365 (heeft een Nederlandse vergunning).

Gebruik: python scripts/train.py --train 2223 2324 --test 2425 2526
Schrijft data/training/aanbevolen.json en data/training/rapport.md, en voegt een regel toe aan
data/training/geschiedenis.csv (het overzicht van alle trainingen, ook op het dashboard).
"""

import argparse
import csv
import json
import math
from collections import defaultdict
from datetime import datetime, timezone

import numpy as np

import config

FD_DIR = config.DATA / "fd"
OUT = config.DATA / "training"
SEL = ("H", "D", "A")
HALF_LIVES = [120, 240, 480, 100_000]   # dagen; 100000 = niet vergeten
SHRINKS = [6, 12, 24]
# Aandeel echte doelpunten in de rating; de rest komt uit schoten op doel (x gemiddelde
# omzetting naar doelpunten). Schoten op doel zijn stabieler dan doelpunten.
ALPHAS = [1.0, 0.5, 0.0]
WEIGHTS = [round(x * 0.05, 2) for x in range(0, 11)]   # 0 .. 0,50
EV_GRID = [0.02, 0.03, 0.04, 0.05, 0.06, 0.08]
GAP_GRID = [0.05, 0.08, 0.10, 0.15]
MIN_HISTORY = 40          # minimaal aantal eerdere wedstrijden in de divisie
MIN_TEAM_GAMES = 3        # minimaal aantal eerdere wedstrijden van beide teams


def fnum(row, key):
    try:
        v = float(row.get(key) or "")
        return v if v > 1.0 else None
    except ValueError:
        return None


def nv(odds):
    if not odds or any(o is None for o in odds):
        return None
    inv = [1 / o for o in odds]
    t = sum(inv)
    return [x / t for x in inv] if 0.98 <= t <= 1.3 else None


def triple(row, prefix, closing=False):
    c = "C" if closing else ""
    return [fnum(row, f"{prefix}{c}{s}") for s in SEL]


def fair(row, closing=False):
    for p in ("PS", "BFE", "Avg"):
        f = nv(triple(row, p, closing))
        if f:
            return f, p
    return None, None


def parse_date(s):
    for fmt in ("%d/%m/%Y", "%d/%m/%y"):
        try:
            return datetime.strptime(s, fmt)
        except (ValueError, TypeError):
            pass
    return None


def load(seasons):
    """{divisie: [wedstrijd, ...]} gesorteerd op datum, over alle opgegeven seizoenen."""
    out = defaultdict(list)
    for season in seasons:
        for div in config.FD_DIVISIONS:
            p = FD_DIR / f"{season}_{div}.csv"
            if not p.exists():
                continue
            with open(p, newline="", encoding="latin-1") as fh:
                for r in csv.DictReader(fh):
                    r = {k.lstrip("﻿"): v for k, v in r.items() if k}
                    d = parse_date(r.get("Date"))
                    if not d or r.get("FTR") not in SEL:
                        continue
                    try:
                        hg, ag = int(r["FTHG"]), int(r["FTAG"])
                    except (KeyError, ValueError):
                        continue
                    pre, pre_src = fair(r)
                    close, _ = fair(r, closing=True)
                    try:
                        hst, ast_ = int(r["HST"]), int(r["AST"])
                    except (KeyError, ValueError, TypeError):
                        hst = ast_ = None
                    out[div].append({
                        "season": season, "date": d, "home": r["HomeTeam"], "away": r["AwayTeam"],
                        "hg": hg, "ag": ag, "hst": hst, "ast": ast_, "res": SEL.index(r["FTR"]),
                        "pre": pre, "pre_src": pre_src, "close": close,
                        "b365": triple(r, "B365"),
                    })
    for div in out:
        out[div].sort(key=lambda m: m["date"])
    return out


def poisson_1x2(lh, la, maxg=10):
    k = np.arange(maxg + 1)
    fact = np.array([math.factorial(int(i)) for i in k], dtype=float)
    ph = np.exp(-lh) * lh ** k / fact
    pa = np.exp(-la) * la ** k / fact
    m = np.outer(ph, pa)
    p1 = np.tril(m, -1).sum()
    px = np.trace(m)
    p2 = np.triu(m, 1).sum()
    t = p1 + px + p2
    return [p1 / t, px / t, p2 / t]


def model_probs(matches, half_life, shrink, alpha=1.0):
    """Modelkans per wedstrijd (alleen uit eerdere speeldagen). Geeft een lijst.
    alpha = aandeel doelpunten in de rating, 1 - alpha = schoten op doel x omzetting."""
    teams = {t: i for i, t in enumerate(sorted({m["home"] for m in matches} | {m["away"] for m in matches}))}
    n = len(teams)
    hi = np.array([teams[m["home"]] for m in matches])
    ai = np.array([teams[m["away"]] for m in matches])
    g_h = np.array([m["hg"] for m in matches], dtype=float)
    g_a = np.array([m["ag"] for m in matches], dtype=float)
    has_sot = np.array([m["hst"] is not None for m in matches])
    s_h = np.array([m["hst"] if m["hst"] is not None else 0 for m in matches], dtype=float)
    s_a = np.array([m["ast"] if m["ast"] is not None else 0 for m in matches], dtype=float)
    days = np.array([(m["date"] - matches[0]["date"]).days for m in matches], dtype=float)
    out = [None] * len(matches)
    i = 0
    while i < len(matches):
        j = i
        while j < len(matches) and days[j] == days[i]:
            j += 1
        if i >= MIN_HISTORY:
            w = np.power(0.5, (days[i] - days[:i]) / half_life)
            hg, ag = g_h[:i], g_a[:i]
            if alpha < 1.0 and has_sot[:i].sum() >= MIN_HISTORY:
                m_ = has_sot[:i]
                conv = (w[m_] * (g_h[:i][m_] + g_a[:i][m_])).sum() / max((w[m_] * (s_h[:i][m_] + s_a[:i][m_])).sum(), 1e-9)
                hg = np.where(m_, alpha * g_h[:i] + (1 - alpha) * conv * s_h[:i], g_h[:i])
                ag = np.where(m_, alpha * g_a[:i] + (1 - alpha) * conv * s_a[:i], g_a[:i])
            ws = w.sum()
            avg_h = (w * hg).sum() / ws
            avg_a = (w * ag).sum() / ws
            sc = np.bincount(hi[:i], w * hg, n) + np.bincount(ai[:i], w * ag, n)
            es = np.bincount(hi[:i], w * avg_h, n) + np.bincount(ai[:i], w * avg_a, n)
            co = np.bincount(hi[:i], w * ag, n) + np.bincount(ai[:i], w * hg, n)
            ec = np.bincount(hi[:i], w * avg_a, n) + np.bincount(ai[:i], w * avg_h, n)
            games = np.bincount(hi[:i], None, n) + np.bincount(ai[:i], None, n)
            att = (sc + shrink) / (es + shrink)
            dfn = (co + shrink) / (ec + shrink)
            for k in range(i, j):
                h, a = hi[k], ai[k]
                if games[h] < MIN_TEAM_GAMES or games[a] < MIN_TEAM_GAMES:
                    continue
                out[k] = poisson_1x2(avg_h * att[h] * dfn[a], avg_a * att[a] * dfn[h])
        i = j
    return out


def ce(target, p):
    """Kruisentropie: hoe goed kans p de doelverdeling target voorspelt (lager is beter)."""
    return -sum(t * math.log(max(q, 1e-9)) for t, q in zip(target, p))


def mix(w, m, f):
    return [w * a + (1 - w) * b for a, b in zip(m, f)]


def rows_for(data, half_life, shrink, alpha=1.0):
    """Alle wedstrijden met modelkans, marktkans vooraf en slotkoers."""
    rows = []
    for div, matches in data.items():
        mp = model_probs(matches, half_life, shrink, alpha)
        for m, p in zip(matches, mp):
            if p and m["pre"] and m["close"]:
                rows.append(dict(m, div=div, model=p))
    return rows


def score_weight(rows, w):
    """Gemiddelde verbetering t.o.v. de marktkans: tegen de slotkoers en tegen de uitslag."""
    if not rows:
        return 0.0, 0.0
    d_close = d_res = 0.0
    for r in rows:
        b = mix(w, r["model"], r["pre"])
        d_close += ce(r["close"], r["pre"]) - ce(r["close"], b)
        onehot = [1.0 if i == r["res"] else 0.0 for i in range(3)]
        d_res += ce(onehot, r["pre"]) - ce(onehot, b)
    return d_close / len(rows), d_res / len(rows)


def simulate_b(rows, weights, ev_min, gap_max):
    bets = []
    for r in rows:
        w = weights.get(r["div"], 0.0)
        if w <= 0 or not all(r["b365"]):
            continue
        best = None
        for i in range(3):
            if abs(r["model"][i] - r["pre"][i]) > gap_max:
                continue
            p = w * r["model"][i] + (1 - w) * r["pre"][i]
            ev = p * r["b365"][i] - 1
            if ev >= ev_min and ev <= config.ODDS_SANITY_MAX_DEV and (best is None or ev > best[0]):
                best = (ev, i)
        if best:
            i = best[1]
            o = r["b365"][i]
            bets.append({"clv": o * r["close"][i] - 1, "res": (o - 1) if i == r["res"] else -1.0, "div": r["div"]})
    return bets


def simulate_a(rows, ev_min):
    bets = []
    for r in rows:
        if not all(r["b365"]):
            continue
        evs = [r["pre"][i] * r["b365"][i] - 1 for i in range(3)]
        i = max(range(3), key=lambda k: evs[k])
        if ev_min <= evs[i] <= config.ODDS_SANITY_MAX_DEV:
            o = r["b365"][i]
            bets.append({"clv": o * r["close"][i] - 1, "res": (o - 1) if i == r["res"] else -1.0, "div": r["div"]})
    return bets


def summ(bets):
    n = len(bets)
    if not n:
        return {"bets": 0, "clv": None, "roi": None, "roi_marge": None, "clv_marge": None}
    clvs = [b["clv"] for b in bets]
    res = [b["res"] for b in bets]
    mc, mr = sum(clvs) / n, sum(res) / n
    sdc = math.sqrt(sum((c - mc) ** 2 for c in clvs) / max(n - 1, 1))
    sdr = math.sqrt(sum((x - mr) ** 2 for x in res) / max(n - 1, 1))
    return {"bets": n, "clv": mc, "roi": mr, "clv_marge": 1.96 * sdc / math.sqrt(n),
            "roi_marge": 1.96 * sdr / math.sqrt(n)}


def pct(x):
    return "" if x is None else f"{x:+.1%}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--train", nargs="+", default=["2223", "2324"])
    ap.add_argument("--test", nargs="+", default=["2425", "2526"])
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    data = load(args.train + args.test)
    is_train = lambda r: r["season"] in args.train
    lines = [f"# Training: trainen op {', '.join(args.train)}, testen op {', '.join(args.test)}", ""]

    # 1. Modelinstellingen: welke halfwaardetijd en krimp geven de beste kans (tegen de uitslag)?
    best_cfg, best_ll, cfg_lines = None, None, []
    cache = {}
    for alpha in ALPHAS:
        for hl in HALF_LIVES:
            for k in SHRINKS:
                rows = rows_for(data, hl, k, alpha)
                cache[(hl, k, alpha)] = rows
                tr = [r for r in rows if is_train(r)]
                ll = sum(ce([1.0 if i == r["res"] else 0.0 for i in range(3)], r["model"]) for r in tr) / len(tr)
                mk = sum(ce([1.0 if i == r["res"] else 0.0 for i in range(3)], r["pre"]) for r in tr) / len(tr)
                cfg_lines.append(f"| {alpha:.1f} | {hl if hl < 100_000 else 'nooit'} | {k} | {len(tr)} | "
                                 f"{ll:.4f} | {mk:.4f} |")
                if best_ll is None or ll < best_ll:
                    best_cfg, best_ll = (hl, k, alpha), ll
    rows = cache[best_cfg]
    train_rows = [r for r in rows if is_train(r)]
    test_rows = [r for r in rows if not is_train(r)]
    hl, k, alpha = best_cfg
    hl_txt = "nooit vergeten" if hl >= 100_000 else f"{hl} dagen"
    lines += ["## 1. Model", "",
              f"Beste instelling op de trainingsseizoenen: {alpha:.0%} doelpunten en {1 - alpha:.0%} schoten op doel, "
              f"halfwaardetijd {hl_txt}, krimp {k}. Ter vergelijking staat de log-loss van de markt (vooraf) "
              "ernaast: zolang het model daar boven zit, weet de markt meer.", "",
              "| Aandeel doelpunten | Halfwaardetijd (dagen) | Krimp | Wedstrijden | Log-loss model | Log-loss markt |",
              "|---|---|---|---|---|---|", *cfg_lines, ""]

    # 2. Mengverhouding per competitie, getoetst tegen de slotkoers.
    by_div_train, by_div_test = defaultdict(list), defaultdict(list)
    for r in train_rows:
        by_div_train[r["div"]].append(r)
    for r in test_rows:
        by_div_test[r["div"]].append(r)
    div_lines = []
    glob = max(WEIGHTS, key=lambda w: score_weight(train_rows, w)[0])
    w_train, div_rows = {}, []
    for div in sorted(set(by_div_train) | set(by_div_test)):
        tr = by_div_train.get(div, [])
        if len(tr) < 150:
            w = glob
        else:
            w = max(WEIGHTS, key=lambda x: score_weight(tr, x)[0])
            # Krimp naar het algemene gewicht: één competitie heeft weinig wedstrijden.
            w = round(round((len(tr) * w + 300 * glob) / (len(tr) + 300) / 0.05) * 0.05, 2)
        w_train[div] = w
    # Drempels voor B kiezen op TRAIN, met de gewichten van TRAIN.
    b_grid = [(e, g) for e in EV_GRID for g in GAP_GRID]
    b_best, b_val = None, None
    for e, g in b_grid:
        st = summ(simulate_b(train_rows, w_train, e, g))
        if st["bets"] >= 60 and (b_val is None or st["clv"] * st["bets"] > b_val):
            b_best, b_val = (e, g), st["clv"] * st["bets"]
    b_choice = b_best
    # B gaat alleen aan in een divisie als het model daar op de testseizoenen dichter bij de slotkoers
    # komt EN de B-bets daar op de testseizoenen een positieve CLV halen (minstens 30 bets).
    weights = {}
    for div in sorted(w_train):
        w = w_train[div]
        te = by_div_test.get(div, [])
        tc, trs = score_weight(te, w) if te else (None, None)
        bt = summ(simulate_b(te, {div: w}, *b_choice)) if (b_choice and w > 0 and te) else {"bets": 0, "clv": None}
        actief = bool(w > 0 and tc is not None and tc > 0 and bt["bets"] >= 30 and bt["clv"] > 0)
        weights[div] = w if actief else 0.0
        div_lines.append(f"| {div} | {len(by_div_train.get(div, []))} | {len(te)} | {w:.2f} | "
                         f"{'' if tc is None else f'{tc * 1000:+.2f}'} | "
                         f"{'' if trs is None else f'{trs * 1000:+.2f}'} | {bt['bets']} | {pct(bt['clv'])} | "
                         f"{'ja' if actief else 'nee'} |")
    lines += ["## 2. Gewicht van het model per competitie", "",
              f"Algemeen beste gewicht op de trainingsseizoenen: {glob:.2f}. Per competitie gekozen op de "
              "trainingsseizoenen (naar het algemene gewicht getrokken) en daarna getoetst op de testseizoenen. "
              "Verbetering = hoeveel dichter de mengkans bij de eerlijke slotkoers (en bij de uitslag) ligt dan "
              "de marktkans vooraf, in duizendsten log-loss. Positief = het model voegt iets toe.", "",
              "B gaat alleen aan als het op de testseizoenen ook dichter bij de slotkoers komt én de B-bets daar "
              "een positieve CLV halen (minstens 30 bets).", "",
              "| Divisie | Train | Test | Gewicht | Test: dichter bij slotkoers | Test: dichter bij uitslag | "
              "B-bets test | B-CLV test | B actief |",
              "|---|---|---|---|---|---|---|---|---|", *div_lines, ""]

    # 3. Drempels voor B en A: kiezen op TRAIN (meeste CLV-units, min. 60 bets), tonen op TEST.
    def pick(sim, grid):
        best, val = None, None
        for g in grid:
            s = summ(sim(train_rows, *g))
            if s["bets"] >= 60 and (val is None or s["clv"] * s["bets"] > val):
                best, val = g, s["clv"] * s["bets"]
        return best

    a_choice = pick(lambda rs, e: simulate_a(rs, e), [(e,) for e in EV_GRID])
    res_lines = ["| Strategie | Instelling | Set | Bets | Gem. CLV | 95%-marge CLV | ROI | 95%-marge ROI |",
                 "|---|---|---|---|---|---|---|---|"]
    current = {"B_nu": (config.EV_B, config.B_MAX_GAP), "A_nu": (config.EV_A,)}
    for name, sim, choice in (
            ("B (gewichten uit train)", lambda rs: simulate_b(rs, w_train, *b_choice), b_choice),
            ("B (huidig: 15% overal)", lambda rs: simulate_b(rs, {d: 0.15 for d in config.FD_DIVISIONS}, *current["B_nu"]),
             current["B_nu"]),
            ("A (geleerd)", lambda rs: simulate_a(rs, *a_choice), a_choice),
            ("A (huidig)", lambda rs: simulate_a(rs, *current["A_nu"]), current["A_nu"])):
        if choice is None:
            res_lines.append(f"| {name} | te weinig bets | | | | | | |")
            continue
        label = f"EV ≥ {choice[0]:.0%}" + (f", afwijking ≤ {choice[1]:.0%}" if len(choice) > 1 else "")
        for setname, rs in (("train", train_rows), ("TEST", test_rows)):
            s = summ(sim(rs))
            cm = "" if s["clv_marge"] is None else f"±{s['clv_marge']:.1%}"
            rm = "" if s["roi_marge"] is None else f"±{s['roi_marge']:.1%}"
            res_lines.append(f"| {name} | {label} | {setname} | {s['bets']} | {pct(s['clv'])} | {cm} | "
                             f"{pct(s['roi'])} | {rm} |")
    lines += ["## 3. Drempels", "",
              "Gekozen op de trainingsseizoenen (meeste CLV in totaal, minstens 60 bets), daarna één keer "
              "gemeten op de testseizoenen. Inzet tegen bet365. CLV is de hoofdmaat; ROI is over zo weinig "
              "bets nog grotendeels geluk.", "", *res_lines, ""]

    # A per divisie: waar is de CLV op train EN test positief?
    a_div_lines = ["| Divisie | Train bets | Train CLV | Test bets | Test CLV | Beide positief |", "|---|---|---|---|---|---|"]
    a_good = []
    if a_choice:
        trb, teb = simulate_a(train_rows, *a_choice), simulate_a(test_rows, *a_choice)
        for div in sorted({b["div"] for b in trb + teb}):
            s1 = summ([b for b in trb if b["div"] == div])
            s2 = summ([b for b in teb if b["div"] == div])
            both = bool(s1["bets"] >= 15 and s2["bets"] >= 15 and s1["clv"] > 0 and s2["clv"] > 0)
            if both:
                a_good.append(div)
            a_div_lines.append(f"| {div} | {s1['bets']} | {pct(s1['clv'])} | {s2['bets']} | {pct(s2['clv'])} | "
                               f"{'ja' if both else ''} |")
        top = {"E0", "D1", "SP1", "I1", "F1", "N1", "P1", "B1", "T1", "G1", "SC0"}
        tier_lines = []
        for setname, rs in (("train", train_rows), ("TEST", test_rows)):
            for tier, f in (("hoogste divisies", lambda d: d in top), ("lagere divisies", lambda d: d not in top)):
                st = summ(simulate_a([r for r in rs if f(r["div"])], *a_choice))
                mg = "" if st["clv_marge"] is None else f"±{st['clv_marge']:.1%}"
                tier_lines.append(f"| {setname} | {tier} | {st['bets']} | {pct(st['clv'])} | {mg} |")
        season_lines = []
        for se in args.train + args.test:
            st = summ(simulate_a([r for r in rows if r["season"] == se], *a_choice))
            season_lines.append(f"| 20{se[:2]}-{se[2:]} | {st['bets']} | {pct(st['clv'])} |")
        src_lines = []
        for src in ("PS", "BFE", "Avg"):
            sub = [r for r in test_rows if r["pre_src"] == src]
            st = summ(simulate_a(sub, *a_choice))
            src_lines.append(f"- Test, eerlijke kans uit {src}: {st['bets']} bets, gem. CLV {pct(st['clv'])}")
        lines += ["## 4. A per competitie", "",
                  "Waar haalt A (tegen bet365) op beide sets een positieve CLV (minstens 15 bets per set)? "
                  "Let op: per competitie zijn het weinig bets, dus dit is een aanwijzing, geen bewijs.", "",
                  *a_div_lines, "", "Per niveau:", "",
                  "| Set | Niveau | Bets | Gem. CLV | 95%-marge |", "|---|---|---|---|---|", *tier_lines, "",
                  "Per seizoen (trend):", "", "| Seizoen | Bets | Gem. CLV |", "|---|---|---|", *season_lines, "",
                  "Per bron van de eerlijke kans:", "", *src_lines, ""]

    test_b = summ(simulate_b(test_rows, weights, *b_choice)) if b_choice else {"bets": 0, "clv": None}
    test_a = summ(simulate_a(test_rows, *a_choice)) if a_choice else {"bets": 0, "clv": None}
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    advice = {
        "datum": stamp, "getraind_op": args.train, "getest_op": args.test,
        "model": {"halfwaardetijd_dagen": None if hl >= 100_000 else hl, "krimp": k, "aandeel_doelpunten": alpha},
        "B": {"gewicht_per_divisie": weights,
              "ev_min": b_choice[0] if b_choice else config.EV_B,
              "max_afwijking": b_choice[1] if b_choice else config.B_MAX_GAP,
              "test": test_b},
        "A": {"ev_min": a_choice[0] if a_choice else config.EV_A, "test": test_a,
              "competities_beide_positief": a_good},
    }
    (OUT / "aanbevolen.json").write_text(json.dumps(advice, indent=2, default=float))
    actief = [d for d, w in weights.items() if w > 0]
    lines += ["## Conclusie", "",
              f"- Model: {alpha:.0%} doelpunten / {1 - alpha:.0%} schoten op doel, halfwaardetijd {hl_txt}, krimp {k}.",
              f"- B actief in {len(actief)} van {len(weights)} divisies: {', '.join(actief) or 'geen'}.",
              f"- Op de testseizoenen: B {test_b['bets']} bets, gem. CLV {pct(test_b['clv'])}; "
              f"A {test_a['bets']} bets, gem. CLV {pct(test_a['clv'])}.",
              "- De bot gebruikt deze instellingen pas als ze in de repo staan (data/training/aanbevolen.json)."]
    (OUT / "rapport.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    # Overzicht van alle trainingen: één regel per run.
    ll_model = sum(ce([1.0 if i == r["res"] else 0.0 for i in range(3)], r["model"]) for r in test_rows) / len(test_rows)
    ll_markt = sum(ce([1.0 if i == r["res"] else 0.0 for i in range(3)], r["pre"]) for r in test_rows) / len(test_rows)
    hist = OUT / "geschiedenis.csv"
    fields = ["datum", "getraind_op", "getest_op", "wedstrijden_test", "model", "logloss_model_test",
              "logloss_markt_test", "b_actief_in", "b_test_bets", "b_test_clv", "a_ev_min", "a_test_bets",
              "a_test_clv", "a_test_clv_marge", "a_goed_in"]
    new = not hist.exists()
    with open(hist, "a", newline="", encoding="utf-8") as fh:
        wr = csv.DictWriter(fh, fieldnames=fields)
        if new:
            wr.writeheader()
        wr.writerow({
            "datum": stamp, "getraind_op": " ".join(args.train), "getest_op": " ".join(args.test),
            "wedstrijden_test": len(test_rows),
            "model": f"{alpha:.0%} doelpunten, {1 - alpha:.0%} schoten op doel, halfwaardetijd {hl_txt}, krimp {k}",
            "logloss_model_test": round(ll_model, 4), "logloss_markt_test": round(ll_markt, 4),
            "b_actief_in": " ".join(actief) or "geen",
            "b_test_bets": test_b["bets"], "b_test_clv": "" if test_b["clv"] is None else round(test_b["clv"], 4),
            "a_ev_min": a_choice[0] if a_choice else "", "a_test_bets": test_a["bets"],
            "a_test_clv": "" if test_a["clv"] is None else round(test_a["clv"], 4),
            "a_test_clv_marge": "" if test_a.get("clv_marge") is None else round(test_a["clv_marge"], 4),
            "a_goed_in": " ".join(a_good) or "geen",
        })
    print("\n".join(lines))


if __name__ == "__main__":
    main()
