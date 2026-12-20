import json
import os
from pathlib import Path
import secrets
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend/src"))
import api
from h_collect import collect
from storage import connect


class ReviewTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.secret = secrets.token_urlsafe(20)
        env = patch.dict(os.environ, LOCAL_DB=str(Path(directory.name) / "test.db"), ADMIN_KEY=self.secret)
        env.start()
        self.addCleanup(env.stop)
        self.record = json.loads((ROOT / "data/ledger.json").read_text(encoding="utf-8"))[1]

    def request(self, path, body=None, auth=True, code=200):
        event = {"requestContext":{"http":{"path":path, "method":"POST" if body else "GET"}},
                 "headers":{"X-Admin-Key": self.secret if auth else "invalid"},
                 "body": json.dumps(body or {})}
        result = api.handler(event, None)
        self.assertEqual(result["statusCode"], code, result["body"])
        return json.loads(result["body"])

    def test_admin_key(self):
        self.request("/pending", auth=False, code=401)
        self.request("/manual", self.record, auth=False, code=401)
        self.request("/review", self.record, auth=False, code=401)
        with patch.dict(os.environ, ADMIN_KEY=""):
            self.request("/pending", code=401)

    @patch("alerts.publish")
    def test_review(self, publish):
        candidate = self.request("/manual", self.record, code=201)
        self.request("/manual", self.record, code=409)
        self.assertEqual(self.request("/ledger"), [])
        self.assertEqual(self.request("/pending"), [candidate])
        candidate["action"] = "approve"
        self.request("/review", candidate, code=400)
        candidate["checked"] = True
        self.request("/review", candidate)
        self.request("/review", candidate, code=409)
        self.assertEqual(self.request("/pending"), [])
        self.assertEqual(self.request("/ledger")[0]["district"], "Gaya")
        publish.assert_called_once()

    def test_reject(self):
        candidate = self.request("/manual", self.record, code=201)
        self.request("/review", dict(candidate, action="reject"))
        self.assertEqual(self.request("/ledger"), [])
        self.assertEqual(self.request("/pending"), [])

    def test_invalid_fields(self):
        for field, value in [("deaths",-1), ("evidence","confirmed"), ("state","Delhi"),
                             ("url","javascript:alert(1)"), ("source",""), ("published","2035-01-01")]:
            self.request("/manual", dict(self.record, **{field:value}), code=400)

    def test_feed_dedupe(self):
        db = connect()
        self.addCleanup(db.db.close)
        xml = f"""<rss><channel><item><title>{self.record['deaths']} die · {self.record['appliance']}</title>
          <pubDate>Wed, 31 Dec 2025 11:00:00 GMT</pubDate>
          <link>{self.record['url']}</link></item></channel></rss>"""
        tips = xml.replace("3 die", "Safety advice")
        self.assertEqual(collect(db, tips)["added"], 0)
        self.assertEqual(collect(db, xml)["added"], 1)
        self.assertEqual(collect(db, xml)["added"], 0)
        self.assertEqual(self.request("/ledger"), [])
        self.assertEqual(len(self.request("/pending")), 1)

    def test_invalid_email(self):
        self.request("/subscribe", {"email":"bad","state":"Delhi"}, code=400)

    def test_local_email_disabled(self):
        self.request("/subscribe", {"email":"test@example.org","state":"Delhi"}, code=503)
