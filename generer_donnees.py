"""Simule 30 jours d'une ligne de conditionnement (une ligne du fichier = une heure).

Des défauts de saisie sont injectés exprès : ce sont eux que le contrôle qualité doit retrouver.
Lancement : python generer_donnees.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

rng = np.random.default_rng(42)  # graine fixe : le fichier est reproductible
N = 30 * 24
CADENCES = {"Flacon 250 mL": 6000, "Flacon 500 mL": 4200}  # unités par heure
CAUSES = {"Bourrage étiqueteuse": 0.40, "Panne remplisseuse": 0.25, "Manque matière": 0.20, "Réglage": 0.15}

heures = pd.date_range("2026-11-02 06:00", periods=N, freq="h")
h = heures.hour.to_numpy()
rang = np.arange(N)
poste = np.select([(h >= 6) & (h < 14), (h >= 14) & (h < 22)], ["Matin", "Après-midi"], default="Nuit")
nuit = poste == "Nuit"
produit = np.where((rang // 48) % 2 == 0, "Flacon 250 mL", "Flacon 500 mL")  # campagne de 2 jours
ouverture = np.where(np.isin(h, [2, 10, 18]), 40, 60)  # pause planifiée de 20 min par poste

# Arrêts non planifiés : plus fréquents la nuit
en_arret = rng.random(N) < np.where(nuit, 0.55, 0.40)
arret = np.where(en_arret, np.minimum(rng.exponential(15, N).round() + 1, ouverture), 0)
cause = pd.Series(rng.choice(list(CAUSES), N, p=list(CAUSES.values()))).where(en_arret)
changement = (rang % 48 == 0) & (rang > 0)
arret[changement] = 45
cause[changement] = "Changement de format"

cadence = pd.Series(produit).map(CADENCES).to_numpy()
rendement = np.clip(rng.normal(np.where(nuit, 0.82, 0.88), 0.04), 0.5, 1)
produites = (cadence * (ouverture - arret) / 60 * rendement).round()
rebut = (produites * rng.beta(2, 60, N)).round()

df = pd.DataFrame({
    "horodatage": heures, "poste": poste, "produit": produit,
    "temps_ouverture_min": ouverture, "temps_arret_min": arret, "cause_arret": cause,
    "cadence_nominale_uph": cadence, "unites_produites": produites, "unites_rebut": rebut,
})

# Défauts injectés
i = rng.choice(N, 29, replace=False)
df.loc[i[:6], "unites_produites"] = np.nan                           # compteur non relevé
df.loc[i[6:11], "unites_rebut"] = -5                                 # valeur négative
df.loc[i[11:16], "unites_rebut"] = df["unites_produites"] + 50       # plus de rebuts que de production
df.loc[i[16:20], "temps_arret_min"] = 90                             # arrêt plus long que l'heure
df.loc[i[20:24], "unites_produites"] *= 10                           # zéro en trop à la saisie
df = pd.concat([df, df.loc[i[24:]]]).sort_values("horodatage")       # lignes envoyées deux fois

sortie = Path(__file__).parent / "data" / "production.csv"
sortie.parent.mkdir(exist_ok=True)
df.to_csv(sortie, index=False)
print(f"{len(df)} lignes écrites dans {sortie}")
