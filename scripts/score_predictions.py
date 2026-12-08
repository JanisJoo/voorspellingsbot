"""Bot tegen markt: bewaart de voorspellingen en rekent ze af met de Brier-score.

- Neemt data/predictions.csv (van compute.py) op in data/predictions_log.csv.
  Een wedstrijd die nog niet begonnen is, krijgt de nieuwste versie (dichter bij de aftrap
  is de markt scherper, dus dat is de eerlijkste vergelijking).
- Zoekt de uitslag op in de football-data-bestanden en rekent de Brier-score uit:
  (kans1 - uit1)^2 + (kansX - uitX)^2 + (kans2 - uit2)^2. Lager is beter; 0 is perfect.
- Schrijft data/brier.md: per competitie het gemiddelde van bot en markt.

Waar de bot over minstens 100 wedstrijden een lagere Brier haalt dan de markt, weet het
model daar iets wat de markt mist: daar mag strategie B het model zwaarder laten meetellen.
"""

import csv
import json
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from difflib import SequenceMatcher

import config
from compute import norm

LOG = config.DATA / "predictions_log.csv"
FIELDS = ["fixtureId", "start_utc", "competitie", "thuis", "uit", "bot_1", "bot_X", "bot_2",
          "markt_1", "markt_X", "markt_2", "bron_markt", "bron_bot", "vastgelegd",
          "uitslag", "brier_bot", "brier_markt"]


def parse_t(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def read_csv(p):
    if not p.exists():
        return []
    with open(p, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def brier(p1, px, p2, res):
    o = {"1": (1, 0, 0), "X": (0, 1, 0), "2": (0, 0, 1)}[res]
    return (p1 - o[0]) ** 2 + (px - o[1]) ** 2 + (p2 - o[2]) ** 2


def load_results():
    """{divisie: [(datum, thuis_norm, uit_norm, FTR)]} uit dit en vorig seizoen."""
    out = defaultdict(list)
    for season in (config.FD_SEASON, config.FD_PREV_SEASON):
        for p in (config.DATA / "fd").glob(f"{season}_*.csv"):
            div = p.stem.split("_", 1)[1]
            with open(p, newline="", encoding="latin-1") as fh:
                for r in csv.DictReader(fh):
                    if r.get("FTR") not in ("H", "D", "A"):
                        continue
                    d = None
                    for fmt in ("%d/%m/%Y", "%d/%m/%y"):
                        try:
                            d = datetime.strptime(r.get("Date", ""), fmt).date()
                            break
                        except ValueError:
                            pass
                    if d:
                        out[div].append((d, norm(r["HomeTeam"]), norm(r["AwayTeam"]),
                                         {"H": "1", "D": "X", "A": "2"}[r["FTR"]]))
    return out


def similar(a, b):
    if a and b and (a in b or b in a):
        return 0.9
    return SequenceMatcher(None, a, b).ratio()


def find_result(results, div, start, home, away):
    day = start.date()
    best, score = None, 0.0
    for d, h, a, res in results.get(div, []):
        if abs((d - day).days) > 1:
            continue
        s = min(similar(norm(home), h), similar(norm(away), a))
        if s > score:
            best, score = res, s
    return best if score >= 0.75 else None


def main():
    now = datetime.now(timezone.utc)
    log = {r["fixtureId"]: r for r in read_csv(LOG)}
    for r in read_csv(config.DATA / "predictions.csv"):
        old = log.get(r["fixtureId"])
        if old and (old.get("uitslag") or parse_t(old["start_utc"]) <= now):
            continue
        log[r["fixtureId"]] = {k: r.get(k, "") for k in FIELDS} | {
            "vastgelegd": now.strftime("%Y-%m-%dT%H:%MZ"), "uitslag": "", "brier_bot": "", "brier_markt": ""}

    tinfo = json.loads((config.DATA / "tournaments.json").read_text())
    fd_of = {t["name"]: t.get("fd") for t in tinfo["voetbal"]}
    results = load_results()
    scored = 0
    for r in log.values():
        if r["uitslag"] or not r["start_utc"]:
            continue
        start = parse_t(r["start_utc"])
        if start > now - timedelta(hours=3):
            continue
        div = fd_of.get(r["competitie"])
        res = find_result(results, div, start, r["thuis"], r["uit"]) if div else None
        if not res:
            continue
        r["uitslag"] = res
        r["brier_bot"] = round(brier(float(r["bot_1"]), float(r["bot_X"]), float(r["bot_2"]), res), 4)
        r["brier_markt"] = round(brier(float(r["markt_1"]), float(r["markt_X"]), float(r["markt_2"]), res), 4)
        scored += 1

    rows = sorted(log.values(), key=lambda r: r["start_utc"])
    with open(LOG, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)

    per = defaultdict(list)
    for r in rows:
        if r["brier_bot"] != "":
            per[r["competitie"]].append((float(r["brier_bot"]), float(r["brier_markt"])))
            per["Alle competities"].append((float(r["brier_bot"]), float(r["brier_markt"])))
    lines = ["# Bot tegen markt (Brier-score, lager is beter)", "",
             "| Competitie | Wedstrijden | Brier bot | Brier markt | Voorsprong bot |", "|---|---|---|---|---|"]
    for comp, xs in sorted(per.items(), key=lambda kv: (kv[0] != "Alle competities", -len(kv[1]))):
        b = sum(x[0] for x in xs) / len(xs)
        m = sum(x[1] for x in xs) / len(xs)
        flag = " (model mag zwaarder)" if len(xs) >= 100 and b < m else ""
        lines.append(f"| {comp} | {len(xs)} | {b:.4f} | {m:.4f} | {m - b:+.4f}{flag} |")
    (config.DATA / "brier.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{len(rows)} voorspellingen in het logboek, {scored} nieuw afgerekend")


if __name__ == "__main__":
    main()
