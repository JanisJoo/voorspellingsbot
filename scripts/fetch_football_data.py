"""Downloadt uitslagen en slotkoersen van football-data.co.uk (gratis, geen quotum)."""

import time

import requests

import config

FD_DIR = config.DATA / "fd"
BASE = "https://www.football-data.co.uk"


def download(url, dest):
    r = requests.get(url, timeout=60, headers={"User-Agent": "voorspellingsbot (papieren test)"})
    if r.status_code == 200 and len(r.content) > 100:
        dest.write_bytes(r.content)
        return True
    return False


def main():
    FD_DIR.mkdir(parents=True, exist_ok=True)
    ok = download(f"{BASE}/fixtures.csv", FD_DIR / "fixtures.csv")
    print("fixtures.csv", "ok" if ok else "mislukt")
    for season in (config.FD_SEASON, config.FD_PREV_SEASON):
        for div in config.FD_DIVISIONS:
            dest = FD_DIR / f"{season}_{div}.csv"
            # Vorig seizoen verandert niet meer: alleen ophalen als het ontbreekt.
            if season == config.FD_PREV_SEASON and dest.exists():
                continue
            ok = download(f"{BASE}/mmz4281/{season}/{div}.csv", dest)
            print(season, div, "ok" if ok else "mislukt")
            time.sleep(0.5)


if __name__ == "__main__":
    main()
