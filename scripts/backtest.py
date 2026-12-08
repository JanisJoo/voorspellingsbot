"""Backtest op oude seizoenen van football-data.co.uk.

Test zonder te kijken naar de toekomst:
- A_max   : hoogste odd van alle bookmakers (Max) tegen de eerlijke kans (Pinnacle vooraf,
            anders gemiddelde zonder marge). Optimistisch: Max bevat ook niet-NL-sites.
- A_b365  : alleen bet365 (heeft een Nederlandse vergunning) tegen dezelfde eerlijke kans.
- B       : Poisson-model, alleen getraind op wedstrijden vóór de speeldatum,
            15% model / 85% markt, geen bet bij >10 procentpunt afwijking, tegen bet365.
- Controle: favoriet tegen de gemiddelde odd.
- K_kunstgras / K_gras (v1.7): blind op de thuisploeg (bet365) in de seizoenen en divisies uit
            config.KUNSTGRAS, apart voor thuisclubs op kunstgras en op gras. Is de CLV of ROI op
            kunstgras duidelijk beter dan op gras, dan onderschat de markt het kunstgras-thuisvoordeel.

Uitslag (FTR) rekent af; slotkoers (Pinnacle of gemiddelde, zonder marge) geeft de CLV.
Schrijft data/backtest/resultaten.csv, per_competitie.csv en samenvatting.md.

Gebruik: python scripts/backtest.py 2223 2324 2425 2526
"""

import csv
import math
import sys
from collections import defaultdict
from datetime import datetime

import config

FD_DIR = config.DATA / "fd"
OUT = config.DATA / "backtest"
SEL = ["H", "D", "A"]


def f(row, key):
    try:
        v = float(row.get(key) or "")
        return v if v > 1.0 else None
    except ValueError:
        return None


def triple(row, prefix, closing=False):
    c = "C" if closing else ""
    vals = [f(row, f"{prefix}{c}{s}") for s in SEL]
    return vals if all(vals) else None


def no_vig(odds):
    inv = [1 / o for o in odds]
    t = sum(inv)
    return [x / t for x in inv] if 1.0 <= t <= 1.3 else None


def fair_pre(row):
    for p in ("PS", "Avg", "BbAv"):
        t = triple(row, p)
        if t:
            nv = no_vig(t)
            if nv:
                return nv
    return None


def fair_close(row):
    for p in ("PS", "Avg", "B365"):
        t = triple(row, p, closing=True)
        if t:
            nv = no_vig(t)
            if nv:
                return nv
    return None


def parse_date(s):
    for fmt in ("%d/%m/%Y", "%d/%m/%y"):
        try:
            return datetime.strptime(s, fmt)
        except (ValueError, TypeError):
            pass
    return None


class Rolling:
    """Poisson-ratings uit alleen eerdere wedstrijden (seizoen ervoor telt half)."""

    def __init__(self, shrink=6.0):
        self.games = []
        self.shrink = shrink

    def add(self, h, a, hg, ag, w=1.0):
        self.games.append((h, a, hg, ag, w))

    def probs(self, h, a):
        g = self.games
        if len(g) < 40:
            return None
        ws = sum(x[4] for x in g)
        ah = sum(x[2] * x[4] for x in g) / ws
        aa = sum(x[3] * x[4] for x in g) / ws
        st = defaultdict(lambda: [0.0, 0.0, 0.0, 0.0])
        for hh, at, hg, ag, w in g:
            st[hh][0] += w * hg; st[hh][1] += w * ah; st[hh][2] += w * ag; st[hh][3] += w * aa
            st[at][0] += w * ag; st[at][1] += w * aa; st[at][2] += w * hg; st[at][3] += w * ah
        if h not in st or a not in st:
            return None
        s = self.shrink
        att = lambda t: (st[t][0] + s) / (st[t][1] + s)
        dfn = lambda t: (st[t][2] + s) / (st[t][3] + s)
        lh, la = ah * att(h) * dfn(a), aa * att(a) * dfn(h)
        ph = [math.exp(-lh) * lh ** k / math.factorial(k) for k in range(11)]
        pa = [math.exp(-la) * la ** k / math.factorial(k) for k in range(11)]
        p = [0.0, 0.0, 0.0]
        for i in range(11):
            for j in range(11):
                p[0 if i > j else 1 if i == j else 2] += ph[i] * pa[j]
        t = sum(p)
        return [x / t for x in p]


def load(season, div):
    p = FD_DIR / f"{season}_{div}.csv"
    if not p.exists():
        return []
    with open(p, newline="", encoding="latin-1") as fh:
        rows = [r for r in csv.DictReader(fh) if r.get("FTR") in SEL]
    for r in rows:
        r["_d"] = parse_date(r.get("Date"))
    return sorted([r for r in rows if r["_d"]], key=lambda r: r["_d"])


def main(seasons):
    OUT.mkdir(parents=True, exist_ok=True)
    bets = []
    for div in config.FD_DIVISIONS:
        prev = []
        for season in seasons:
            rows = load(season, div)
            if not rows:
                continue
            model = Rolling()
            for r in prev:
                model.add(r["HomeTeam"], r["AwayTeam"], int(r["FTHG"]), int(r["FTAG"]), 0.5)
            day, pending = None, []
            for r in rows:
                if r["_d"] != day:  # pas na een speeldag de uitslagen toevoegen
                    for x in pending:
                        model.add(x["HomeTeam"], x["AwayTeam"], int(x["FTHG"]), int(x["FTAG"]))
                    pending, day = [], r["_d"]
                pending.append(r)
                fair, close = fair_pre(r), fair_close(r)
                if not fair:
                    continue
                res = SEL.index(r["FTR"])

                def bet(strategy, i, odds, prob):
                    won = i == res
                    clv = (odds * close[i] - 1) if close else None
                    bets.append({"strategie": strategy, "seizoen": season, "competitie": div,
                                 "datum": r["_d"].date().isoformat(),
                                 "wedstrijd": f"{r['HomeTeam']} - {r['AwayTeam']}",
                                 "keuze": SEL[i], "odds": odds, "kans": round(prob, 4),
                                 "ev": round(prob * odds - 1, 4),
                                 "resultaat": round(odds - 1 if won else -1.0, 3),
                                 "clv": round(clv, 4) if clv is not None else ""})

                mx, b365, avg = triple(r, "Max"), triple(r, "B365"), triple(r, "Avg")
                for name, book in (("A_max", mx), ("A_b365", b365)):
                    if book:
                        evs = [fair[i] * book[i] - 1 for i in range(3)]
                        i = max(range(3), key=lambda k: evs[k])
                        if config.EV_A <= evs[i] <= config.ODDS_SANITY_MAX_DEV:
                            bet(name, i, book[i], fair[i])
                mp = model.probs(r["HomeTeam"], r["AwayTeam"])
                if mp and b365:
                    best = None
                    for i in range(3):
                        if abs(mp[i] - fair[i]) > config.B_MAX_GAP:
                            continue
                        mix = config.B_MODEL_WEIGHT * mp[i] + (1 - config.B_MODEL_WEIGHT) * fair[i]
                        ev = mix * b365[i] - 1
                        if ev >= config.EV_B and (best is None or ev > best[0]):
                            best = (ev, i, mix)
                    if best:
                        bet("B", best[1], b365[best[1]], best[2])
                if avg:
                    i = max(range(3), key=lambda k: fair[k])
                    bet("Controle", i, avg[i], fair[i])
                turf = config.KUNSTGRAS.get((season, div))
                if turf and b365:
                    on_turf = any(t.lower() in r["HomeTeam"].lower() for t in turf)
                    bet("K_kunstgras" if on_turf else "K_gras", 0, b365[0], fair[0])
            prev = rows

    if not bets:
        print("Geen data gevonden in data/fd. Draai eerst de workflow 'Backtest'.")
        return
    with open(OUT / "resultaten.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(bets[0].keys()))
        w.writeheader(); w.writerows(bets)

    def agg(items):
        n = len(items)
        winst = sum(b["resultaat"] for b in items)
        clvs = [b["clv"] for b in items if b["clv"] != ""]
        sd = math.sqrt(sum((b["resultaat"] - winst / n) ** 2 for b in items) / max(n - 1, 1))
        return {"bets": n, "winst": round(winst, 1), "roi": winst / n,
                "roi_marge95": 1.96 * sd / math.sqrt(n),
                "gem_clv": (sum(clvs) / len(clvs)) if clvs else None,
                "clv_positief": (sum(c > 0 for c in clvs) / len(clvs)) if clvs else None}

    groups = defaultdict(list)
    per_comp = defaultdict(list)
    for b in bets:
        groups[b["strategie"]].append(b)
        per_comp[(b["strategie"], b["competitie"])].append(b)

    pct = lambda x: "" if x is None else f"{x:+.1%}"
    lines = [f"# Backtest {', '.join(seasons)}", "",
             "Papieren test op oude seizoenen. A_max is te optimistisch: Max bevat ook sites zonder "
             "Nederlandse vergunning. A_b365 en B gebruiken alleen bet365.",
             "K_kunstgras en K_gras zetten blind op de thuisploeg in de seizoenen uit config.KUNSTGRAS: "
             "vergelijk die twee rijen om te zien of kunstgras-thuisvoordeel onderschat werd.", "",
             "| Strategie | Bets | Winst (units) | ROI | 95%-marge ROI | Gem. CLV | Slotkoers verslagen |",
             "|---|---|---|---|---|---|---|"]
    for s, items in sorted(groups.items()):
        a = agg(items)
        cp = "" if a["clv_positief"] is None else f"{a['clv_positief']:.0%}"
        lines.append(f"| {s} | {a['bets']} | {a['winst']:+.1f} | {pct(a['roi'])} | ±{a['roi_marge95']:.1%} | "
                     f"{pct(a['gem_clv'])} | {cp} |")
    (OUT / "samenvatting.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    with open(OUT / "per_competitie.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["strategie", "competitie", "bets", "winst", "roi", "gem_clv"])
        for (s, c), items in sorted(per_comp.items()):
            a = agg(items)
            w.writerow([s, c, a["bets"], a["winst"], round(a["roi"], 4),
                        "" if a["gem_clv"] is None else round(a["gem_clv"], 4)])
    print("\n".join(lines))


if __name__ == "__main__":
    main(sys.argv[1:] or ["2324", "2425", "2526"])
