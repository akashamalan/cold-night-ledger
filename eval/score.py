"""Score the extractor against your hand labels.

Put each article's plain text in eval/articles/<id>.txt and your answers in eval/labels.csv
(columns: id,deaths,district,appliance_word,evidence). Run:  python eval/score.py
It prints per-field accuracy. Report these numbers as measured on YOUR labelled set, with the set size."""
import csv, pathlib, sys
root = pathlib.Path(__file__).parent
sys.path.insert(0, str(root.parent / "backend/src"))
from extract import extract_fallback as extract
labels = list(csv.DictReader(open(root / "labels.csv", encoding="utf-8")))
districts = tuple({r["district"] for r in labels if r["district"]})
hits = {"deaths": 0, "district": 0, "appliance": 0, "evidence": 0}
for r in labels:
    text = (root / "articles" / f'{r["id"]}.txt').read_text(encoding="utf-8")
    p = extract(text, districts)
    hits["deaths"] += str(p.get("deaths")) == r["deaths"]
    hits["district"] += (p.get("district") or "").lower() == r["district"].lower()
    hits["appliance"] += r["appliance_word"].lower() in (p.get("appliance") or "").lower()
    hits["evidence"] += p.get("evidence") == r["evidence"]
n = len(labels)
print(f"n = {n} labelled articles, method = {extract('x'*50).get('method')}")
if not n: sys.exit("Add labels before scoring.")
for k, v in hits.items():
    print(f"{k:10s} {v}/{n} = {100*v/n:.0f}%")

