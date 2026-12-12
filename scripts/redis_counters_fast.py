# redis_counters_fast.py : compteurs calcules DANS MongoDB (pas de tri), stream trie par ts_epoch (indexe)
# Usage : python scripts\redis_counters_fast.py <capture_id> [nb_evenements_stream]
import sys, time
import redis
from pymongo import MongoClient

CAP = sys.argv[1]
N_STREAM = int(sys.argv[2]) if len(sys.argv) > 2 else 10000
t0 = time.time()
coll = MongoClient("mongodb://localhost:27017/")["iot23"]["flows"]
r = redis.Redis(host="localhost", port=6379, decode_responses=True)

k = {n: f"{p}:{CAP}:{n}" for n, p in (("proto","h"),("label","h"),("minute","h"),("src_hosts","z"),("stream","stream"))}
r.delete(*k.values())

def group(expr):
    return {x["_id"]: x["n"] for x in coll.aggregate(
        [{"$match": {"capture_id": CAP}}, {"$group": {"_id": expr, "n": {"$sum": 1}}}],
        allowDiskUse=True)}

proto = group("$proto"); label = group("$label")
minute = group({"$dateToString": {"format": "%Y-%m-%dT%H:%M", "date": "$ts"}})
hosts = group("$src_ip")
for key, cnt in ((k["proto"], proto), (k["label"], label), (k["minute"], minute)):
    r.hset(key, mapping={str(a): b for a, b in cnt.items()})
items = list(hosts.items())
for i in range(0, len(items), 20000):
    r.zadd(k["src_hosts"], dict(items[i:i + 20000]))

# Replay : les N premiers flux dans l'ordre du temps (index capture_id + ts_epoch)
pipe = r.pipeline(transaction=False)
cur = coll.find({"capture_id": CAP}, {"_id":0,"ts":1,"src_ip":1,"dst_ip":1,"dst_port":1,"proto":1,"label":1}).sort("ts_epoch", 1).limit(N_STREAM)
for d in cur:
    pipe.xadd(k["stream"], {"ts": d["ts"].isoformat(), "src_ip": d["src_ip"], "dst_ip": d["dst_ip"],
              "dst_port": str(d["dst_port"]), "proto": d["proto"], "label": d["label"]})
pipe.execute()

print("flux lus :", sum(proto.values()), "| fenetres 1 min :", len(minute), "| hotes sources :", len(hosts),
      "| stream :", r.xlen(k["stream"]), "| secondes :", round(time.time() - t0, 1))
