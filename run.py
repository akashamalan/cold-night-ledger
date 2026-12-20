import json
import os
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import secrets
import sys
import threading
import time
from urllib.request import urlopen
import webbrowser

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "backend/src"))
import api
import h_collect
import h_forecast
from storage import connect


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT / "site"), **kwargs)

    def end_headers(self):
        if not self.path.startswith("/api/"):
            self.send_header("Cache-Control", "no-cache")
        super().end_headers()

    def log_request(self, code="-", size="-"):
        if self.path.startswith("/api/"):
            super().log_request(code, size)

    def do_GET(self):
        if self.path.startswith("/api/"):
            self.handle_api()
        else:
            super().do_GET()

    def do_POST(self):
        self.handle_api()

    def handle_api(self):
        length = int(self.headers.get("Content-Length", 0))
        if length > 16000:
            return self.send_error(413)
        http = {"path": self.path.removeprefix("/api"), "method": self.command}
        event = {"headers": dict(self.headers), "requestContext": {"http": http},
                 "body": self.rfile.read(length).decode()}
        result = api.handler(event, None)
        self.send_response(result["statusCode"])
        for key, value in result["headers"].items():
            self.send_header(key, value)
        self.end_headers()
        self.wfile.write(result["body"].encode())


def refresh():
    while True:
        for job in (h_forecast, h_collect):
            try:
                print(job.__name__, job.handler({}, None))
            except Exception as error:
                print(job.__name__, "unavailable", error)
        time.sleep(3 * 60 * 60)


def main():
    sys.stdout.reconfigure(errors="replace")
    home = "http://127.0.0.1:8765/"
    open_browser = "--open" in sys.argv
    if open_browser:
        try:
            with urlopen(home + "api/tonight", timeout=3) as response:
                status = json.load(response)
            if "forecasts" in status and "reviewed" in status:
                print("Cold Night Ledger is already running at", home)
                webbrowser.open(home)
                return
        except (OSError, ValueError):
            pass
    private = ROOT / ".local"
    private.mkdir(exist_ok=True)
    os.environ["LOCAL_DB"] = str(private / "ledger.sqlite")
    server = ThreadingHTTPServer(("127.0.0.1", 8765), Handler)
    os.environ["ADMIN_KEY"] = secrets.token_urlsafe(24)
    (private / "admin-key.txt").write_text(os.environ["ADMIN_KEY"])
    db = connect()
    for entry in json.loads((ROOT / "data/ledger.json").read_text(encoding="utf-8")):
        db.put(dict(entry, status="reviewed"), "new")
    db.close()
    print(home, "  Local admin key in .local/admin-key.txt")
    print("Keep this window open while using the app. Press Ctrl+C to stop.")
    threading.Thread(target=refresh, daemon=True).start()
    if open_browser:
        threading.Timer(0.5, webbrowser.open, args=(home,)).start()
    with server:
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("Server stopped.")


if __name__ == "__main__":
    main()
