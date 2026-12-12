"""MongoDB -> data/features.csv (échantillon reproductible par capture et par label)."""
from pathlib import Path
import pandas as pd
from pymongo import MongoClient

MAX = 20_000  # flux max par capture et par label
COLS = ["capture_id", "label", "detailed_label", "proto", "service", "conn_state", "history",
        "dst_port", "duration", "src_bytes", "dst_bytes", "missed_bytes",
        "src_pkts", "dst_pkts", "src_ip_bytes", "dst_ip_bytes"]

flows = MongoClient("mongodb://localhost:27017").iot23.flows
parts = []
for cap in flows.distinct("capture_id"):
    for label in ("benign", "malicious"):
        cur = (flows.find({"capture_id": cap, "label": label}, {c: 1 for c in COLS} | {"_id": 0})
               .sort("uid", 1).limit(MAX))
        df = pd.DataFrame(list(cur))
        print(cap, label, len(df))
        if len(df):
            parts.append(df)
if not parts:
    raise SystemExit("Aucune donnée dans iot23.flows : chargez d'abord MongoDB.")
Path("data").mkdir(exist_ok=True)
pd.concat(parts).reindex(columns=COLS).to_csv("data/features.csv", index=False)
print("-> data/features.csv")