"""Optional SDK tests against Moto's in-process AWS mock. No credentials needed."""
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch, Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend/src"))
import alerts
from storage import Dynamo
import warn

try:
    import boto3
    import moto
except ImportError:
    moto = None


@unittest.skipUnless(moto, "Install moto[dynamodb,sns] for mock AWS tests")
class AWSMockTests(unittest.TestCase):
    def setUp(self):
        env = patch.dict(os.environ, {"AWS_DEFAULT_REGION": "ap-south-1", "TABLE_NAME": "Ledger"})
        env.start()
        self.addCleanup(env.stop)
        os.environ.pop("LOCAL_DB", None)
        mock = moto.mock_aws()
        mock.start()
        self.addCleanup(mock.stop)

    def test_conditional_write(self):
        boto3.resource("dynamodb").create_table(
            TableName="Ledger", BillingMode="PAY_PER_REQUEST",
            AttributeDefinitions=[{"AttributeName": "id", "AttributeType": "S"}],
            KeySchema=[{"AttributeName": "id", "KeyType": "HASH"}])
        db = Dynamo()
        self.addCleanup(db.close)
        record = {"id":"example", "status":"candidate", "lat":25.78}
        self.assertTrue(db.put(record, "new"))
        self.assertFalse(db.put(record, "new"))
        record["status"] = "reviewed"
        self.assertTrue(db.put(record, "candidate"))
        self.assertFalse(db.put(record, "candidate"))
        self.assertEqual(float(db.all()[0]["lat"]), 25.78)

    def test_state_subscription(self):
        sns = boto3.client("sns")
        topic = sns.create_topic(Name="test")["TopicArn"]
        os.environ["TOPIC"] = topic
        alerts.subscribe("example@example.org", "Delhi")
        sub = sns.list_subscriptions_by_topic(TopicArn=topic)["Subscriptions"][0]
        attrs = sns.get_subscription_attributes(SubscriptionArn=sub["SubscriptionArn"])["Attributes"]
        self.assertIn("Delhi", attrs["FilterPolicy"])
        alerts.publish("Delhi", "Mock test", "Mock message")

    def test_polly_fallback(self):
        client = Mock()
        stream = Mock()
        stream.read.return_value = b"audio"
        client.synthesize_speech.side_effect = [OSError(), {"AudioStream":stream}]
        with patch("boto3.client", return_value=client):
            result = warn.handler({}, None)
        self.assertEqual(result["statusCode"], 200)
        self.assertIn("Aditi", result["body"])
