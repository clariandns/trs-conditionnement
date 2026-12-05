"""Contrôle qualité des données de production et calcul du TRS."""
import pandas as pd

CLE = "horodatage"
TOLERANCE_CAPACITE = 1.1  # une ligne peut dépasser un peu sa cadence nominale, pas de 10 %


def controler(df: pd.DataFrame, dico: pd.DataFrame) -> pd.DataFrame:
    """Retourne une ligne par anomalie : numéro de ligne, règle violée, colonne, valeur."""
    anomalies = []

    def noter(masque, regle, colonne):
        for i in df.index[masque]:
            anomalies.append({"ligne": i, CLE: df.at[i, CLE], "regle": regle, "colonne": colonne,
                              "valeur": str(df.at[i, colonne])})

    # Règles lues dans le dictionnaire de données
    for r in dico.itertuples():
        if r.obligatoire:
            noter(df[r.colonne].isna(), "valeur manquante", r.colonne)
        if pd.notna(r.min):
            noter(df[r.colonne] < r.min, f"inférieur au minimum ({r.min:g})", r.colonne)
        if pd.notna(r.max):
            noter(df[r.colonne] > r.max, f"supérieur au maximum ({r.max:g})", r.colonne)

    # Règles de cohérence entre colonnes
    noter(df.duplicated(CLE), "doublon", CLE)
    noter(df["unites_rebut"] > df["unites_produites"], "rebuts > production", "unites_rebut")
    noter(df["temps_arret_min"] > df["temps_ouverture_min"], "arrêt > temps d'ouverture", "temps_arret_min")
    capacite = df["cadence_nominale_uph"] * df["temps_ouverture_min"] / 60
    noter(df["unites_produites"] > capacite * TOLERANCE_CAPACITE, "production > capacité de la ligne",
          "unites_produites")
    return pd.DataFrame(anomalies, columns=["ligne", CLE, "regle", "colonne", "valeur"])


def calculer_trs(df: pd.DataFrame) -> dict[str, float]:
    """TRS = disponibilité x performance x qualité, sur des lignes déjà contrôlées."""
    ouverture = df["temps_ouverture_min"].sum()
    marche = df["temps_ouverture_min"] - df["temps_arret_min"]
    theorique = (df["cadence_nominale_uph"] * marche / 60).sum()
    produites = df["unites_produites"].sum()
    disponibilite = marche.sum() / ouverture if ouverture else 0.0
    performance = produites / theorique if theorique else 0.0
    qualite = (produites - df["unites_rebut"].sum()) / produites if produites else 0.0
    return {"disponibilite": disponibilite, "performance": performance, "qualite": qualite,
            "trs": disponibilite * performance * qualite}


def trs_par(df: pd.DataFrame, cle) -> pd.DataFrame:
    """Les quatre taux pour chaque valeur de `cle` (un nom de colonne ou une série)."""
    return pd.DataFrame({k: calculer_trs(g) for k, g in df.groupby(cle)}).T
