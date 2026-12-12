# Tests de l'etape 1 (parsing et nettoyage). Lancer : python -m pytest tests -v
import sys, json, hashlib
from pathlib import Path
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "iot23" / "ingestion"))
import parse_iot23 as p

LAST = "tunnel_parents   label   detailed-label"   # derniere colonne Zeek (un seul champ #fields)
COLS = ["ts", "uid", "id.orig_h", "id.orig_p", "id.resp_h", "id.resp_p", "proto", "service",
        "duration", "orig_bytes", "resp_bytes", "conn_state", "local_orig", "local_resp",
        "missed_bytes", "history", "orig_pkts", "orig_ip_bytes", "resp_pkts", "resp_ip_bytes", LAST]


def ligne(uid, ts="1545403000.5", label="Benign", detail="-", orig_bytes="100", src="192.168.1.5"):
    v = [ts, uid, src, "40000", "8.8.8.8", "53", "udp", "dns", "0.1", orig_bytes, "50", "SF",
         "-", "-", "0", "Dd", "2", "130", "1", "78", f"(empty)   {label}   {detail}"]
    return "\t".join(v)


def fichier_zeek(path, lignes):
    entete = ["#separator \\x09", "#fields\t" + "\t".join(COLS)]
    path.write_text("\n".join(entete + lignes + ["#close\t2020-01-01"]) + "\n", encoding="utf-8")


def test_sha256_correct(tmp_path):
    f = tmp_path / "x.bin"
    f.write_bytes(b"iot23")
    assert p.sha256(f) == hashlib.sha256(b"iot23").hexdigest()


def test_read_columns(tmp_path):
    f = tmp_path / "conn.log.labeled"
    fichier_zeek(f, [ligne("u1")])
    assert p.read_columns(f) == COLS


def test_read_columns_refuse_fichier_invalide(tmp_path):
    f = tmp_path / "pas_zeek.txt"
    f.write_text("bonjour\n")
    try:
        p.read_columns(f)
        assert False, "ValueError attendue"
    except ValueError:
        pass


def test_clean_chunk_noms_types_labels():
    df = pd.DataFrame([ligne("u1", label="Malicious", detail="PartOfAHorizontalPortScan").split("\t"),
                       ligne("u2", orig_bytes="-").split("\t")], columns=COLS)
    out = p.clean_chunk(df)
    for c in ["src_ip", "dst_ip", "dst_port", "src_bytes", "label", "detailed_label", "ts_epoch"]:
        assert c in out.columns
    assert list(out["label"]) == ["malicious", "benign"]            # minuscules
    assert out["detailed_label"].iloc[0] == "PartOfAHorizontalPortScan"
    assert out["detailed_label"].iloc[1] == "none"                  # "-" devient "none"
    assert pd.isna(out["src_bytes"].iloc[1])                        # valeur absente conservee vide
    assert str(out["ts"].dt.tz) == "UTC"                            # vraie date, pas du texte
    assert out["ts_epoch"].iloc[0] == 1545403000.5


def test_main_comptes_qualite(tmp_path, monkeypatch):
    brut = tmp_path / "raw" / "CTU-TEST-1" / "bro" / "conn.log.labeled"
    brut.parent.mkdir(parents=True)
    fichier_zeek(brut, [ligne("u1"),
                        ligne("u1"),                                  # doublon d'uid
                        ligne("u2", label="Malicious", detail="C&C"),
                        ligne("u3", label="Inconnu")])                # label invalide
    sortie = tmp_path / "clean"
    monkeypatch.setattr(sys, "argv", ["parse_iot23.py", str(brut), "--out", str(sortie)])
    p.main()
    q = json.loads((sortie / "CTU-TEST-1.quality.json").read_text())
    assert q["capture_id"] == "CTU-TEST-1"
    assert q["data_lines_in_file"] == 4 and q["rows_raw"] == 4
    assert q["rows_dropped_invalid"] == 1
    assert q["duplicate_uid_in_chunks"] == 1
    assert q["rows_kept"] == 2
    assert q["labels"] == {"benign": 1, "malicious": 1}
    assert len(q["sha256"]) == 64
