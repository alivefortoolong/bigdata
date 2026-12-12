"""Temps des requêtes (médiane de 5) et débit d'insertion."""
import statistics, time
from pathlib import Path
import pandas as pd
from pymongo import MongoClient

db = MongoClient("mongodb://localhost:27017").iot23
flows = db.flows
CAP = "CTU-IoT-Malware-Capture-60-1"   # capture de 3,58 M de flux
M = {"$match": {"capture_id": CAP}}
queries = {
    "compte par label": [M, {"$group": {"_id": "$label", "n": {"$sum": 1}}}],
    "top 10 sources": [M, {"$group": {"_id": "$src_ip", "n": {"$sum": 1}}}, {"$sort": {"n": -1}}, {"$limit": 10}],
    "TCP port 23": [{"$match": {"capture_id": CAP, "proto": "tcp", "dst_port": 23}}, {"$count": "n"}],
}
rows = []
for name, q in queries.items():
    times = []
    for _ in range(5):
        t = time.perf_counter()
        list(flows.aggregate(q, allowDiskUse=True))
        times.append((time.perf_counter() - t) * 1000)
    rows.append({"mesure": name, "valeur": round(statistics.median(times), 1), "unite": "ms"})

docs = list(flows.find({}, {"_id": 0}).limit(50_000))
db.bench_tmp.drop()
t = time.perf_counter()
for i in range(0, len(docs), 5000):
    db.bench_tmp.insert_many(docs[i:i + 5000])
rows.append({"mesure": "insertion", "valeur": round(len(docs) / (time.perf_counter() - t)), "unite": "flux/s"})
db.bench_tmp.drop()
Path("results").mkdir(exist_ok=True)
pd.DataFrame(rows).to_csv("results/bench_c.csv", index=False)
print(pd.DataFrame(rows).to_string(index=False)) 