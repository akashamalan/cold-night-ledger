"""EventBridge runs this each afternoon. Never reuse yesterday's forecast."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import datetime, timedelta, timezone
from http.client import HTTPException
import json
import math
import os
from urllib.parse import urlencode
from urllib.request import urlopen

import alerts
from gazetteer import HILLS, PLACES
from storage import connect

IST = timezone(timedelta(hours=5, minutes=30))


def now():
    return datetime.now(IST).isoformat(timespec="seconds")


def tomorrow():
    return (datetime.now(IST).date() + timedelta(days=1)).isoformat()


def tier(district, low):
    if district in HILLS:
        cold = float(os.getenv("HILL_COLD_C", "5"))
        very_cold = float(os.getenv("HILL_WAVE_C", "0"))
    else:
        cold = float(os.getenv("PLAIN_COLD_C", "10"))
        very_cold = float(os.getenv("PLAIN_WAVE_C", "4"))
    if low <= very_cold:
        return "very_cold"
    return "cold" if low <= cold else "above"


def parse_low(data, date):
    daily = data["daily"]
    # Just after midnight in India the first day can still be yesterday, so match on the date.
    if date not in daily["time"] or data["daily_units"]["temperature_2m_min"] != "°C":
        raise ValueError("Unexpected date or unit")
    low = daily["temperature_2m_min"][daily["time"].index(date)]
    if type(low) not in (float, int) or not math.isfinite(low):
        raise ValueError("Missing temperature")
    return low


def unavailable(district, date):
    return dict(id="fc#" + district, district=district, state=PLACES[district][0],
                target_date=date, status="unavailable", low_c=None, tier="unavailable",
                fetched_at=None, source="Open-Meteo")


def fetch(district, date):
    _, lat, lng = PLACES[district]
    row = unavailable(district, date)
    query = urlencode(dict(latitude=lat, longitude=lng, daily="temperature_2m_min",
                           timezone="Asia/Kolkata", forecast_days=3))
    try:
        with urlopen("https://api.open-meteo.com/v1/forecast?" + query, timeout=5) as response:
            low = parse_low(json.load(response), date)
        row.update(low_c=low, status="ok", tier=tier(district, low))
    except (OSError, HTTPException, ValueError, KeyError, TypeError, IndexError) as error:
        print(district, type(error).__name__)
    row["fetched_at"] = now()
    print(json.dumps(row))
    return row


# A coarse grid for the cold layer on the map, from north to south and west to east.
GRID = {"north": 38, "west": 66, "step": 2, "rows": 16, "cols": 17}


def fetch_grid(date):
    points = [(GRID["north"] - r * GRID["step"], GRID["west"] + c * GRID["step"])
              for r in range(GRID["rows"]) for c in range(GRID["cols"])]
    query = urlencode(dict(latitude=",".join(str(p[0]) for p in points),
                           longitude=",".join(str(p[1]) for p in points),
                           daily="temperature_2m_min", timezone="Asia/Kolkata", forecast_days=3), safe=",/")
    try:
        with urlopen("https://api.open-meteo.com/v1/forecast?" + query, timeout=30) as response:
            lows = [parse_low(place, date) for place in json.load(response)]
        if len(lows) != len(points):
            raise ValueError("Incomplete grid")
        return dict(GRID, id="grid", target_date=date, lows=lows)
    except (OSError, HTTPException, ValueError, KeyError, TypeError, IndexError) as error:
        print("grid", type(error).__name__)


def alert_states(db, forecasts, date):
    # A test override affects delivery only. Keep the real temperatures and tiers.
    test = os.getenv("TEST_THRESHOLD_C")
    affected = {}
    for row in forecasts:
        if row["status"] != "ok" or row["target_date"] != date:
            continue
        cold = row["low_c"] <= float(test) if test else row["tier"] in ("cold", "very_cold")
        if cold:
            affected.setdefault(row["state"], []).append(row)

    entries = db.all()
    sent = 0
    for state, districts in affected.items():
        key = ("test-alert#" if test else "alert#") + state + "#" + date
        if not db.put({"id": key, "status": "alert"}, only_if="new"):
            continue
        count = sum(r.get("status") == "reviewed" and r["state"] == state for r in entries)
        lows = ", ".join(f"{r['district']} {r['low_c']}°C" for r in districts)
        subject = ("[TEST] " if test else "") + "Cold night reminder | " + state
        message = (f"{state} · Forecast lows for {date} (IST) from Open-Meteo.com (CC BY 4.0)\n"
                   f"{lows}\nReviewed incidents in this state (a minimum) — {count}\n\n"
                   f"{alerts.EN}\n\n{alerts.HI}\n\nThis is a general reminder, not a prediction of danger.")
        try:
            alerts.publish(state, subject, message)
        except Exception:
            db.remove(key)  # let the next run retry on SNS failure
            raise
        sent += 1
    return sent


def handler(event, context):
    date = tomorrow()
    with ThreadPoolExecutor(max_workers=4) as pool:
        rows = list(pool.map(lambda name: fetch(name, date), PLACES))
    with closing(connect()) as db:
        saved = {r["id"]: r for r in db.all()}
        for row in rows:
            old = saved.get(row["id"], {})
            # A failed retry must not wipe out a good reading for the same night.
            if row["status"] == "ok" or old.get("target_date") != date or old.get("status") != "ok":
                db.put(row)
        # One grid a day is enough. It costs one request for each of its points.
        if saved.get("grid", {}).get("target_date") != date:
            grid = fetch_grid(date)
            if grid:
                db.put(grid)
        # Runs outside the afternoon only refresh the website. Nobody wants an email at midnight.
        sent = alert_states(db, rows, date) if date == tomorrow() and not event.get("quiet") else 0
    return {"available": sum(r["status"] == "ok" for r in rows), "alerts": sent}


def tonight(items):
    date = tomorrow()
    current = {r["district"]: r for r in items
               if r["id"].startswith("fc#") and r["target_date"] == date}
    rows = [current.get(d, unavailable(d, date)) for d in PLACES]
    grid = next((r for r in items if r["id"] == "grid" and r["target_date"] == date), None)
    return {"forecasts": rows, "target_date": date, "grid": grid,
            "fetched_at": max((r["fetched_at"] for r in rows if r["fetched_at"]), default=None),
            "last_news": next((r["checked"] for r in items if r["id"] == "news"), None),
            "pending": sum(r.get("status") == "candidate" for r in items),
            "reviewed": sum(r.get("status") == "reviewed" for r in items),
            "email_enabled": bool(os.getenv("TOPIC"))}
