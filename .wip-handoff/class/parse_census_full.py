# Parse-level census for Unit A: every *Instead-conditioned node whose effect names the parent anywhere.
# Usage: python -I parse_census_full.py <path to data/card-data.json>
import json, sys, collections
REFS = {"ParentTarget", "ParentTargetController", "ParentTargetOwner", "ParentTargetSlot"}
def strings(o):
    if isinstance(o, str): yield o
    elif isinstance(o, dict):
        for v in o.values(): yield from strings(v)
    elif isinstance(o, list):
        for v in o: yield from strings(v)
def objs(o):
    if isinstance(o, dict):
        yield o
        for v in o.values(): yield from objs(v)
    elif isinstance(o, list):
        for v in o: yield from objs(v)
d = json.load(open(sys.argv[1], encoding="utf-8"))
buckets = collections.defaultdict(list)
for name, card in d.items():
    for n in objs(card):
        c = n.get("condition")
        e = n.get("effect")
        if not (isinstance(c, dict) and "Instead" in str(c.get("type", "")) and isinstance(e, dict)):
            continue
        if not (REFS & set(strings(e))):
            continue
        t = next((e[k] for k in ("target", "recipient", "player") if k in e), None)
        if t is None:
            b = "no_target"
        elif isinstance(t, dict) and t.get("type") in REFS and len(t) == 1:
            b = "bare_" + t["type"]
        elif REFS & set(strings(t)):
            b = "composite"
        else:
            b = "hidden_slot"
        buckets[b].append(name)
for b, names in sorted(buckets.items()):
    print(f"{b}: {len(names)} nodes" + (f" -> {sorted(set(names))}" if len(names) < 10 else ""))
