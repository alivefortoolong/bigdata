"""Validation croisee groupee par capture (GroupKFold) : aucune capture n'est a la fois en train et en test."""
import json, time
from pathlib import Path
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import precision_recall_fscore_support
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

CAT = ["proto", "service", "conn_state", "history"]
NUM = ["dst_port", "duration", "src_bytes", "dst_bytes", "missed_bytes",
       "src_pkts", "dst_pkts", "src_ip_bytes", "dst_ip_bytes"]
df = pd.read_csv("data/features.csv", low_memory=False)
df[CAT] = df[CAT].fillna("none").astype(str)
df[NUM] = df[NUM].fillna(-1)
y = (df.label == "malicious").astype(int)
rows = []
for k, (tr, te) in enumerate(GroupKFold(n_splits=5).split(df, y, df.capture_id), 1):
    prep = ColumnTransformer([("cat", OneHotEncoder(handle_unknown="ignore", min_frequency=20), CAT),
                              ("num", "passthrough", NUM)])
    pipe = Pipeline([("prep", prep), ("model", RandomForestClassifier(
        n_estimators=100, max_depth=20, n_jobs=-1, class_weight="balanced", random_state=42))])
    t = time.perf_counter()
    pipe.fit(df.iloc[tr], y.iloc[tr])
    pred = pipe.predict(df.iloc[te])
    p, r, f, _ = precision_recall_fscore_support(y.iloc[te], pred, average="binary", zero_division=0)
    caps = sorted(set(df.capture_id.iloc[te].str.replace("CTU-IoT-Malware-Capture-", "").str.replace("CTU-", "")))
    rows.append({"pli": k, "captures_test": " ".join(caps), "n_test": len(te),
                 "benin": int((y.iloc[te] == 0).sum()), "malveillant": int((y.iloc[te] == 1).sum()),
                 "precision": round(p, 3), "rappel": round(r, 3), "f1": round(f, 3),
                 "secondes": round(time.perf_counter() - t, 1)})
    print(rows[-1], flush=True)
res = pd.DataFrame(rows)
print(res.to_string(index=False))
print(res[["precision", "rappel", "f1"]].agg(["mean", "std"]).round(3))
Path("results").mkdir(exist_ok=True)
Path("results/cv_by_capture.json").write_text(json.dumps(rows, indent=2))
