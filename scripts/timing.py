"""Timing: op welk moment geven de Nederlandse sites de beste odd, vergeleken met de slotkoers?

Leest data/odds_history.csv (beste NL-odd per keuze per momentopname, van fetch_odds.py) en
data/closing.csv (eerlijke Pinnacle-slotodds). Voor elke afgelopen wedstrijd wordt elke
momentopname een punt: CLV = odd / eerlijke slotodds - 1, met hoeveel uur voor de aftrap en
op welke weekdag die odd er stond. De punten gaan naar data/timing_points.csv; de verwerkte
regels verdwijnen uit odds_history.csv, zodat dat bestand klein blijft.

Schrijft data/timing.csv en data/timing.md: per competitie het moment met de hoogste
gemiddelde CLV. Zo leert de bot wanneer hij een tip moet sturen.
"""

import csv
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import config

HISTORY = config.DATA / "odds_history.csv"
POINTS = config.DATA / "timing_points.csv"
AMS = ZoneInfo("Europe/Amsterdam")
DAGEN = ["ma", "di", "wo", "do", "vr", "za", "zo"]
BUCKETS = [(0, 6, "minder dan 6 uur vooraf"), (6, 24, "6 tot 24 uur vooraf"),
           (24, 48, "1 tot 2 dagen vooraf"), (48, 96, "2 tot 4 dagen vooraf"),
           (96, 10_000, "4 dagen of meer vooraf")]
PFIELDS = ["fixtureId", "competitie", "keuze", "taken", "uur_vooraf", "moment", "weekdag",
           "odds", "site", "eerlijke_slotodds", "clv"]


def parse_t(s):
    if "T" in s and len(s) == 16 and s.endswith("Z"):  # 2026-12-08T1541Z
        return datetime.strptime(s, "%Y-%m-%dT%H%MZ").replace(tzinfo=timezone.utc)
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def read_csv(p):
    if not p.exists():
        return []
    with open(p, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def main():
    closing = {}
    for r in read_csv(config.DATA / "closing.csv"):
        if r.get("markt") == "1X2" and r.get("eerlijke_slotodds"):
            closing[(r["fixtureId"], r["keuze"])] = float(r["eerlijke_slotodds"])

    now = datetime.now(timezone.utc)
    keep, points = [], []
    for r in read_csv(HISTORY):
        start = parse_t(r["start_utc"]) if r.get("start_utc") else None
        key = (r["fixtureId"], r["keuze"])
        if start is None:
            continue
        if key not in closing:
            # Nog geen slotkoers: bewaren, behalve als het al meer dan 7 dagen geleden is.
            if start > now - timedelta(days=7):
                keep.append(r)
            continue
        taken = parse_t(r["taken"])
        hours = (start - taken).total_seconds() / 3600
        if hours < 0:
            continue
        moment = next(lbl for lo, hi, lbl in BUCKETS if lo <= hours < hi)
        odds = float(r["beste_nl_odds"])
        points.append({"fixtureId": r["fixtureId"], "competitie": r["competitie"], "keuze": r["keuze"],
                       "taken": r["taken"], "uur_vooraf": round(hours, 1), "moment": moment,
                       "weekdag": DAGEN[taken.astimezone(AMS).weekday()], "odds": odds, "site": r["site"],
                       "eerlijke_slotodds": closing[key], "clv": round(odds / closing[key] - 1, 4)})

    if HISTORY.exists():
        with open(HISTORY, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=["taken", "fixtureId", "start_utc", "competitie", "keuze",
                                               "beste_nl_odds", "site"])
            w.writeheader()
            w.writerows(keep)
    exists = POINTS.exists()
    with open(POINTS, "a", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=PFIELDS)
        if not exists:
            w.writeheader()
        w.writerows(points)

    allp = read_csv(POINTS)
    agg = defaultdict(list)
    for p in allp:
        clv = float(p["clv"])
        for comp in (p["competitie"], "Alle competities"):
            agg[(comp, "moment", p["moment"])].append(clv)
            agg[(comp, "weekdag", p["weekdag"])].append(clv)
    with open(config.DATA / "timing.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["competitie", "soort", "waarde", "punten", "gem_clv", "aandeel_positief"])
        for (comp, kind, val), xs in sorted(agg.items()):
            w.writerow([comp, kind, val, len(xs), round(sum(xs) / len(xs), 4),
                        round(sum(x > 0 for x in xs) / len(xs), 3)])

    lines = ["# Timing: wanneer staan de Nederlandse odds het hoogst?", "",
             "CLV van de beste Nederlandse odd op elk moment, tegen de eerlijke slotkoers.",
             "Alleen momenten met minstens 30 punten tellen mee.", "",
             "| Competitie | Beste moment | Gem. CLV | Beste dag | Gem. CLV |", "|---|---|---|---|---|"]
    comps = sorted({k[0] for k in agg}, key=lambda c: (c != "Alle competities", c))
    for comp in comps:
        def best(kind):
            opts = [(v, xs) for (c, k, v), xs in agg.items() if c == comp and k == kind and len(xs) >= 30]
            if not opts:
                return "te weinig data", ""
            v, xs = max(opts, key=lambda o: sum(o[1]) / len(o[1]))
            return v, f"{sum(xs) / len(xs):+.1%}"
        m, mc = best("moment")
        d, dc = best("weekdag")
        lines.append(f"| {comp} | {m} | {mc} | {d} | {dc} |")
    (config.DATA / "timing.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{len(points)} nieuwe timingpunten, {len(allp)} totaal, {len(keep)} regels wachten op een slotkoers")


if __name__ == "__main__":
    main()
