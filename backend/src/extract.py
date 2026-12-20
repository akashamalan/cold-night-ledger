import re
KNOWN_APPLIANCES = [
    ("geyser", "gas geyser"), ("blower", "electric heater or blower"), ("heater", "room heater"),
    ("angithi", "angithi (coal brazier)"), ("angeethi", "angithi (coal brazier)"), ("अंगीठी", "angithi (coal brazier)"),
    ("sigri", "brazier (sigri)"), ("brazier", "brazier"), ("charcoal", "charcoal fire"), ("coal", "coal fire"),
]
NUM = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8,
       "एक": 1, "दो": 2, "तीन": 3, "चार": 4, "पांच": 5, "पाँच": 5, "छह": 6}
OFFICIAL = re.compile(r"\b(police|officials?|doctors?|sho|circle officer|prima facie|preliminary|postmortem|post-mortem)\b", re.I)
CONFIRM = re.compile(r"post-?mortem (report )?(confirm|reveal|shows?)|confirmed (by|that)", re.I)

def extract_fallback(text, districts=()):
    t = text.lower()
    appliance = next((label for key, label in KNOWN_APPLIANCES if key in t), None)
    deaths = None
    m = re.search(r"\b(\d+|%s)\s+(?:members?\s+of\s+(?:a|the)\s+family\s+)?(?:people\s+|persons?\s+)?(?:\w+\s+)?(?:die|died|dead|death)" % "|".join(NUM), t)
    if m:
        g = m.group(1)
        deaths = int(g) if g.isdigit() else NUM.get(g)
    if deaths is None:
        m = re.search(r"(\d+|%s)\s+(?:की|लोगों की)?\s*(?:मौत|मरे)" % "|".join(NUM), t)
        if m:
            g = m.group(1)
            deaths = int(g) if g.isdigit() else NUM.get(g)
    district = next((d for d in districts if d.lower() in t), None)
    if CONFIRM.search(text):
        evidence = "confirmed_claimed"   # a person must verify this against the report
    elif OFFICIAL.search(text):
        evidence = "official_suspected"
    else:
        evidence = "reported_only"
    return {"appliance": appliance, "deaths": deaths, "district": district, "evidence": evidence,
            "method": "keyword-fallback", "needs_review": True}

