import re, joblib, pandas as pd
CAT = ["proto", "service", "conn_state", "history"]
NUM = ["dst_port", "duration", "src_bytes", "dst_bytes", "missed_bytes",
       "src_pkts", "dst_pkts", "src_ip_bytes", "dst_ip_bytes"]
TEST = r"(?:Malware-Capture-(?:35-1|34-1|8-1)|Honeypot-Capture-5-1)$"
df = pd.read_csv("data/features.csv", low_memory=False)
df[CAT] = df[CAT].fillna("none").astype(str)
df[NUM] = df[NUM].fillna(-1)
df["y"] = (df.label == "malicious").astype(int)
df["pred"] = joblib.load("results/random_forest.joblib").predict(df)
df["jeu"] = df.capture_id.str.contains(TEST).map({True: "TEST", False: "train"})
def stats(g):
    tp = ((g.y == 1) & (g.pred == 1)).sum(); fp = ((g.y == 0) & (g.pred == 1)).sum()
    fn = ((g.y == 1) & (g.pred == 0)).sum(); tn = ((g.y == 0) & (g.pred == 0)).sum()
    return pd.Series({"benin": tn + fp, "malv": tp + fn, "TP": tp, "FP": fp, "FN": fn, "TN": tn})
print(df.groupby(["jeu", "capture_id"]).apply(stats, include_groups=False).to_string())
print(df.groupby("jeu").apply(stats, include_groups=False).to_string())
