# redis_counters.py : compteurs Redis pour UNE capture + replay Stream trie par ts
# Usage : python scripts\redis_counters.py <capture_id> [nb_evenements_stream]
import sys
from collections import Counter
import redis
from pymongo import MongoClient

CAP = sys.argv[1]
N_STREAM = int(sys.argv[2]) if len(sys.argv) > 2 else 10000

coll = MongoClient("mongodb://localhost:27017/")["iot23"]["flows"]
r = redis.Redis(host="localhost", port=6379, decode_responses=True)

# Cles de cette capture (on les efface pour pouvoir relancer sans doublons)
k_proto, k_label, k_min = f"h:{CAP}:proto", f"h:{CAP}:label", f"h:{CAP}:minute"
k_hosts, k_stream = f"z:{CAP}:src_hosts", f"stream:{CAP}"
r.delete(k_proto, k_label, k_min, k_hosts, k_stream)

proto, label, minute, hosts = Counter(), Counter(), Counter(), Counter()
fields = {"_id": 0, "uid": 1, "ts": 1, "src_ip": 1, "dst_ip": 1,
          "dst_port": 1, "proto": 1, "label": 1}
cur = coll.find({"capture_id": CAP}, fields).sort("ts", 1).allow_disk_use(True)

pipe = r.pipeline(transaction=False)
n = 0
for d in cur:
    n += 1
    proto[d["proto"]] += 1
    label[d["label"]] += 1
    minute[d["ts"].strftime("%Y-%m-%dT%H:%M")] += 1   # fenetre d'une minute
    hosts[d["src_ip"]] += 1
    if n <= N_STREAM:                                  # replay dans l'ordre du temps
        pipe.xadd(k_stream, {"ts": d["ts"].isoformat(), "src_ip": d["src_ip"],
                  "dst_ip": d["dst_ip"], "dst_port": str(d["dst_port"]),
                  "proto": d["proto"], "label": d["label"]})
        if n % 5000 == 0:
            pipe.execute()
pipe.execute()

for key, cnt in ((k_proto, proto), (k_label, label), (k_min, minute)):
    r.hset(key, mapping={k: v for k, v in cnt.items()})
for i in range(0, len(hosts), 20000):                  # ZADD par paquets
    part = dict(list(hosts.items())[i:i + 20000])
    r.zadd(k_hosts, part)

print("flux lus :", n, "| fenetres 1 min :", len(minute), "| hotes sources :", len(hosts))
print("stream :", r.xlen(k_stream), "evenements")
