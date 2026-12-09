"""Minimal IODA v2 API client with retries and an on-disk JSON cache.

Public API, no auth. See NOTES.md "IODA API (v2)" for endpoints and the
2022-01-18 historical coverage cutoff.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import time
from pathlib import Path

import requests

BASE = "https://api.ioda.inetintel.cc.gatech.edu/v2"
ROOT = Path(__file__).resolve().parents[1]
CACHE_DIR = ROOT / "data" / "cache" / "ioda"

# First timestamp with BGP / AP / telescope in the public API (binary-searched 2026-10-29).
SIGNALS_START = "2022-01-18"


def to_ts(s: str | dt.datetime) -> int:
    """ISO date/datetime (assumed UTC) -> unix seconds."""
    if isinstance(s, str):
        s = dt.datetime.fromisoformat(s)
    if s.tzinfo is None:
        s = s.replace(tzinfo=dt.timezone.utc)
    return int(s.timestamp())


def _get(path: str, params: dict, retries: int = 5, timeout: int = 180, use_cache: bool = True):
    key = hashlib.sha1(json.dumps([path, sorted(params.items())], default=str).encode()).hexdigest()
    cache_file = CACHE_DIR / f"{key}.json"
    if use_cache and cache_file.exists():
        return json.loads(cache_file.read_text())

    last_err = None
    for attempt in range(retries):
        try:
            r = requests.get(f"{BASE}{path}", params=params, timeout=timeout)
            r.raise_for_status()
            payload = r.json()
            if payload.get("error"):
                raise RuntimeError(payload["error"])
            data = payload.get("data")
            if use_cache:
                CACHE_DIR.mkdir(parents=True, exist_ok=True)
                cache_file.write_text(json.dumps(data))
            return data
        except Exception as e:  # transient ERRs are common; back off and retry
            last_err = e
            time.sleep(2 ** attempt)
    raise RuntimeError(f"IODA request failed after {retries} tries: {path} {params}: {last_err}")


def outage_events(start, end, entity_type: str = "country", entity_code: str | None = None,
                  limit: int = 10000) -> list[dict]:
    """Automated outage events (one row per entity x datasource x detection method)."""
    params = {"from": to_ts(start), "until": to_ts(end), "entityType": entity_type,
              "limit": limit, "format": "codf"}
    if entity_code:
        params["entityCode"] = entity_code
    return _get("/outages/events", params) or []


def raw_signals(entity_type: str, entity_code: str, start, end,
                datasource: str | None = None, max_points: int | None = None) -> list[dict]:
    """Raw time series. Returns a flat list of {datasource, from, until, step, values}."""
    params = {"from": to_ts(start), "until": to_ts(end)}
    if datasource:
        params["datasource"] = datasource
    if max_points:
        params["maxPoints"] = max_points
    data = _get(f"/signals/raw/{entity_type}/{entity_code}", params) or []
    # Response is a nested list: [[series, series, ...]]
    flat = []
    for group in data:
        flat.extend(group if isinstance(group, list) else [group])
    return flat
