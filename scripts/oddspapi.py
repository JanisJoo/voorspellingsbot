"""Kleine OddsPapi-client met wachttijden en een maandbudget voor requests."""

import json
import time
from datetime import datetime, timezone

import requests

import config

QUOTA_FILE = config.DATA / "quota.json"


class BudgetOp(Exception):
    pass


def _load_quota():
    month = datetime.now(timezone.utc).strftime("%Y-%m")
    if QUOTA_FILE.exists():
        q = json.loads(QUOTA_FILE.read_text())
        if q.get("month") == month:
            return q
    return {"month": month, "used": 0}


def _save_quota(q):
    QUOTA_FILE.write_text(json.dumps(q, indent=2))


_last_call = {"t": 0.0}


def get(path, params=None, costs_quota=True, min_gap=1.1):
    """GET op de API. Telt requests die quotum kosten en weigert boven het budget."""
    if not config.ODDSPAPI_KEY:
        raise RuntimeError("ODDSPAPI_KEY ontbreekt (zet hem als GitHub-secret).")
    q = _load_quota()
    if costs_quota and q["used"] >= config.MONTHLY_REQUEST_BUDGET:
        raise BudgetOp(f"Maandbudget op: {q['used']} requests gebruikt.")
    wait = min_gap - (time.time() - _last_call["t"])
    if wait > 0:
        time.sleep(wait)
    params = dict(params or {})
    params["apiKey"] = config.ODDSPAPI_KEY
    for attempt in range(3):
        r = requests.get(f"{config.ODDSPAPI_BASE}{path}", params=params, timeout=60)
        _last_call["t"] = time.time()
        if r.status_code == 429:
            time.sleep(min_gap * (attempt + 2))
            continue
        break
    if costs_quota:
        q["used"] += 1
        _save_quota(q)
    if r.status_code >= 400:
        # Geen URL in de foutmelding: daar staat de API-key in, en fouten komen in openbare bestanden.
        raise RuntimeError(f"OddsPapi {path}: HTTP {r.status_code}")
    return r.json()
