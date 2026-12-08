"""Zoekt eenmalig (en daarna maandelijks) de ids van onze competities op.

Schrijft data/tournaments.json en data/account.json. Kost een paar requests.
"""

import json
from difflib import SequenceMatcher

import config
import oddspapi


def norm(s):
    return (s or "").lower().replace(".", "").replace("-", " ").strip()


def best_match(target_cat, target_name, tournaments):
    best, score = None, 0.0
    for t in tournaments:
        cat_ok = SequenceMatcher(None, norm(t.get("categoryName")), norm(target_cat)).ratio()
        name_ok = SequenceMatcher(None, norm(t.get("tournamentName")), norm(target_name)).ratio()
        s = 0.4 * cat_ok + 0.6 * name_ok
        if s > score:
            best, score = t, s
    return best if score >= 0.8 else None


def main():
    account = oddspapi.get("/account")
    (config.DATA / "account.json").write_text(json.dumps(account, indent=2))

    sports = oddspapi.get("/sports")
    darts_id = next((s["sportId"] for s in sports if "dart" in norm(s.get("slug") or s.get("sportName"))), None)

    soccer = oddspapi.get("/tournaments", {"sportId": 10})
    chosen, unmatched = [], []
    for cat, name in config.TARGET_TOURNAMENTS:
        t = best_match(cat, name, soccer)
        if t:
            chosen.append({"id": t["tournamentId"], "name": t["tournamentName"],
                           "category": t.get("categoryName"), "sport": "voetbal",
                           "target": name, "fd": config.FD_DIVISION_OF.get(name)})
        else:
            unmatched.append(f"{cat} / {name}")

    darts = []
    if darts_id is not None:
        all_darts = oddspapi.get("/tournaments", {"sportId": darts_id})
        live = [t for t in all_darts if (t.get("upcomingFixtures") or 0) > 0]
        live.sort(key=lambda t: (not any(h.lower() in norm(t.get("tournamentName")) for h in
                                         [x.lower() for x in config.DARTS_NAME_HINTS]),
                                 -(t.get("upcomingFixtures") or 0)))
        for t in live[: config.MAX_DARTS_TOURNAMENTS]:
            darts.append({"id": t["tournamentId"], "name": t["tournamentName"],
                          "category": t.get("categoryName"), "sport": "darts"})

    out = {"voetbal": chosen, "darts": darts, "niet_gevonden": unmatched, "darts_sport_id": darts_id}
    (config.DATA / "tournaments.json").write_text(json.dumps(out, indent=2, ensure_ascii=False))
    print(json.dumps(out, indent=2, ensure_ascii=False))

    # Marktids voor dubbele kans en draw no bet (strategie I). Eén extra request per maand.
    try:
        mmap = find_markets(oddspapi.get("/markets", {"sportId": 10}))
        (config.DATA / "markets_map.json").write_text(json.dumps(mmap, indent=2))
        print("markten:", json.dumps(mmap))
    except Exception as e:  # strategie I valt dan stil weg; de rest werkt gewoon
        print("marktlijst mislukt:", e)


DC_NAMES = {"1x": "1X", "12": "12", "x2": "X2", "2x": "X2"}


def find_markets(markets):
    """Zoekt de volledige-wedstrijd-markten voor dubbele kans en draw no bet.

    Geeft {"DC": {"marketId": "...", "outcomes": {"<outcomeId>": "1X"|"12"|"X2"}},
           "DNB": {"marketId": "...", "outcomes": {"<outcomeId>": "1"|"2"}}}.
    """
    if isinstance(markets, dict):
        markets = markets.get("data") or list(markets.values())
    out = {}
    for m in markets or []:
        mtype = norm(m.get("marketType")).replace(" ", "")
        period = norm(m.get("period"))
        if m.get("playerProp") or period not in ("fulltime", "result", ""):
            continue
        key = {"doublechance": "DC", "drawnobet": "DNB"}.get(mtype)
        if not key or key in out:
            continue
        outs = {}
        for o in m.get("outcomes") or []:
            name = norm(str(o.get("outcomeName") or o.get("name") or "")).replace(" ", "")
            sel = DC_NAMES.get(name) if key == "DC" else {"1": "1", "2": "2"}.get(name)
            if sel:
                outs[str(o.get("outcomeId"))] = sel
        if len(outs) == (3 if key == "DC" else 2):
            out[key] = {"marketId": str(m.get("marketId")), "outcomes": outs}
    return out


if __name__ == "__main__":
    main()
