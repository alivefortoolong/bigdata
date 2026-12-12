"""MongoDB -> data/features.csv : echantillon aleatoire reproductible (graine 42).
Methode : pour chaque capture, N_WIN fenetres de WIN flux consecutifs, tirees au hasard sur
toute la duree de la capture (index capture_id + ts_epoch, donc rapide), puis au plus MAX flux par label.
Usage : python src\\iot23\\features\\export_features.py [capture_id]   (sans argument : toutes les captures)"""
import random, sys, time
from pathlib import Path
import pandas as pd
from pymongo import MongoClient

MAX = 20_000     # flux max par capture et par label (apres tirage)
N_WIN = 200      # nombre de fenetres par capture
WIN = 500        # flux consecutifs par fenetre
COLS = ["capture_id", "label", "detailed_label", "proto", "service", "conn_state", "history",
        "dst_port", "duration", "src_bytes", "dst_bytes", "missed_bytes",
        "src_pkts", "dst_pkts", "src_ip_bytes", "dst_ip_bytes"]

flows = MongoClient("mongodb://localhost:27017").iot23.flows
caps = [sys.argv[1]] if len(sys.argv) > 1 else sorted(flows.distinct("capture_id"))
rng = random.Random(42)
proj = {c: 1 for c in COLS} | {"uid": 1, "_id": 0}
parts = []
for cap in caps:
    t = time.time()
    lo = flows.find_one({"capture_id": cap}, {"ts_epoch": 1}, sort=[("ts_epoch", 1)])
    hi = flows.find_one({"capture_id": cap}, {"ts_epoch": 1}, sort=[("ts_epoch", -1)])
    if not lo:
        continue
    rows = []
    for _ in range(N_WIN):
        start = rng.uniform(lo["ts_epoch"], hi["ts_epoch"])
        rows += list(flows.find({"capture_id": cap, "ts_epoch": {"$gte": start}}, proj)
                     .sort("ts_epoch", 1).limit(WIN))
    df = pd.DataFrame(rows).drop_duplicates(subset="uid")
    df = pd.concat([g.sample(min(len(g), MAX), random_state=42) for _, g in df.groupby("label")])
    print(cap, df.label.value_counts().to_dict(), round(time.time() - t, 1), "s")
    parts.append(df)
if not parts:
    raise SystemExit("Aucune donnee dans iot23.flows : chargez d'abord MongoDB.")
Path("data").mkdir(exist_ok=True)
out = "data/features.csv" if len(sys.argv) == 1 else "data/features_test.csv"
pd.concat(parts).reindex(columns=COLS).to_csv(out, index=False)
print("->", out)

