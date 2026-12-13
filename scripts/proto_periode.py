"""Protocoles et periode couverte par capture, sans parcours complet de MongoDB.
- protocoles : lus dans le hash Redis h:<capture>:proto (deja calcule par redis_counters_fast.py)
- periode : premier et dernier flux via l'index (capture_id, ts_epoch)
Usage : python scripts\proto_periode.py --all   (les 23 captures + totaux)
"""
import sys
from collections import Counter
import redis
from pymongo import MongoClient

flows = MongoClient("mongodb://localhost:27017")["iot23"]["flows"]
r = redis.Redis(host="localhost", port=6379, decode_responses=True)

if "--all" in sys.argv:
    caps = sorted(flows.distinct("capture_id"))
else:
    caps = [f"CTU-IoT-Malware-Capture-{c}" for c in ("17-1", "33-1", "39-1", "43-1")]

total, debut, fin = Counter(), None, None
for cap in caps:
    proto = {k: int(v) for k, v in r.hgetall(f"h:{cap}:proto").items()}
    idx = [("capture_id", 1), ("ts_epoch", 1)]
    lo = flows.find_one({"capture_id": cap}, {"ts": 1}, sort=[("ts_epoch", 1)], hint=idx)
    hi = flows.find_one({"capture_id": cap}, {"ts": 1}, sort=[("ts_epoch", -1)], hint=idx)
    print(cap, proto, lo["ts"], "->", hi["ts"])
    total.update(proto)
    debut = lo["ts"] if debut is None or lo["ts"] < debut else debut
    fin = hi["ts"] if fin is None or hi["ts"] > fin else fin

print("TOTAL protocoles :", dict(total), "| somme :", sum(total.values()))
print("PERIODE :", debut, "->", fin)