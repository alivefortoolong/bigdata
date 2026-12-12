import json
from pathlib import Path
import pandas as pd
import streamlit as st

st.set_page_config(page_title="IoT-23", layout="wide")
st.title("Analyse des communications IoT (IoT-23)")
df = st.cache_data(pd.read_csv)("data/features.csv")

a, b, c = st.columns(3)
a.metric("Flux (échantillon)", f"{len(df):,}")
b.metric("Captures", df.capture_id.nunique())
c.metric("Part malveillante", f"{(df.label == 'malicious').mean():.1%}")


def barres(place, titre, colonne):
    """Diagramme en barres dont l'axe vertical commence à zéro."""
    place.subheader(titre)
    comptes = df[colonne].astype(str).value_counts().head(10).rename("flux").reset_index()
    comptes.columns = [colonne, "flux"]
    place.vega_lite_chart(comptes, {
        "mark": "bar",
        "encoding": {
            "x": {"field": colonne, "type": "nominal", "sort": "-y", "title": None},
            "y": {"field": "flux", "type": "quantitative", "scale": {"zero": True}, "title": "Flux"},
        },
    })


left, right = st.columns(2)
barres(left, "Labels", "label")
barres(right, "Types d'attaque", "detailed_label")
barres(left, "Protocoles", "proto")
barres(right, "Ports de destination", "dst_port")

st.subheader("Performances des modèles")
if Path("results/metrics.json").exists():
    metrics = json.loads(Path("results/metrics.json").read_text())
    tableau = pd.DataFrame(metrics).T
    for col in ["precision", "rappel", "f1"]:
        tableau[col] = tableau[col].astype(float).round(3)
    tableau["entrainement_s"] = tableau["entrainement_s"].astype(float).round(1)
    st.table(tableau)
    for place, name in zip(st.columns(2), metrics):
        place.image(f"results/confusion_{name}.png")
if Path("results/bench_c.csv").exists():
    st.subheader("Benchmarks MongoDB")
    st.table(pd.read_csv("results/bench_c.csv"))