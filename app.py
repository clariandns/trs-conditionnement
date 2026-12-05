"""Dashboard TRS d'une ligne de conditionnement. Lancement : streamlit run app.py"""
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from trs import calculer_trs, controler, trs_par

ICI = Path(__file__).parent
OBJECTIF = 0.75
NOMS = {"trs": "TRS", "disponibilite": "Disponibilité", "performance": "Performance", "qualite": "Qualité"}

st.set_page_config(page_title="TRS · ligne de conditionnement", layout="wide")


def pct(x: float) -> str:
    return f"{x * 100:.1f} %".replace(".", ",")


@st.cache_data
def charger():
    brut = pd.read_csv(ICI / "data" / "production.csv", parse_dates=["horodatage"])
    dico = pd.read_csv(ICI / "dictionnaire.csv")
    return brut, dico, controler(brut, dico)


brut, dico, anomalies = charger()
propre = brut.drop(index=anomalies["ligne"].unique())  # quarantaine : aucune ligne douteuse dans le TRS

st.title("TRS d'une ligne de conditionnement")
st.caption("Données simulées, une ligne par heure. Les lignes en anomalie sont mises en quarantaine "
           "avant le calcul.")

with st.sidebar:
    st.header("Filtres")
    jours = brut["horodatage"].dt.date
    periode = st.date_input("Période", (jours.min(), jours.max()), min_value=jours.min(), max_value=jours.max())
    postes = st.multiselect("Poste", ["Matin", "Après-midi", "Nuit"], default=["Matin", "Après-midi", "Nuit"])
    produits = st.multiselect("Produit", sorted(brut["produit"].unique()), default=sorted(brut["produit"].unique()))

if len(periode) != 2:  # l'utilisateur n'a choisi que la première date
    st.stop()
d = propre[propre["horodatage"].dt.date.between(*periode) & propre["poste"].isin(postes)
           & propre["produit"].isin(produits)]
if d.empty:
    st.info("Aucune donnée pour ces filtres.")
    st.stop()

onglet_trs, onglet_qualite, onglet_dico = st.tabs(["TRS", "Qualité des données", "Dictionnaire de données"])

with onglet_trs:
    k = calculer_trs(d)
    colonnes = st.columns(4)
    colonnes[0].metric(f"TRS (objectif {OBJECTIF:.0%})", pct(k["trs"]),
                       f"{(k['trs'] - OBJECTIF) * 100:+.1f} pts".replace(".", ","))
    for colonne, cle in zip(colonnes[1:], ["disponibilite", "performance", "qualite"]):
        colonne.metric(NOMS[cle], pct(k[cle]))

    par_jour = trs_par(d, d["horodatage"].dt.date)
    fig = px.line(par_jour, y="trs", markers=True, title="TRS par jour",
                  labels={"index": "Jour", "trs": "TRS"})
    fig.add_hline(y=OBJECTIF, line_dash="dash", annotation_text="Objectif")
    fig.update_yaxes(tickformat=".0%", range=[0, 1])
    st.plotly_chart(fig, width="stretch")

    gauche, droite = st.columns(2)
    par_poste = trs_par(d, "poste").rename(columns=NOMS).reindex(["Matin", "Après-midi", "Nuit"]).dropna()
    fig = px.bar(par_poste, barmode="group", title="Les quatre taux par poste",
                 labels={"index": "Poste", "value": "Taux", "variable": ""})
    fig.update_yaxes(tickformat=".0%", range=[0, 1])
    gauche.plotly_chart(fig, width="stretch")

    arrets = d.groupby("cause_arret")["temps_arret_min"].sum().sort_values(ascending=False)
    fig = go.Figure([
        go.Bar(x=arrets.index, y=arrets.values, name="Minutes d'arrêt"),
        go.Scatter(x=arrets.index, y=arrets.cumsum() / arrets.sum(), name="Cumul", yaxis="y2"),
    ])
    fig.update_layout(title="Pareto des causes d'arrêt", yaxis_title="Minutes",
                      yaxis2={"overlaying": "y", "side": "right", "tickformat": ".0%", "range": [0, 1.02], "dtick": 0.25,
                              "showgrid": False},
                      legend={"orientation": "h", "y": 1.15})
    droite.plotly_chart(fig, width="stretch")

with onglet_qualite:
    en_quarantaine = anomalies["ligne"].nunique()
    colonnes = st.columns(3)
    colonnes[0].metric("Lignes reçues", len(brut))
    colonnes[1].metric("Lignes en quarantaine", en_quarantaine)
    colonnes[2].metric("Taux de conformité", pct(1 - en_quarantaine / len(brut)))
    st.write("Chaque règle vient du dictionnaire de données (obligatoire, minimum, maximum) ou d'un contrôle "
             "de cohérence entre colonnes. Une ligne qui en viole une seule est exclue du TRS.")
    par_regle = anomalies["regle"].value_counts()
    fig = px.bar(par_regle, orientation="h", title="Anomalies par règle",
                 labels={"index": "", "value": "Nombre d'anomalies", "regle": ""})
    fig.update_layout(showlegend=False, yaxis={"categoryorder": "total ascending"})
    st.plotly_chart(fig, width="stretch")
    st.dataframe(anomalies, hide_index=True)

with onglet_dico:
    st.write("Chaque colonne a une définition, une unité, des bornes et un service propriétaire, "
             "responsable de sa qualité.")
    st.dataframe(dico, hide_index=True)
