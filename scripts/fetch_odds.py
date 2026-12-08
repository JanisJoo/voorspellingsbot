"""Haalt een momentopname op van de odds bij Pinnacle en de Nederlandse sites.

Schrijft data/odds/<tijd>.json en data/odds/latest.json.
Kosten: (aantal sites) x (aantal groepen van 5 competities) requests.
"""

import json
from datetime import datetime, timezone

import config
import oddspapi

ODDS_DIR = config.DATA / "odds"
KEEP_SNAPSHOTS = 14


def chunks(xs, n):
    for i in range(0, len(xs), n):
        yield xs[i:i + n]


def find_name(fixture, side):
    """Zoekt de teamnaam; de API noemt die per verbosity anders."""
    for key in (f"participant{side}Name", f"participant{side}"):
        v = fixture.get(key)
        if isinstance(v, str):
            return v
        if isinstance(v, dict) and v.get("name"):
            return v["name"]
    parts = fixture.get("participants")
    if isinstance(parts, dict):
        p = parts.get("home" if side == 1 else "away") or {}
        if p.get("name"):
            return p["name"]
    return str(fixture.get(f"participant{side}Id", "?"))


MARKETS_MAP = config.DATA / "markets_map.json"
_mmap = json.loads(MARKETS_MAP.read_text()) if MARKETS_MAP.exists() else {}
HISTORY = config.DATA / "odds_history.csv"


def extract_derived(markets, out):
    """Dubbele kans (DC) en draw no bet (DNB), als discover.py de marktids vond."""
    for key, spec in _mmap.items():
        m = markets.get(spec["marketId"])
        if not m or not m.get("active", True):
            continue
        for oid, sel in spec["outcomes"].items():
            o = (m.get("outcomes") or {}).get(oid) or {}
            p = (o.get("players") or {}).get("0") or {}
            if p.get("price") and p.get("active", True):
                out.setdefault(key, {})[sel] = float(p["price"])


def append_history(snap):
    """Beste Nederlandse 1X2-odd per keuze per momentopname, voor de timing-analyse."""
    import csv
    nl = config.NL_BOOKS + config.EXTRA_NL_BOOKS
    rows = []
    for fx in snap["fixtures"]:
        for sel in ("1", "X", "2"):
            best, site = None, None
            for b in nl:
                p = fx["odds"].get(b, {}).get("1X2", {}).get(sel)
                if p and (best is None or p > best):
                    best, site = p, b
            if best:
                rows.append({"taken": snap["taken"], "fixtureId": fx["fixtureId"], "start_utc": fx["start"],
                             "competitie": fx["tournament"], "keuze": sel, "beste_nl_odds": best,
                             "site": site})
    if not rows:
        return
    exists = HISTORY.exists()
    with open(HISTORY, "a", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        if not exists:
            w.writeheader()
        w.writerows(rows)


def extract_prices(markets):
    """Geeft {'1X2': {'1','X','2'}, 'OU2.5': {'over','under'}} met actieve prijzen,
    plus 'DC' en 'DNB' als die marktids bekend zijn."""
    out = {}
    extract_derived(markets, out)
    m = markets.get(config.MARKET_1X2)
    if m and m.get("active", True):
        for oid, sel in config.OUTCOMES_1X2.items():
            o = (m.get("outcomes") or {}).get(oid) or {}
            p = (o.get("players") or {}).get("0") or {}
            if p.get("price") and p.get("active", True):
                out.setdefault("1X2", {})[sel] = float(p["price"])
    for market in markets.values():
        for o in (market.get("outcomes") or {}).values():
            for p in (o.get("players") or {}).values():
                bo = str(p.get("bookmakerOutcomeId") or "").lower()
                if not p.get("price") or not p.get("active", True):
                    continue
                if bo in ("2.5/over", "2.5/under"):
                    out.setdefault("OU2.5", {})[bo.split("/")[1]] = float(p["price"])
    # Darts en andere sporten zonder gelijkspel: een markt met precies 2 uitkomsten
    # (thuis/uit) wordt opgeslagen als '12'.
    side = {"1": "1", "home": "1", "2": "2", "away": "2"}
    for market in markets.values():
        outs = list((market.get("outcomes") or {}).values())
        if len(outs) != 2:
            continue
        found = {}
        for o in outs:
            for p in (o.get("players") or {}).values():
                bo = str(p.get("bookmakerOutcomeId") or "").lower()
                if bo in side and p.get("price") and p.get("active", True):
                    found[side[bo]] = float(p["price"])
        if set(found) == {"1", "2"} and "12" not in out:
            out["12"] = found
    return out


def main():
    t = json.loads((config.DATA / "tournaments.json").read_text())
    tournaments = t["voetbal"] + t["darts"]
    sport_of = {x["id"]: x["sport"] for x in tournaments}
    name_of = {x["id"]: x["name"] for x in tournaments}
    ids = [x["id"] for x in tournaments]

    groups = list(chunks(ids, 5))
    books = [config.SHARP_BOOK]
    if datetime.now(timezone.utc).weekday() in config.NL_BOOK_WEEKDAYS:
        books += config.NL_BOOKS
        q = oddspapi._load_quota()
        remaining = config.MONTHLY_REQUEST_BUDGET - q["used"]
        if remaining >= len(groups) * (len(books) + len(config.EXTRA_NL_BOOKS)) + 40:
            books += config.EXTRA_NL_BOOKS

    fixtures = {}
    errors = []
    for book in books:
        for g in groups:
            try:
                data = oddspapi.get("/odds-by-tournaments", {
                    "bookmaker": book, "tournamentIds": ",".join(str(i) for i in g), "verbosity": 3})
            except oddspapi.BudgetOp as e:
                errors.append(str(e))
                break
            except Exception as e:  # een site of groep mislukt: ga door met de rest
                errors.append(f"{book} {g}: {e}")
                continue
            for f in data if isinstance(data, list) else data.get("data", []):
                if f.get("statusId", 0) != 0:
                    continue
                fid = str(f["fixtureId"])
                rec = fixtures.setdefault(fid, {
                    "fixtureId": fid,
                    "start": f.get("startTime"),
                    "tournamentId": f.get("tournamentId"),
                    "tournament": name_of.get(f.get("tournamentId"), str(f.get("tournamentId"))),
                    "sport": sport_of.get(f.get("tournamentId"), "voetbal"),
                    "home": find_name(f, 1),
                    "away": find_name(f, 2),
                    "odds": {},
                })
                bo = (f.get("bookmakerOdds") or {}).get(book) or {}
                prices = extract_prices(bo.get("markets") or {})
                if prices:
                    rec["odds"][book] = prices

    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H%MZ")
    snap = {"taken": now, "books": books, "errors": errors,
            "fixtures": sorted(fixtures.values(), key=lambda x: x["start"] or "")}
    ODDS_DIR.mkdir(parents=True, exist_ok=True)
    (ODDS_DIR / f"{now}.json").write_text(json.dumps(snap, ensure_ascii=False))
    (ODDS_DIR / "latest.json").write_text(json.dumps(snap, ensure_ascii=False, indent=1))
    append_history(snap)
    old = sorted(p for p in ODDS_DIR.glob("20*.json"))[:-KEEP_SNAPSHOTS]
    for p in old:
        p.unlink()
    print(f"{len(fixtures)} wedstrijden, {len(errors)} fouten, quotum: {oddspapi._load_quota()}")
    for e in errors:
        print("  ", e)


if __name__ == "__main__":
    main()
