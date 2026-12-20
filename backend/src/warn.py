import base64
import json
from alerts import HI as TEXT


def handler(event, context):
    import boto3
    polly = boto3.client("polly")
    last = None
    for voice, engine in (("Kajal", "neural"), ("Aditi", "standard")):
        try:
            r = polly.synthesize_speech(Text=TEXT.replace("112", "एक एक दो"), VoiceId=voice,
                                        Engine=engine, LanguageCode="hi-IN", OutputFormat="mp3")
            audio = base64.b64encode(r["AudioStream"].read()).decode()
            return {"statusCode": 200, "headers": {"Content-Type": "application/json"},
                    "body": json.dumps({"text": TEXT, "voice": voice, "audio_base64": audio}, ensure_ascii=False)}
        except Exception as e:
            last = e
    return {"statusCode": 502, "headers": {"Content-Type": "application/json"}, "body": json.dumps({"error": type(last).__name__})}
