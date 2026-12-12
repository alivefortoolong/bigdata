import glob, os
FILES = ["README.md", "HANDOFF.md", "docs/HANDOFF_A.md", "docs/mongodb.md", "docs/neo4j.md", "docs/redis.md",
 "docs/integration.md", "docker-compose.yml", "requirements.txt", "tests/test_parse.py",
 "src/iot23/ingestion/run_all.py", "src/iot23/ingestion/parse_iot23.py", "src/iot23/ingestion/ingest_mongo.py",
 "scripts/transfer.py", "scripts/redis_counters_fast.py",
 "src/iot23/features/export_features.py", "src/iot23/models/train.py", "src/iot23/models/cv_by_capture.py",
 "src/iot23/models/train_multiclass.py", "src/iot23/dashboard/app.py",
 "benchmarks/benchmark.py", "benchmarks/bench_c.py",
 "results/ingest_times.csv", "results/quality_summary.csv", "results/query_benchmark.csv",
 "results/bench_c.csv", "results/metrics.json", "results/cv_by_capture.json", "results/multiclass_report.json",
 "rapport/rapport_iot23.tex", "rapport/rapport_iot23.pdf", "rapport/documentation_projet_iot23.pdf"]
for f in FILES:
    print("OK      " if os.path.exists(f) else "MANQUANT", f)
print("fichiers qualite clean/*.quality.json :", len(glob.glob("clean/*.quality.json")))
try:
    from pymongo import MongoClient
    db = MongoClient("mongodb://localhost:27017", serverSelectionTimeoutMS=3000).iot23
    print("Mongo flows :", db.flows.estimated_document_count(), "| captures (collection) :", db.captures.count_documents({}),
          "| index flows :", len(list(db.flows.list_indexes())))
except Exception as e:
    print("Mongo ERREUR", e)
try:
    from neo4j import GraphDatabase
    with GraphDatabase.driver("bolt://localhost:7687", auth=("neo4j", "password123")).session() as s:
        print("Neo4j hotes :", s.run("MATCH (h:Host) RETURN count(h) AS n").single()["n"])
        print("Neo4j relations :", s.run("MATCH ()-[r:COMMUNICATES_WITH]->() RETURN count(r) AS n").single()["n"])
except Exception as e:
    print("Neo4j ERREUR", e)
try:
    import redis
    r = redis.Redis(decode_responses=True)
    print("Redis captures (cles h:*:proto) :", len(list(r.scan_iter("h:*:proto"))),
          "| streams :", len(list(r.scan_iter("stream:*"))), "| cles total :", r.dbsize())
except Exception as e:
    print("Redis ERREUR", e)
