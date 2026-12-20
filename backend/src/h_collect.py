"""Look at RSS headlines only. Never auto-publish a match."""
import hashlib
import re
from contextlib import closing
from email.utils import parsedate_to_datetime
from urllib.parse import quote
from urllib.request import urlopen
from xml.etree import ElementTree

from extract import extract_fallback
from gazetteer import PLACES
from h_forecast import IST, now
from storage import connect

INCIDENT = re.compile(r"\b(dead|die[sd]?|died|deaths?|killed|hospitali[sz]ed|unconscious|injured|asphyxiated)\b", re.I)

def candidate_id(url):
    return "report#" + hashlib.sha256(url.strip().encode()).hexdigest()[:24]


def collect(db, xml):
    existing = {row.get("url") for row in db.all()}
    seen = added = 0
    for item in ElementTree.fromstring(xml).findall("./channel/item")[:60]:
        seen += 1
        url = item.findtext("link", "").strip()
        title = item.findtext("title", "")[:300]
        if not url.startswith("https://") or url in existing:
            continue
        facts = extract_fallback(title, PLACES)
        if not facts["appliance"] or not INCIDENT.search(title):
            continue
        try:
            day = parsedate_to_datetime(item.findtext("pubDate", "")).astimezone(IST).date()
        except (ValueError, TypeError, OverflowError):
            continue
        district = facts["district"]
        row = dict(facts, id=candidate_id(url), status="candidate", url=url, title=title,
                   state=PLACES[district][0] if district else "",
                   published=day.isoformat(), source=item.findtext("source", "")[:100])
        added += db.put(row, only_if="new")
    db.put(dict(id="news", checked=now(), seen=seen, added=added))
    return {"seen": seen, "added": added}


def handler(event, context):
    query = '(angithi OR brazier OR "gas geyser" OR charcoal OR heater) (suffocation OR "carbon monoxide") India when:30d'
    url = "https://news.google.com/rss/search?q=" + quote(query) + "&hl=en-IN&gl=IN&ceid=IN:en"
    with urlopen(url, timeout=8) as feed, closing(connect()) as db:
        return collect(db, feed.read(2_000_000))
