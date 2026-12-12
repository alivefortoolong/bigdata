"""Random Forest et XGBoost (bénin = 0, malveillant = 1)."""
import json, time
from pathlib import Path
import joblib, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import ConfusionMatrixDisplay, precision_recall_fscore_support
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder
from xgboost import XGBClassifier

CAT = ["proto", "service", "conn_state", "history"]
NUM = ["dst_port", "duration", "src_bytes", "dst_bytes", "missed_bytes",
       "src_pkts", "dst_pkts", "src_ip_bytes", "dst_ip_bytes"]
TEST = r"(?:Malware-Capture-(?:35-1|34-1|8-1)|Honeypot-Capture-5-1)$"

df = pd.read_csv("data/features.csv")
df[CAT] = df[CAT].fillna("none").astype(str)
df[NUM] = df[NUM].fillna(-1)
y = (df.label == "malicious").astype(int)
is_test = df.capture_id.str.contains(TEST)
if y[is_test].nunique() == 2 and y[~is_test].nunique() == 2:
    split = "par capture"
    Xtr, Xte, ytr, yte = df[~is_test], df[is_test], y[~is_test], y[is_test]
else:
    split = "aléatoire stratifié (développement seulement)"
    Xtr, Xte, ytr, yte = train_test_split(df, y, test_size=0.3, stratify=y, random_state=42)
print("Découpage :", split)

models = {
    "random_forest": RandomForestClassifier(n_estimators=100, max_depth=20, n_jobs=-1,
                                            class_weight="balanced", random_state=42),
    "xgboost": XGBClassifier(n_estimators=200, max_depth=8, learning_rate=0.1, n_jobs=-1,
                             scale_pos_weight=(ytr == 0).sum() / (ytr == 1).sum(), random_state=42),
}
Path("results").mkdir(exist_ok=True)
metrics = {}
for name, model in models.items():
    prep = ColumnTransformer([("cat", OneHotEncoder(handle_unknown="ignore", min_frequency=20), CAT),
                              ("num", "passthrough", NUM)])
    pipe = Pipeline([("prep", prep), ("model", model)])
    t = time.perf_counter()
    pipe.fit(Xtr, ytr)
    seconds = time.perf_counter() - t
    pred = pipe.predict(Xte)
    p, r, f, _ = precision_recall_fscore_support(yte, pred, average="binary", zero_division=0)
    metrics[name] = {"precision": p, "rappel": r, "f1": f, "entrainement_s": seconds, "decoupage": split}
    print(name, f"P={p:.3f} R={r:.3f} F1={f:.3f}")
    ConfusionMatrixDisplay.from_predictions(yte, pred, labels=[0, 1],
                                            display_labels=["bénin", "malveillant"])
    plt.title(name)
    plt.savefig(f"results/confusion_{name}.png", dpi=150, bbox_inches="tight")
    plt.close()
    joblib.dump(pipe, f"results/{name}.joblib")
Path("results/metrics.json").write_text(json.dumps(metrics, indent=2)) 
