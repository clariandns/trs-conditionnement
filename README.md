# TRS d'une ligne de conditionnement, avec contrôle de la qualité des données

[![tests](https://github.com/clariandns/trs-conditionnement/actions/workflows/tests.yml/badge.svg)](https://github.com/clariandns/trs-conditionnement/actions/workflows/tests.yml)

![Le dashboard : les quatre taux et le TRS par jour face à l'objectif](docs/capture.png)

Un indicateur de production ne vaut que ce que valent ses données. Ce projet calcule le TRS (taux de rendement synthétique) d'une ligne de conditionnement, mais seulement après avoir contrôlé chaque ligne de données par rapport à un dictionnaire de données. Les lignes douteuses sont mises en quarantaine et affichées, pas corrigées en silence.

Les données sont simulées : 30 jours de production, une ligne par heure, deux formats de flacon, trois postes.

## Ce que montre le dashboard

| Onglet | Contenu |
|---|---|
| TRS | Les quatre taux, le TRS par jour face à l'objectif, la comparaison des postes, le Pareto des causes d'arrêt |
| Qualité des données | Nombre de lignes en quarantaine, taux de conformité, anomalies par règle, détail de chaque anomalie |
| Dictionnaire de données | Définition, unité, bornes et service propriétaire de chaque colonne |

## Le calcul

TRS = disponibilité × performance × qualité

- Disponibilité = temps de marche / temps d'ouverture
- Performance = unités produites / unités théoriques à la cadence nominale
- Qualité = unités bonnes / unités produites

Sur le jeu simulé : TRS de 72,0 % pour un objectif de 75 %, tiré vers le bas par le poste de nuit.

## La gouvernance des données

- `dictionnaire.csv` décrit chaque colonne et nomme le service qui en répond (Production, Maintenance, Qualité, Méthodes).
- Les contrôles « obligatoire », « minimum » et « maximum » sont lus dans ce dictionnaire : changer une borne ne demande pas de toucher au code.
- Quatre contrôles de cohérence s'y ajoutent : doublons, rebuts supérieurs à la production, arrêt plus long que le temps d'ouverture, production au-delà de la capacité de la ligne.
- Une ligne qui viole une règle est exclue du TRS et reste visible dans l'onglet qualité. Ici, 29 lignes sur 725 sont en quarantaine (96,0 % de conformité).

Le générateur injecte volontairement ces défauts : le contrôle doit tous les retrouver, et les tests le vérifient.

## Lancer le projet

Avec [uv](https://docs.astral.sh/uv/) :

```bash
uv run streamlit run app.py
```

```bash
uv run pytest
```

```bash
uv run python generer_donnees.py
```

La dernière commande régénère `data/production.csv` (graine fixe, résultat identique à chaque fois).

Sous Windows ARM, `pyarrow` n'a pas de version précompilée : ajouter `--python cpython-3.13-windows-x86_64` après `uv run`.

## Fichiers

| Fichier | Rôle |
|---|---|
| `generer_donnees.py` | Simule la ligne et injecte les défauts de saisie |
| `dictionnaire.csv` | Dictionnaire de données |
| `trs.py` | Contrôle qualité et calcul du TRS |
| `app.py` | Dashboard Streamlit |
| `test_trs.py` | Tests : calcul vérifié à la main, détection de chaque défaut, lancement du dashboard |

## Limites

- Données simulées : les ordres de grandeur sont plausibles, pas mesurés.
- Une seule cause d'arrêt par heure.
- Le TRS suit la décomposition habituelle en trois taux ; les temps détaillés de la norme NF E60-182 ne sont pas tous modélisés.

Python 3.13, pandas 3.1, Streamlit 1.68, Plotly 7.2.
