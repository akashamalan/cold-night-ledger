"""Load data/ledger.json into the DynamoDB table as reviewed entries.
Usage: python backend/seed.py <TableName>   (uses your configured AWS credentials)"""
import json, sys, pathlib
from decimal import Decimal
import boto3
table = boto3.resource("dynamodb").Table(sys.argv[1])
rows = json.loads((pathlib.Path(__file__).parent.parent / "data/ledger.json").read_text(encoding="utf-8"))
with table.batch_writer() as w:
    for r in rows:
        item = {k: v for k, v in json.loads(json.dumps(r), parse_float=Decimal).items() if v is not None}
        item["status"] = "reviewed"
        w.put_item(Item=item)
print("loaded", len(rows), "entries")
