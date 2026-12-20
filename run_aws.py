"""Run the functions that `sam build` produced, as backend/template.yaml describes them, on this computer.

Every route, handler, environment variable and table comes from the built SAM template. DynamoDB is Amazon's
own DynamoDB Local. Each Lambda function runs in its own process. SNS and Polly exist only on AWS, so emails
are printed here and the site plays its bundled Hindi recording.

    cd backend; sam build; cd ..
    .venv\\Scripts\\python run_aws.py
"""
import importlib
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import threading
import time

ROOT = Path(__file__).resolve().parent
BUILD = ROOT / "backend/.aws-sam/build"
DYNAMO = "http://127.0.0.1:8000"


def worker(folder, name):
    """Stand in for one Lambda function. Read events from stdin and write results to stdout."""
    sys.path.insert(0, folder)
    replies, sys.stdout = sys.stdout, sys.stderr  # anything the function prints is its log
    module, function = name.rsplit(".", 1)
    handler = getattr(importlib.import_module(module), function)
    for line in sys.stdin:
        try:
            reply = {"result": handler(json.loads(line), None)}
        except Exception as error:
            reply = {"error": f"{type(error).__name__}: {error}"}
        print(json.dumps(reply), file=replies, flush=True)


class Function:
    def __init__(self, name, settings, env):
        self.name, self.lock = name, threading.Lock()
        folder = BUILD / settings["CodeUri"]
        self.process = subprocess.Popen(
            [sys.executable, "-u", __file__, "--worker", str(folder), settings["Handler"]], env=env,
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8")

    def invoke(self, event):
        with self.lock:
            started = time.perf_counter()
            self.process.stdin.write(json.dumps(event) + "\n")
            self.process.stdin.flush()
            reply = json.loads(self.process.stdout.readline())
        print(f"[Lambda {self.name}] {(time.perf_counter() - started) * 1000:.0f} ms", reply.get("error", ""))
        if "error" in reply:
            raise RuntimeError(reply["error"])
        return reply["result"]


def read_template():
    import yaml

    class Loader(yaml.SafeLoader):
        pass
    # Keep !Ref and similar tags as small dictionaries, for example {"Ref": "LedgerTable"}.
    Loader.add_multi_constructor("!", lambda loader, tag, node: {tag: loader.construct_scalar(node)})
    path = BUILD / "template.yaml"
    if not path.exists():
        sys.exit("Run `sam build` in the backend folder first.")
    return yaml.load(path.read_text(encoding="utf-8"), Loader)


def start_dynamodb(tables):
    import boto3
    jar = Path(os.getenv("DYNAMODB_LOCAL", Path.home() / ".dynamodb-local")) / "DynamoDBLocal.jar"
    if not jar.exists():
        sys.exit(f"DynamoDB Local is missing. See the README. Expected {jar}")
    data = ROOT / ".local/dynamodb"
    data.mkdir(parents=True, exist_ok=True)
    server = subprocess.Popen(
        ["java", f"-Djava.library.path={jar.parent / 'DynamoDBLocal_lib'}", "-jar", str(jar), "-sharedDb",
         "-dbPath", str(data), "-port", "8000", "-disableTelemetry"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    client = boto3.client("dynamodb")
    for attempt in range(40):
        try:
            existing = client.list_tables()["TableNames"]
            break
        except Exception:
            if server.poll() is not None or attempt == 39:
                sys.exit("DynamoDB Local did not start. Check Java and port 8000.")
            time.sleep(.5)
    for name, settings in tables.items():
        if name not in existing:
            client.create_table(TableName=name, **settings)
            print("[DynamoDB Local] created table", name)
        else:
            print("[DynamoDB Local] using table", name)
    return server


def main():
    from http.server import ThreadingHTTPServer
    import run

    sys.stdout.reconfigure(errors="replace")
    # These are placeholders. Nothing here signs in to AWS, and other services have no address to reach.
    os.environ.update(AWS_ACCESS_KEY_ID="local", AWS_SECRET_ACCESS_KEY="local", AWS_DEFAULT_REGION="ap-south-1",
                      AWS_ENDPOINT_URL="http://127.0.0.1:9", AWS_ENDPOINT_URL_DYNAMODB=DYNAMO,
                      AWS_MAX_ATTEMPTS="1", PYTHONIOENCODING="utf-8")
    for name in ("LOCAL_DB", "AWS_PROFILE", "AWS_SESSION_TOKEN"):
        os.environ.pop(name, None)
    resources = read_template()["Resources"]
    tables = {name: r["Properties"] for name, r in resources.items() if r["Type"] == "AWS::DynamoDB::Table"}
    admin_key = secrets.token_urlsafe(24)
    values = {"AdminKey": admin_key, "Alerts": "", **{name: name for name in tables}}

    server = ThreadingHTTPServer(("127.0.0.1", 8765), run.Handler)
    database = start_dynamodb(tables)
    subprocess.run([sys.executable, str(ROOT / "backend/seed.py"), next(iter(tables))], check=True)
    (ROOT / ".local/admin-key.txt").write_text(admin_key)

    functions, routes, schedules = {}, {}, []
    for name, resource in resources.items():
        if resource["Type"] != "AWS::Serverless::Function":
            continue
        settings = resource["Properties"]
        env = dict(os.environ)
        for key, value in settings.get("Environment", {}).get("Variables", {}).items():
            env[key] = values[value["Ref"]] if isinstance(value, dict) else str(value)
        functions[name] = Function(name, settings, env)
        for event in settings.get("Events", {}).values():
            details = event["Properties"]
            if event["Type"] == "HttpApi":
                routes[details["Method"], details["Path"]] = functions[name]
            elif "Input" not in details:
                schedules.append(functions[name])
    for (method, path), function in routes.items():
        print(f"[API Gateway] {method} {path} -> {function.name}")

    def invoke_api(event, context):
        http = event["requestContext"]["http"]
        function = routes.get((http["method"], http["path"]))
        try:
            return function.invoke(event) if function else {
                "statusCode": 404, "headers": {"Content-Type": "application/json"}, "body": '{"error": "Unknown route."}'}
        except RuntimeError:
            return {"statusCode": 502, "headers": {"Content-Type": "application/json"}, "body": '{"error": "Function failed."}'}

    class LocalApi:
        handler = staticmethod(invoke_api)
    run.api = LocalApi

    def schedule():
        while True:
            for function in schedules:
                print(f"[EventBridge] schedule -> {function.name}")
                try:
                    print(f"[Lambda {function.name}] result", function.invoke({}))
                except RuntimeError:
                    pass
            time.sleep(3 * 60 * 60)

    threading.Thread(target=schedule, daemon=True).start()
    print("http://127.0.0.1:8765/  Admin key in .local/admin-key.txt. Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("Server stopped.")
    finally:
        for function in functions.values():
            function.process.terminate()
        database.terminate()


if __name__ == "__main__":
    if sys.argv[1:2] == ["--worker"]:
        worker(*sys.argv[2:4])
    else:
        main()
