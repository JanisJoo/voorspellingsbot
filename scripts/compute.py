"""Rekent strategie A (prijsjager) en B (model) uit op de laatste odds-momentopname.

Schrijft:
- data/markets.csv      alle wedstrijden/markten: eerlijke kans, beste NL-odd, EV (voor C, E, M en Controle)
- data/candidates.csv   alleen de keuzes die A, B, F, I of L volgens de regels zouden spelen,
                        met per keuze een ondergrens (laagste odd met nog 2% EV) en signalen
- data/surebets.csv     surebets tussen Nederlandse sites (S), met de inzetverdeling per uitkomst
- data/predictions.csv  voor elke voetbalwedstrijd de eigen modelkans en de eerlijke marktkans
                        (voor de Brier-vergelijking "bot tegen markt")
- data/summary.md       kort overzicht voor mensen
"""

import csv
import json
import math
import re
import unicodedata
from datetime import datetime
from difflib import SequenceMatcher

import config

FD_DIR = config.DATA / "fd"
NL = config.NL_BOOKS + config.EXTRA_NL_BOOKS

ALIASES = {
    "manchester united": "man united", "manchester city": "man city",
    "nottingham forest": "nottm forest", "wolverhampton": "wolves",
    "paris saint germain": "paris sg", "borussia dortmund": "dortmund",
    "borussia monchengladbach": "mgladbach", "eintracht frankfurt": "ein frankfurt",
    "athletic bilbao": "ath bilbao", "atletico madrid": "ath madrid",
    "real sociedad": "sociedad", "inter milano": "inter", "ac milan": "milan",
    "sheffield united": "sheffield united", "west bromwich albion": "west brom",
    "queens park rangers": "qpr", "psv eindhoven": "psv eindhoven",
}


# ---------- hulpfuncties ----------

def norm(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    s = re.sub(r"[^a-z0-9 ]", " ", s)
    s = re.sub(r"\b(fc|afc|cf|sc|sv|ac|as|ssc|1|calcio|club|de)\b", " ", s)
    s = " ".join(s.split())
    return ALIASES.get(s, s)


def no_vig(prices):
    """Eerlijke kansen uit een volledige set odds (marge er naar verhouding uit)."""
    if not prices or any(p <= 1 for p in prices.values()):
        return None
    inv = {k: 1 / v for k, v in prices.items()}
    tot = sum(inv.values())
    if not (1.0 <= tot <= 1.25):
        return None
    return {k: v / tot for k, v in inv.items()}


ROW_FIELDS = ["fixtureId", "start_utc", "sport", "competitie", "thuis", "uit", "markt", "keuze",
              "eerlijke_kans", "kans_gecorrigeerd", "bron_eerlijk", "beste_nl_odds", "beste_nl_site",
              "ev_A", "ev_gecorrigeerd", "model_kans",
              "mix_kans_B", "ev_B", "controle_nodig", "beweging_pinnacle", "strategieen", "ondergrens",
              "signalen", "eigen_1x2_eerlijke_odd"]

SELECTIONS = {"1X2": ["1", "X", "2"], "OU2.5": ["over", "under"], "12": ["1", "2"]}


def fair_probs(fx, market):
    sel = SELECTIONS[market]
    sharp = fx["odds"].get(config.SHARP_BOOK, {}).get(market)
    if sharp and all(s in sharp for s in sel):
        f = no_vig({s: sharp[s] for s in sel})
        if f:
            return f, "Pinnacle"
    # Terugval: gemiddelde van de eerlijke kansen per site.
    fs = []
    for book, mk in fx["odds"].items():
        m = mk.get(market)
        if m and all(s in m for s in sel):
            f = no_vig({s: m[s] for s in sel})
            if f:
                fs.append(f)
    if len(fs) >= 2:
        return {s: sum(f[s] for f in fs) / len(fs) for s in sel}, f"consensus van {len(fs)} sites"
    return None, None


def flb(p):
    """Gecorrigeerde kans: eerlijke kans plus de favoriet-longshot-correctie van zijn klasse."""
    c = 0.0
    for lo, corr in config.FLB_CORRECTIE:
        if p >= lo:
            c = corr
    return min(max(p + c, 0.001), 0.999)


def ondergrens(p, extra=0.0):
    """Laagste odd waarbij een keuze met kans p nog ONDERGRENS_EV verwachte winst heeft.
    extra = kans op terugbetaling (draw no bet: de kans op gelijkspel)."""
    if not p or p <= 0:
        return ""
    return math.ceil((1 + config.ONDERGRENS_EV - extra) / p * 100) / 100


def derived_fair(f1x2):
    """Eerlijke kansen voor dubbele kans en draw no bet uit de eerlijke 1X2."""
    p1, px, p2 = f1x2["1"], f1x2["X"], f1x2["2"]
    return {"DC": {"1X": p1 + px, "12": p1 + p2, "X2": px + p2},
            "DNB": {"1": p1, "2": p2}, "_draw": px}


def implied_from_own_1x2(fx, book, market, sel):
    """De eerlijke odd voor deze keuze volgens de eigen 1X2 van dezelfde site (marge eruit).
    Is de odd van de site hoger dan dit getal, dan spreekt de site zichzelf tegen."""
    m = fx["odds"].get(book, {}).get("1X2")
    if not m or not all(k in m for k in ("1", "X", "2")):
        return None
    q = {k: 1 / v for k, v in m.items()}
    tot = sum(q.values())
    if market == "DC":
        a, b = {"1X": ("1", "X"), "12": ("1", "2"), "X2": ("X", "2")}[sel]
        return round(tot / (q[a] + q[b]), 3)
    other = "2" if sel == "1" else "1"
    return round((q[sel] + q[other]) / q[sel], 3)


SURE_MARKETS = {"1X2": ["1", "X", "2"], "OU2.5": ["over", "under"], "DNB": ["1", "2"], "12": ["1", "2"]}


def find_surebets(fx):
    """S: de beste Nederlandse odds per uitkomst (van minstens twee verschillende sites) samen
    onder 100% = winst op elke uitslag. Bij draw no bet geeft een gelijkspel de inzet terug."""
    out = []
    for market, sels in SURE_MARKETS.items():
        best = {}
        for sel in sels:
            odds, book = best_nl(fx, market, sel)
            if not odds:
                break
            best[sel] = (odds, book)
        if len(best) != len(sels) or len({b for _, b in best.values()}) < 2:
            continue
        total = sum(1 / o for o, _ in best.values())
        if total >= 1:
            continue
        fair, _ = fair_probs(fx, market) if market in SELECTIONS else (None, None)
        dev = (max(o * fair[sel] - 1 for sel, (o, _) in best.items()) if fair else None)
        out.append({
            "fixtureId": fx["fixtureId"], "start_utc": fx["start"], "competitie": fx["tournament"],
            "thuis": fx["home"], "uit": fx["away"], "markt": market,
            "winst_pct": round((1 / total - 1) * 100, 2),
            "benen": " | ".join(f"{sel} @ {o} {b}" for sel, (o, b) in best.items()),
            "inzetverdeling": " | ".join(f"{sel} {(1 / o) / total:.1%}" for sel, (o, _) in best.items()),
            "max_afwijking_eerlijk": "" if dev is None else round(dev * 100, 1),
        })
    return out


def best_nl(fx, market, sel):
    best, book = None, None
    for b in NL:
        p = fx["odds"].get(b, {}).get(market, {}).get(sel)
        if p and (best is None or p > best):
            best, book = p, b
    return best, book


# ---------- model B: Poisson op doelpunten ----------

TRAINED = config.DATA / "training" / "aanbevolen.json"
ADVICE = json.loads(TRAINED.read_text()) if TRAINED.exists() else {}
_m = ADVICE.get("model", {})
HALF_LIFE = _m.get("halfwaardetijd_dagen") or 100_000
SHRINK = _m.get("krimp", 6)
ALPHA = _m.get("aandeel_doelpunten", 1.0)


EV_B = ADVICE.get("B", {}).get("ev_min", config.EV_B)
B_MAX_GAP = ADVICE.get("B", {}).get("max_afwijking", config.B_MAX_GAP)


def b_weight(div):
    """Gewicht van het model in strategie B. Uit de training als die er is (0 = B uit)."""
    if "B" in ADVICE:
        return ADVICE["B"]["gewicht_per_divisie"].get(div, 0.0)
    return config.B_MODEL_WEIGHT


def load_division(div):
    rows = []
    for season in (config.FD_SEASON, config.FD_PREV_SEASON):
        p = FD_DIR / f"{season}_{div}.csv"
        if not p.exists():
            continue
        with open(p, newline="", encoding="latin-1") as fh:
            for r in csv.DictReader(fh):
                r = {k.lstrip("\ufeff"): v for k, v in r.items() if k}
                try:
                    d = None
                    for fmt in ("%d/%m/%Y", "%d/%m/%y"):
                        try:
                            d = datetime.strptime(r["Date"], fmt)
                            break
                        except ValueError:
                            pass
                    if d is None:
                        continue
                    hst = int(r["HST"]) if r.get("HST") not in (None, "") else None
                    ast_ = int(r["AST"]) if r.get("AST") not in (None, "") else None
                    rows.append((r["HomeTeam"], r["AwayTeam"], int(r["FTHG"]), int(r["FTAG"]), d, hst, ast_))
                except (KeyError, ValueError, TypeError):
                    continue
    return rows


class Model:
    """Poisson op 'doelpunten': een mix van echte doelpunten en schoten op doel x omzetting,
    met oude wedstrijden die langzaam minder meetellen (instellingen uit de training)."""

    def __init__(self, rows, shrink=None):
        shrink = SHRINK if shrink is None else shrink
        self.ok = len(rows) >= 40
        if not self.ok:
            return
        last = max(r[4] for r in rows)
        w = [0.5 ** ((last - r[4]).days / HALF_LIFE) for r in rows]
        sot = [(i, r) for i, r in enumerate(rows) if r[5] is not None and r[6] is not None]
        conv = None
        if ALPHA < 1.0 and len(sot) >= 40:
            conv = (sum(w[i] * (r[2] + r[3]) for i, r in sot) /
                    max(sum(w[i] * (r[5] + r[6]) for i, r in sot), 1e-9))
        games = []
        for i, (h, a, hg, ag, d, hst, ast_) in enumerate(rows):
            if conv is not None and hst is not None and ast_ is not None:
                hg = ALPHA * hg + (1 - ALPHA) * conv * hst
                ag = ALPHA * ag + (1 - ALPHA) * conv * ast_
            games.append((h, a, hg, ag, w[i]))
        wsum = sum(g[4] for g in games)
        self.avg_h = sum(g[2] * g[4] for g in games) / wsum
        self.avg_a = sum(g[3] * g[4] for g in games) / wsum
        stats = {}
        for h, a, hg, ag, wt in games:
            for team, scored, conceded, exp_s, exp_c in (
                    (h, hg, ag, self.avg_h, self.avg_a), (a, ag, hg, self.avg_a, self.avg_h)):
                st = stats.setdefault(team, [0.0, 0.0, 0.0, 0.0, 0.0])
                st[0] += wt * scored; st[1] += wt * exp_s
                st[2] += wt * conceded; st[3] += wt * exp_c; st[4] += wt
        self.att, self.dfn = {}, {}
        for t, (sc, es, co, ec, n) in stats.items():
            self.att[t] = (sc + shrink) / (es + shrink)
            self.dfn[t] = (co + shrink) / (ec + shrink)
        self.names = {norm(t): t for t in stats}

    def team(self, name):
        n = norm(name)
        if n in self.names:
            return self.names[n]
        best, score = None, 0.0
        for k, t in self.names.items():
            sc = SequenceMatcher(None, n, k).ratio()
            if n and (n in k or k in n):
                sc = max(sc, 0.9)
            if sc > score:
                best, score = t, sc
        return best if score >= 0.8 else None

    def probs(self, home, away):
        h, a = self.team(home), self.team(away)
        if not h or not a:
            return None
        lh = self.avg_h * self.att[h] * self.dfn[a]
        la = self.avg_a * self.att[a] * self.dfn[h]
        ph = [math.exp(-lh) * lh ** k / math.factorial(k) for k in range(11)]
        pa = [math.exp(-la) * la ** k / math.factorial(k) for k in range(11)]
        p1 = px = p2 = over = 0.0
        for i in range(11):
            for j in range(11):
                p = ph[i] * pa[j]
                if i > j: p1 += p
                elif i == j: px += p
                else: p2 += p
                if i + j > 2: over += p
        tot = p1 + px + p2
        return {"1X2": {"1": p1 / tot, "X": px / tot, "2": p2 / tot},
                "OU2.5": {"over": over / tot, "under": 1 - over / tot},
                "teams": (h, a), "xg": (round(lh, 2), round(la, 2))}


# ---------- hoofdprogramma ----------

def previous_fair():
    """Eerlijke Pinnacle-kansen uit de vorige momentopname (voor strategie F)."""
    snaps = sorted((config.DATA / "odds").glob("20*.json"))
    if len(snaps) < 2:
        return {}
    prev = json.loads(snaps[-2].read_text())
    out = {}
    for fx in prev["fixtures"]:
        for market in SELECTIONS:
            sharp = fx["odds"].get(config.SHARP_BOOK, {}).get(market)
            if sharp and all(x in sharp for x in SELECTIONS[market]):
                nv = no_vig({x: sharp[x] for x in SELECTIONS[market]})
                if nv:
                    for sel, pr in nv.items():
                        out[(fx["fixtureId"], market, sel)] = pr
    return out


def main():
    snap = json.loads((config.DATA / "odds" / "latest.json").read_text())
    prev = previous_fair()
    tinfo = json.loads((config.DATA / "tournaments.json").read_text())
    fd_of = {t["id"]: t.get("fd") for t in tinfo["voetbal"]}
    models = {}

    rows, cands, preds, sures = [], [], [], []
    for fx in snap["fixtures"]:
        sures.extend(find_surebets(fx))
        div = fd_of.get(fx["tournamentId"])
        if div and div not in models:
            models[div] = Model(load_division(div))
        mp = None
        if div and models[div].ok:
            mp = models[div].probs(fx["home"], fx["away"])
        markets = ["12"] if fx["sport"] == "darts" else ["1X2", "OU2.5"]
        for market in markets:
            fair, fair_src = fair_probs(fx, market)
            if not fair:
                continue
            for sel in SELECTIONS[market]:
                odds, book = best_nl(fx, market, sel)
                if not odds:
                    continue
                fp = fair[sel]
                # Correctie alleen waar hij gemeten is: 1X2-uitkomsten in het voetbal.
                pc = flb(fp) if market == "1X2" else fp
                ev_a = fp * odds - 1
                ev_c = pc * odds - 1
                check = ev_a > config.ODDS_SANITY_MAX_DEV
                row = {
                    "fixtureId": fx["fixtureId"], "start_utc": fx["start"], "sport": fx["sport"],
                    "competitie": fx["tournament"], "thuis": fx["home"], "uit": fx["away"],
                    "markt": market, "keuze": sel, "eerlijke_kans": round(fp, 4),
                    "kans_gecorrigeerd": round(pc, 4), "bron_eerlijk": fair_src,
                    "beste_nl_odds": odds, "beste_nl_site": book,
                    "ev_A": round(ev_a, 4), "ev_gecorrigeerd": round(ev_c, 4),
                    "model_kans": "", "mix_kans_B": "", "ev_B": "",
                    "controle_nodig": "ja" if check else "", "beweging_pinnacle": "",
                    "strategieen": "", "ondergrens": ondergrens(pc), "signalen": "",
                    "eigen_1x2_eerlijke_odd": "",
                }
                strat = []
                # A (v2.0): alleen onder A_MAX_ODDS, met de gecorrigeerde kans.
                if odds < config.A_MAX_ODDS and ev_c >= config.EV_A and not check:
                    strat.append("A")
                # L (schaduw): de oude A-regel op hogere odds, om te blijven meten wat we laten liggen.
                if odds >= config.A_MAX_ODDS and ev_a >= config.EV_L and not check:
                    strat.append("L")
                # F: Pinnacle beweegt richting deze uitkomst, de NL-site loopt nog achter.
                before = prev.get((fx["fixtureId"], market, sel))
                if before is not None and fair_src == "Pinnacle":
                    move = fp - before
                    row["beweging_pinnacle"] = round(move, 4)
                    if (move >= config.F_MIN_MOVE and ev_c >= config.EV_F and not check
                            and odds < config.MAX_ODDS_OVERIG):
                        strat.append("F")
                        row["signalen"] = "MOV"
                if mp and market in mp:
                    m = mp[market][sel]
                    row["model_kans"] = round(m, 4)
                    wb = b_weight(div)
                    if wb > 0 and abs(m - fp) <= B_MAX_GAP:
                        mix = wb * m + (1 - wb) * fp
                        row["mix_kans_B"] = round(mix, 4)
                        row["ev_B"] = round(mix * odds - 1, 4)
                        if mix * odds - 1 >= EV_B and not check:
                            strat.append("B")
                            if strat == ["B"]:
                                row["ondergrens"] = ondergrens(mix)
                row["strategieen"] = "+".join(strat)
                rows.append(row)
                if strat or check:
                    cands.append(row)

        if fx["sport"] != "voetbal":
            continue
        fair1x2, fair_src = fair_probs(fx, "1X2")
        if not fair1x2:
            continue
        # Voorspelling voor "bot tegen markt": eigen model (zonder markt) naast de eerlijke marktkans.
        if mp:
            preds.append({"fixtureId": fx["fixtureId"], "start_utc": fx["start"],
                          "competitie": fx["tournament"], "thuis": fx["home"], "uit": fx["away"],
                          "bot_1": round(mp["1X2"]["1"], 4), "bot_X": round(mp["1X2"]["X"], 4),
                          "bot_2": round(mp["1X2"]["2"], 4),
                          "markt_1": round(fair1x2["1"], 4), "markt_X": round(fair1x2["X"], 4),
                          "markt_2": round(fair1x2["2"], 4), "bron_markt": fair_src,
                          "bron_bot": f"Poisson ({ALPHA:.0%} doelpunten, {1 - ALPHA:.0%} schoten op doel; getraind)"})
        # Strategie I: dubbele kans en draw no bet tegen de eerlijke kans uit de 1X2.
        dfair = derived_fair(fair1x2)
        for market in ("DC", "DNB"):
            for sel, fp in dfair[market].items():
                odds, book = best_nl(fx, market, sel)
                if not odds:
                    continue
                draw_back = dfair["_draw"] if market == "DNB" else 0.0
                ev = fp * odds + draw_back - 1
                check = ev > config.ODDS_SANITY_MAX_DEV
                row = dict.fromkeys(ROW_FIELDS, "")
                row.update({
                    "fixtureId": fx["fixtureId"], "start_utc": fx["start"], "sport": fx["sport"],
                    "competitie": fx["tournament"], "thuis": fx["home"], "uit": fx["away"],
                    "markt": market, "keuze": sel, "eerlijke_kans": round(fp, 4),
                    "bron_eerlijk": fair_src, "beste_nl_odds": odds, "beste_nl_site": book,
                    "ev_A": round(ev, 4), "controle_nodig": "ja" if check else "",
                    "kans_gecorrigeerd": round(fp, 4), "ev_gecorrigeerd": round(ev, 4),
                    "strategieen": "I" if (ev >= config.EV_I and not check and odds < config.MAX_ODDS_OVERIG) else "",
                    "ondergrens": ondergrens(fp, draw_back),
                    "signalen": "INC" if (ev >= config.EV_I and not check and odds < config.MAX_ODDS_OVERIG) else "",
                    "eigen_1x2_eerlijke_odd": implied_from_own_1x2(fx, book, market, sel) or "",
                })
                rows.append(row)
                if row["strategieen"] or check:
                    cands.append(row)

    fields = ROW_FIELDS
    for name, data in (("markets.csv", rows), ("candidates.csv", cands)):
        with open(config.DATA / name, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=fields)
            w.writeheader()
            w.writerows(data)
    sfields = ["fixtureId", "start_utc", "competitie", "thuis", "uit", "markt", "winst_pct", "benen",
               "inzetverdeling", "max_afwijking_eerlijk"]
    with open(config.DATA / "surebets.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=sfields)
        w.writeheader()
        w.writerows(sures)
    pfields = ["fixtureId", "start_utc", "competitie", "thuis", "uit", "bot_1", "bot_X", "bot_2",
               "markt_1", "markt_X", "markt_2", "bron_markt", "bron_bot"]
    with open(config.DATA / "predictions.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=pfields)
        w.writeheader()
        w.writerows(preds)

    n_a = sum("A" in c["strategieen"] for c in cands)
    n_b = sum("B" in c["strategieen"] for c in cands)
    n_f = sum("F" in c["strategieen"] for c in cands)
    n_i = sum("I" in c["strategieen"] for c in cands)
    n_l = sum("L" in c["strategieen"] for c in cands)
    n_check = sum(c["controle_nodig"] == "ja" for c in cands)
    lines = [f"# Odds-momentopname {snap['taken']}", "",
             f"- Wedstrijden: {len(snap['fixtures'])}, markten met eerlijke kans: {len(rows)}",
             f"- Kandidaten A (odd < {config.A_MAX_ODDS:.2f}, EV na correctie): {n_a}, B: {n_b}, F: {n_f}, I: {n_i}, "
             f"L (schaduw, longshots): {n_l}, controle nodig (odd >15% boven eerlijk): {n_check}",
             f"- Surebets tussen Nederlandse sites: {len(sures)}"
             + ("".join(f"\n  - {x['thuis']} - {x['uit']} ({x['markt']}): +{x['winst_pct']}% via {x['benen']}" for x in sures)),
             f"- Voorspellingen (bot tegen markt): {len(preds)}",
             f"- Sites: {', '.join(snap['books'])}", ""]
    if snap.get("errors"):
        lines += ["Fouten bij ophalen:", *[f"- {e}" for e in snap["errors"]], ""]
    lines += ["| Aanvang (UTC) | Wedstrijd | Markt | Keuze | Odd | Neem vanaf | Site | EV gecorr. | EV B | Strat. |",
              "|---|---|---|---|---|---|---|---|---|---|"]
    for c in sorted(cands, key=lambda c: ("L" in c["strategieen"], -(c["ev_gecorrigeerd"] or 0)))[:40]:
        lines.append(f"| {c['start_utc']} | {c['thuis']} - {c['uit']} | {c['markt']} | {c['keuze']} | "
                     f"{c['beste_nl_odds']} | {c['ondergrens']} | {c['beste_nl_site']} | {c['ev_gecorrigeerd']:.1%} | "
                     f"{c['ev_B'] if c['ev_B'] == '' else format(c['ev_B'], '.1%')} | "
                     f"{c['strategieen'] or 'check'} |")
    (config.DATA / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines[:6]))


if __name__ == "__main__":
    main()
