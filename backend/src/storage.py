"""One DynamoDB table on AWS. Use SQLite only when running the local server."""
import json
import os
import sqlite3
from decimal import Decimal


class Dynamo:
    def __init__(self):
        import boto3
        self.table = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])

    def close(self):
        self.table.meta.client.close()

    def all(self):
        # Small hackathon dataset. Even a small table can span several pages.
        rows = []
        page = self.table.scan(ConsistentRead=True)
        while True:
            rows.extend(page["Items"])
            if "LastEvaluatedKey" not in page:
                return rows
            page = self.table.scan(ConsistentRead=True, ExclusiveStartKey=page["LastEvaluatedKey"])

    def put(self, row, only_if=None):
        args = {"Item": json.loads(json.dumps(row, default=float), parse_float=Decimal)}
        if only_if == "new":
            args["ConditionExpression"] = "attribute_not_exists(id)"
        elif only_if:
            args.update(ConditionExpression="#s = :expected",
                        ExpressionAttributeNames={"#s": "status"},
                        ExpressionAttributeValues={":expected": only_if})
        try:
            self.table.put_item(**args)
            return True
        except self.table.meta.client.exceptions.ConditionalCheckFailedException:
            return False

    def remove(self, key):
        self.table.delete_item(Key={"id": key})


class Local:
    def __init__(self, path):
        self.db = sqlite3.connect(path)
        self.db.execute("CREATE TABLE IF NOT EXISTS items (id TEXT PRIMARY KEY, body TEXT)")

    def close(self):
        self.db.close()

    def all(self):
        return [json.loads(row[0]) for row in self.db.execute("SELECT body FROM items")]

    def put(self, row, only_if=None):
        with self.db:
            values = (json.dumps(row), row["id"])
            if only_if == "new":
                sql = "INSERT OR IGNORE INTO items(body, id) VALUES (?, ?)"
            elif only_if:
                sql = "UPDATE items SET body=? WHERE id=? AND json_extract(body,'$.status')=?"
                values += (only_if,)
            else:
                sql = "INSERT OR REPLACE INTO items(body, id) VALUES (?, ?)"
            return self.db.execute(sql, values).rowcount == 1

    def remove(self, key):
        with self.db:
            self.db.execute("DELETE FROM items WHERE id=?", (key,))


def connect():
    return Local(os.environ["LOCAL_DB"]) if os.getenv("LOCAL_DB") else Dynamo()
