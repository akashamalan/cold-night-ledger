"""Build the static fallback and an Amplify upload without any private files."""
import json
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from backend.src.alerts import EN, HI
from backend.src.gazetteer import PLACES

root = Path(__file__).resolve().parent
site = root / "site"
data = json.loads((root / "data/ledger.json").read_text(encoding="utf-8"))
public = dict(ledger=data, places=PLACES, en=EN, hi=HI)
(site / "data.js").write_text("const DATA = " + json.dumps(public, ensure_ascii=False) + ";\n", encoding="utf-8")
(site / "ledger.json").write_bytes((root / "data/ledger.json").read_bytes())
(site / "index.html").write_bytes((site / "index.template.html").read_bytes())
with ZipFile(root / "amplify.zip", "w", ZIP_DEFLATED) as out:
    for path in site.rglob("*"):
        if path.is_file() and path.name != "index.template.html":
            out.write(path, path.relative_to(site))
print("Built site/index.html and amplify.zip with", len(data), "incidents")
