"""Schaduwmeting (winstplan v2.0): elke kandidaat die de code vindt, telt als papieren bet.

Het logboek krijgt maar een paar A-bets per week, te weinig voor de stop- en doorregels. Deze
meting telt daarom elke kandidaat van A, L, F en I uit data/candidates.csv mee, de eerste keer dat
hij opduikt (per wedstrijd en strategie één keer, net als in het logboek), tegen de beste
Nederlandse odd op dat moment. Na de wedstrijd komt de eerlijke Pinnacle-slotkoers erbij
(data/closing.csv) en dan:

    CLV               = odd / eerlijke slotodd - 1
    CLV gecorrigeerd  = odd x (eerlijke slotkans + favoriet-longshot-correctie) - 1   (alleen 1X2)

Bestanden:
- data/schaduw_open.csv   wacht nog op een slotkoers (zonder slotkoers na 7 dagen: vervalt)
- data/schaduw.csv        afgerekende metingen
- data/schaduw.md         per strategie: aantal, gemiddelde (gecorrigeerde) CLV, 95%-marge, oordeel
"""

import csv
import json
import math
from datetime import datetime, timedelta, timezone

import config
from compute import flb

OPEN = config.DATA / "schaduw_open.csv"
DONE = config.DATA / "schaduw.csv"
STRATS = ["A", "L", "F", "I"]
OFIELDS = ["gezien", "fixtureId", "start_utc", "competitie", "thuis", "uit", "strategie", "markt",
           "keuze", "odds", "site", "eerlijke_kans", "ev"]
DFIELDS = OFIELDS + ["eerlijke_slotodds", "clv", "clv_gecorrigeerd"]


def read_csv(p):
    if not p.exists():
        return []
    with open(p, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def write_csv(p, fields, rows):
    with open(p, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def parse_t(s):
    if len(s) == 16 and s.endswith("Z") and "T" in s:  # 2026-12-08T2223Z
        return datetime.strptime(s, "%Y-%m-%dT%H%MZ").replace(tzinfo=timezone.utc)
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def slot(closing, fid, markt, keuze):
    """Eerlijke slotodd en de slotkans voor de correctie (None als die niet bestaat)."""
    p = closing.get(fid)
    if not p:
        return None, None
    if markt in ("1X2", "12"):
        q = p.get(keuze)
        return (1 / q, q) if q else (None, None)
    if markt == "DC" and all(k in p for k in ("1", "X", "2")):
        q = sum(p[k] for k in keuze)
        return 1 / q, None
    if markt == "DNB" and all(k in p for k in ("1", "X", "2")):
        return (1 - p["X"]) / p[keuze], None
    return None, None


def oordeel(xs, schaduw=False):
    n = len(xs)
    pre = "schaduw · " if schaduw else ""
    if n < 100:
        return f"{pre}meten ({n}/100)", None, None
    mean = sum(xs) / n
    sd = math.sqrt(sum((x - mean) ** 2 for x in xs) / (n - 1))
    m = 1.96 * sd / math.sqrt(n)
    if mean + m < 0:
        v = "stop"
    elif n >= 200 and mean - m > 0:
        v = "bewezen"
    elif n >= 400:
        v = "stop: onbeslist"
    else:
        v = "meten"
    return pre + v, mean, m


def main():
    snap = config.DATA / "odds" / "latest.json"
    taken = json.loads(snap.read_text()).get("taken", "") if snap.exists() else ""
    open_rows = read_csv(OPEN)
    done_rows = read_csv(DONE)
    seen = {(r["fixtureId"], r["strategie"]) for r in open_rows + done_rows}

    # 1. Nieuwe kandidaten van deze run (alleen met een verse momentopname van de NL-sites).
    added = 0
    for c in read_csv(config.DATA / "candidates.csv"):
        if c.get("controle_nodig") == "ja" or not c.get("beste_nl_odds"):
            continue
        for s in (c.get("strategieen") or "").split("+"):
            if s not in STRATS or (c["fixtureId"], s) in seen:
                continue
            seen.add((c["fixtureId"], s))
            open_rows.append({"gezien": taken, "fixtureId": c["fixtureId"], "start_utc": c["start_utc"],
                              "competitie": c["competitie"], "thuis": c["thuis"], "uit": c["uit"],
                              "strategie": s, "markt": c["markt"], "keuze": c["keuze"],
                              "odds": c["beste_nl_odds"], "site": c["beste_nl_site"],
                              "eerlijke_kans": c["eerlijke_kans"],
                              "ev": c.get("ev_gecorrigeerd") or c.get("ev_A")})
            added += 1

    # 2. Afrekenen tegen de eerlijke Pinnacle-slotkoers.
    closing = {}
    for r in read_csv(config.DATA / "closing.csv"):
        if r.get("eerlijke_slotkans"):
            closing.setdefault(r["fixtureId"], {})[r["keuze"]] = float(r["eerlijke_slotkans"])
    now = datetime.now(timezone.utc)
    still_open, settled, expired = [], 0, 0
    for r in open_rows:
        so, sp = slot(closing, r["fixtureId"], r["markt"], r["keuze"])
        if so:
            odds = float(r["odds"])
            clv = odds / so - 1
            corr = odds * flb(sp) - 1 if (sp is not None and r["markt"] == "1X2") else clv
            done_rows.append({**r, "eerlijke_slotodds": round(so, 3), "clv": round(clv, 4),
                              "clv_gecorrigeerd": round(corr, 4)})
            settled += 1
        elif r.get("start_utc") and parse_t(r["start_utc"]) < now - timedelta(days=7):
            expired += 1  # geen slotkoers te vinden (bv. over/onder): telt niet mee
        else:
            still_open.append(r)
    write_csv(OPEN, OFIELDS, still_open)
    write_csv(DONE, DFIELDS, done_rows)

    # 3. Samenvatting met dezelfde stop- en doorregels als het logboek.
    lines = ["# Schaduwmeting: alle kandidaten van de code", "",
             "Elke kandidaat telt één keer per wedstrijd en strategie, tegen de beste Nederlandse odd op het",
             "moment van de momentopname. Gemeten tegen de eerlijke Pinnacle-slotkoers; voor 1X2 ook na de",
             "favoriet-longshot-correctie. Oordeel: na 100 metingen stop als de gecorrigeerde CLV met marge",
             "onder nul blijft; na 200 bewezen als hij met marge boven nul ligt; na 400 zonder besluit: stop.",
             "L is schaduw (speelt nooit mee).", "",
             f"Bijgewerkt: {now.strftime('%Y-%m-%d %H:%M')} UTC. Open: {len(still_open)}, afgerekend: {len(done_rows)}.", "",
             "| Strategie | Metingen | Gem. CLV | Gecorr. CLV | Marge (95%) | Oordeel |",
             "|---|---|---|---|---|---|"]
    for s in STRATS:
        rows = [r for r in done_rows if r["strategie"] == s]
        xs = [float(r["clv_gecorrigeerd"]) for r in rows]
        raw = [float(r["clv"]) for r in rows]
        v, _, m = oordeel(xs, schaduw=(s == "L"))
        gem = f"{sum(raw) / len(raw):+.1%}" if raw else ""
        gec = f"{sum(xs) / len(xs):+.1%}" if xs else ""
        marge = f"±{m:.1%}" if m is not None else ""
        lines.append(f"| {s} | {len(rows)} | {gem} | {gec} | {marge} | {v} |")
    (config.DATA / "schaduw.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"schaduw: {added} nieuw, {settled} afgerekend, {expired} vervallen, {len(still_open)} open")


if __name__ == "__main__":
    main()
