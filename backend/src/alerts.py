"""State selection is an SNS message attribute, including on approval emails."""
import json
import os

EN = ("Never burn charcoal or coal indoors, even with a window open. Never use a gas stove "
      "to heat a room. If you suspect carbon monoxide exposure, get everyone outside "
      "immediately and call 112 from fresh air.")
HI = ("कमरे में अंगीठी या कोयला कभी न जलाएँ, खिड़की खुली हो तब भी नहीं। "
      "कमरा गर्म करने के लिए गैस चूल्हे का इस्तेमाल न करें। "
      "कार्बन मोनोऑक्साइड का शक हो तो तुरंत सभी को बाहर खुली हवा में ले जाएँ और 112 पर फ़ोन करें।")


def publish(state, subject, message):
    if not os.getenv("TOPIC"):
        print("[Local preview only]", state, subject, message)
        return
    import boto3
    boto3.client("sns").publish(
        TopicArn=os.environ["TOPIC"], Subject=subject, Message=message,
        MessageAttributes={"state": {"DataType": "String", "StringValue": state}})


def subscribe(email, state):
    import boto3
    boto3.client("sns").subscribe(
        TopicArn=os.environ["TOPIC"], Protocol="email", Endpoint=email,
        Attributes={"FilterPolicy": json.dumps({"state": [state]})})
