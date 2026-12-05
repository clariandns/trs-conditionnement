from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from trs import calculer_trs, controler

ICI = Path(__file__).parent
DICO = pd.read_csv(ICI / "dictionnaire.csv")
BONNE = {"horodatage": "2026-11-02 06:00", "poste": "Matin", "produit": "Flacon 250 mL",
         "temps_ouverture_min": 60, "temps_arret_min": 15, "cause_arret": "Réglage",
         "cadence_nominale_uph": 6000, "unites_produites": 3600, "unites_rebut": 180}


def test_trs_sur_un_cas_calcule_a_la_main():
    # 45 min de marche sur 60 ; 3600 produites pour 4500 théoriques ; 3420 bonnes sur 3600
    k = calculer_trs(pd.DataFrame([BONNE]))
    assert k["disponibilite"] == pytest.approx(0.75)
    assert k["performance"] == pytest.approx(0.80)
    assert k["qualite"] == pytest.approx(0.95)
    assert k["trs"] == pytest.approx(0.57)


def test_trs_sans_donnee_ne_divise_pas_par_zero():
    assert calculer_trs(pd.DataFrame([BONNE]).iloc[:0])["trs"] == 0


def test_ligne_correcte_sans_anomalie():
    assert controler(pd.DataFrame([BONNE]), DICO).empty


@pytest.mark.parametrize("defaut, regle", [
    ({"unites_produites": float("nan")}, "valeur manquante"),
    ({"unites_rebut": -5}, "inférieur au minimum (0)"),
    ({"temps_ouverture_min": 70}, "supérieur au maximum (60)"),
    ({"unites_rebut": 4000}, "rebuts > production"),
    ({"temps_arret_min": 90}, "arrêt > temps d'ouverture"),
    ({"unites_produites": 36000}, "production > capacité de la ligne"),
])
def test_chaque_defaut_est_detecte(defaut, regle):
    assert regle in controler(pd.DataFrame([BONNE | defaut]), DICO)["regle"].tolist()


def test_doublon_detecte_une_seule_fois():
    anomalies = controler(pd.DataFrame([BONNE, BONNE]), DICO)
    assert anomalies["regle"].tolist() == ["doublon"]
    assert anomalies["ligne"].tolist() == [1]


def test_le_dashboard_se_lance_sans_erreur():
    app = AppTest.from_file(str(ICI / "app.py")).run(timeout=60)
    assert not app.exception
    assert app.metric[0].label.startswith("TRS")
