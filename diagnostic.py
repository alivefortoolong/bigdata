import joblib, pandas as pd

CAT = ["proto", "service", "conn_state", "history"]
NUM = ["dst_port", "duration", "src_bytes", "dst_bytes", "missed_bytes",
       "src_pkts", "dst_pkts", "src_ip_bytes", "dst_ip_bytes"]
TEST = r"(?:Malware-Capture-(?:35-1|34-1|8-1)|Honeypot-Capture-5-1)$"

df = pd.read_csv("data/features.csv")
df[CAT] = df[CAT].fillna("none").astype(str)
df[NUM] = df[NUM].fillna(-1)
test = df[df.capture_id.str.contains(TEST)].copy()
test["pred"] = joblib.load("results/xgboost.joblib").predict(test)

print("\n=== ENTRAINEMENT : flux par capture et label ===")
print(df[~df.capture_id.str.contains(TEST)].groupby(["capture_id", "label"]).size())
print("\n=== TEST : part de flux malveillants détectés (rappel) par capture et type d'attaque ===")
print(test[test.label == "malicious"].groupby(["capture_id", "detailed_label"]).pred.agg(["mean", "size"]))
