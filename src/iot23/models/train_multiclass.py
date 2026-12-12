"""Classification multi-classe (detailed_label regroupe) avec validation croisee groupee par capture."""
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import ConfusionMatrixDisplay, classification_report, f1_score
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

CAT = ["proto", "service", "conn_state", "history"]
NUM = ["dst_port", "duration", "src_bytes", "dst_bytes", "missed_bytes",
       "src_pkts", "dst_pkts", "src_ip_bytes", "dst_ip_bytes"]
GROUPES = {"none": "benin", "PartOfAHorizontalPortScan": "scan_horizontal",
           "Okiru": "okiru", "C&C": "c2", "DDoS": "ddos"}   # le reste -> autre_malveillant
df = pd.read_csv("data/features.csv", low_memory=False)
df[CAT] = df[CAT].fillna("none").astype(str)
df[NUM] = df[NUM].fillna(-1)
y = df.detailed_label.map(GROUPES).fillna("autre_malveillant")
print(y.value_counts().to_string())
pred = pd.Series(index=df.index, dtype=object)
for k, (tr, te) in enumerate(GroupKFold(n_splits=5).split(df, y, df.capture_id), 1):
    prep = ColumnTransformer([("cat", OneHotEncoder(handle_unknown="ignore", min_frequency=20), CAT),
                              ("num", "passthrough", NUM)])
    pipe = Pipeline([("prep", prep), ("model", RandomForestClassifier(
        n_estimators=100, max_depth=20, n_jobs=-1, class_weight="balanced", random_state=42))])
    pipe.fit(df.iloc[tr], y.iloc[tr])
    pred.iloc[te] = pipe.predict(df.iloc[te])
    print("pli", k, "termine", flush=True)
rep = classification_report(y, pred, zero_division=0, output_dict=True)
print(classification_report(y, pred, zero_division=0))
print("F1 macro :", round(f1_score(y, pred, average="macro", zero_division=0), 3))
Path("results").mkdir(exist_ok=True)
Path("results/multiclass_report.json").write_text(json.dumps(rep, indent=2))
ConfusionMatrixDisplay.from_predictions(y, pred, normalize="true", xticks_rotation=45, values_format=".2f")
plt.title("Multi-classe (validation croisee par capture)")
plt.savefig("results/confusion_multiclass.png", dpi=150, bbox_inches="tight")
