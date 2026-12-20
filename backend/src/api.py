"""HTTP API entry point. Only a checked candidate can become a public record."""
import base64
from contextlib import closing
from datetime import date
import hmac
import json
import os
import re
from urllib.parse import urlsplit

import alerts
from gazetteer import PLACES, STATES
from h_collect import candidate_id
from h_forecast import now, tonight
from storage import connect


def response(code, data):
    return {"statusCode": code, "headers": {"Content-Type": "application/json", "Cache-Control": "no-store"},
            "body": json.dumps(data, default=float, ensure_ascii=False)}


def report(body):
    row = {}
    for name, limit in (("source", 100), ("url", 2048), ("appliance", 120), ("cause_wording", 300),
                        ("district", 60), ("state", 60), ("evidence", 30), ("published", 10)):
        value = body.get(name)
        if not isinstance(value, str) or not 0 < len(value.strip()) <= limit:
            raise ValueError("Check field " + name)
        row[name] = value.strip()
    url = urlsplit(row["url"])
    if url.scheme != "https" or not url.hostname or url.username or re.search(r"[\s\\]", row["url"]):
        raise ValueError("Enter an HTTPS article link.")
    if row["district"] not in PLACES or PLACES[row["district"]][0] != row["state"]:
        raise ValueError("Choose a covered district and its state.")
    if row["evidence"] not in ("official_suspected", "reported_only"):
        raise ValueError("Check who attributes the cause.")
    day = date.fromisoformat(row["published"])
    if day.isoformat() != row["published"] or row["published"] > now()[:10]:
        raise ValueError("Check the publication date.")
    for name in ("deaths", "hospitalised"):
        value = body.get(name)
        if value is None or value == "":
            row[name] = None
        elif type(value) in (str, int) and re.fullmatch("[0-9]{1,5}", str(value)):
            row[name] = int(value)
        else:
            raise ValueError("Use whole numbers or leave unknown counts blank.")
    _, lat, lng = PLACES[row["district"]]
    return dict(row, date=row["published"], date_precision="published", lat=lat, lng=lng,
                locality="", confirmed_by_postmortem=False)


def review(db, body):
    key = body.get("id")
    if not isinstance(key, str) or not key.startswith("report#"):
        raise ValueError("Select a candidate.")
    if body.get("action") == "reject":
        row = {"id": key, "status": "rejected"}
    elif body.get("action") == "approve" and body.get("checked") is True:
        row = dict(report(body), id=key, status="reviewed", reviewed_at=now())
        if any(r.get("status") == "reviewed" and r.get("url") == row["url"]
               and r["district"].split(" (")[0] == row["district"] for r in db.all()):
            return response(409, {"error": "Already listed for this district and URL."})
    else:
        raise ValueError("Check the original article before approving.")
    if not db.put(row, only_if="candidate"):
        return response(409, {"error": "Candidate missing or already reviewed. Reload the queue."})
    if row["status"] == "reviewed":
        try:
            alerts.publish(row["state"], "New reviewed report | " + row["district"],
                           f'{row["source"]} · {row["published"]}\n{row["appliance"]}\n'
                           f'{row["cause_wording"]}\n{row["url"]}\n\n{alerts.EN}\n\n{alerts.HI}')
        except Exception as error:
            print("Approval email failed", key, type(error).__name__)
            return response(200, {"message": "Approved, but email delivery failed."})
    return response(200, {"message": "Review saved."})


def route(method, path, headers, body):
    if path in ("/pending", "/manual", "/review"):
        secret = os.getenv("ADMIN_KEY", "")
        key = headers.get("x-admin-key", "")
        if len(secret) < 12 or not hmac.compare_digest(secret.encode(), key.encode()):
            return response(401, {"error": "Check your admin key."})
    if method == "GET":
        with closing(connect()) as db:
            items = db.all()
        if path == "/tonight":
            return response(200, tonight(items))
        if path in ("/ledger", "/pending"):
            status = "reviewed" if path == "/ledger" else "candidate"
            return response(200, [r for r in items if r.get("status") == status])
    if method == "POST":
        if path == "/manual":
            row = report(body)
            row.update(id=candidate_id(row["url"]), status="candidate")
            with closing(connect()) as db:
                if any(r.get("url") == row["url"] for r in db.all()) or not db.put(row, "new"):
                    return response(409, {"error": "This article is already in the system."})
            return response(201, row)
        if path == "/review":
            with closing(connect()) as db:
                return review(db, body)
        if path == "/subscribe":
            email, state = body.get("email"), body.get("state")
            if state not in STATES or not isinstance(email, str) or len(email) > 254 or not re.fullmatch(
                    r"[^@\s,]+@[^@\s,]+\.[^@\s,]+", email):
                raise ValueError("Check the email and state.")
            if not os.getenv("TOPIC"):
                return response(503, {"error": "Email needs a deployed SNS topic."})
            alerts.subscribe(email, state)
            return response(202, {"confirmation_required": True})
    return response(404, {"error": "Unknown route."})


def handler(event, context):
    http = event["requestContext"]["http"]
    headers = {name.lower(): value for name, value in (event.get("headers") or {}).items()}
    try:
        raw = event.get("body") or "{}"
        if len(raw) > 16000:
            raise ValueError("Request too large.")
        body = json.loads(base64.b64decode(raw) if event.get("isBase64Encoded") else raw)
        if not isinstance(body, dict):
            raise ValueError("Expected a JSON object.")
        return route(http["method"], http["path"], headers, body)
    except ValueError as error:
        return response(400, {"error": str(error)})
    except Exception as error:
        print(http["path"], type(error).__name__)
        return response(503, {"error": "Service unavailable. Please retry."})
