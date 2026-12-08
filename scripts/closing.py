"""Legt de slotkoers (laatste Pinnacle-odd voor de aftrap) vast van afgelopen wedstrijden.

Gebruikt /historical-odds: kost geen quotum, maar mag maar 1 keer per 5 seconden,
en werkt op het gratis plan alleen voor afgelopen wedstrijden.
Schrijft data/closing.csv (aangevuld, nooit overschreven).
"""

import csv
import json
from datetime import datetime, timedelta, timezone

import config
import oddspapi
from compute import SELECTIONS, no_vig

CLOSING = config.DATA / "closing.csv"
FIELDS = ["fixtureId", "start_utc", "thuis", "uit", "markt", "keuze",
          "slot_odds_pinnacle", "eerlijke_slotkans", "eerlijke_slotodds"]
MAX_PER_RUN = 200


def parse_t(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def last_before(entries, start):
    best = None
    for e in entries or []:
        t = parse_t(e["createdAt"])
        if t <= start and (best is None or t > parse_t(best["createdAt"])):
            best = e
    return best


def main():
    done = set()
    if CLOSING.exists():
        with open(CLOSING, newline="", encoding="utf-8") as fh:
            done = {r["fixtureId"] for r in csv.DictReader(fh)}

    # Alle wedstrijden uit de bewaarde momentopnames.
    fixtures = {}
    for p in sorted((config.DATA / "odds").glob("20*.json")):
        for fx in json.loads(p.read_text())["fixtures"]:
            fixtures[fx["fixtureId"]] = fx
    now = datetime.now(timezone.utc)
    todo = [fx for fid, fx in fixtures.items()
            if fid not in done and fx.get("start") and parse_t(fx["start"]) < now - timedelta(hours=3)]
    todo.sort(key=lambda fx: fx["start"])

    new_rows = []
    for fx in todo[:MAX_PER_RUN]:
        try:
            data = oddspapi.get("/historical-odds", {"fixtureId": fx["fixtureId"],
                                                     "bookmakers": config.SHARP_BOOK},
                                costs_quota=False, min_gap=5.2)
        except Exception as e:
            print("mislukt", fx["fixtureId"], e)
            continue
        start = parse_t(fx["start"])
        markets = ((data.get("bookmakers") or {}).get(config.SHARP_BOOK) or {}).get("markets") or {}
        mk_names = ["12"] if fx["sport"] == "darts" else ["1X2"]
        for market in mk_names:
            m = markets.get(config.MARKET_1X2) if market == "1X2" else None
            if market == "12":  # darts: eerste markt met 2 uitkomsten
                m = next((x for x in markets.values() if len(x.get("outcomes") or {}) == 2), None)
            if not m:
                continue
            outs = list((m.get("outcomes") or {}).items())
            prices = {}
            for idx, (oid, o) in enumerate(outs):
                sel = config.OUTCOMES_1X2.get(oid) if market == "1X2" else ("1" if idx == 0 else "2")
                e = last_before(((o.get("players") or {}).get("0")), start)
                if sel and e:
                    prices[sel] = float(e["price"])
            fair = no_vig(prices) if set(prices) == set(SELECTIONS[market]) else None
            for sel, price in prices.items():
                new_rows.append({
                    "fixtureId": fx["fixtureId"], "start_utc": fx["start"], "thuis": fx["home"],
                    "uit": fx["away"], "markt": market, "keuze": sel, "slot_odds_pinnacle": price,
                    "eerlijke_slotkans": round(fair[sel], 4) if fair else "",
                    "eerlijke_slotodds": round(1 / fair[sel], 3) if fair else "",
                })
        if not markets and start < now - timedelta(days=2):
            # Na 2 dagen nog niets: markeren als gedaan, zodat we hem niet blijven proberen.
            new_rows.append({k: "" for k in FIELDS} | {"fixtureId": fx["fixtureId"],
                                                       "start_utc": fx["start"],
                                                       "thuis": fx["home"], "uit": fx["away"]})

    exists = CLOSING.exists()
    with open(CLOSING, "a", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS)
        if not exists:
            w.writeheader()
        w.writerows(new_rows)
    print(f"{len(todo)} te doen, {len(new_rows)} regels toegevoegd")


if __name__ == "__main__":
    main()
