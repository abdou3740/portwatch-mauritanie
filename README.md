# Mauritania Port Watch : le commerce maritime de la Mauritanie (application Streamlit, IMF PortWatch)

Application web qui télécharge les données IMF PortWatch des ports mauritaniens. Elle est organisée comme un
site : un bandeau de titre, une barre de pages en haut, des fiches chiffres et des panneaux blancs. 8 pages :

- **Overview** : 4 chiffres clés, la carte des ports avec leur tableau (un clic sur un port ou une ligne ouvre
  la page du port), la part de chaque port, et les 8 indicateurs des dernières semaines.
- **Iron ore** : minerai exporté depuis janvier, année par année ; rang de l'année ; nombre de navires et
  tonnage moyen par escale ; comparaison mois par mois ; tableau.
- **Imports** : importations par type de navire ou par port, en tonnes ou en part du total ; cumul depuis janvier
  comparé à l'an dernier ; tableau mois par mois.
- **Ports** : un port à la fois, choisi avec l'année dans la barre de filtres (adresse du type
  `…/ports?port=nouakchott&year=2024`) : chiffres clés, mois par type de navire, années comparées aux mêmes dates.
- **Early warning** : les 8 indicateurs d'alerte comparés à la fourchette 2019–N-2, pour une période de 7 à 91 jours.
- **Data and limitations** : catalogue des données, disponibilité par port et par année, sources, limites,
  fichiers CSV à télécharger et bouton pour retélécharger les données.
- **Methodology** : la démarche, des signaux des navires aux tonnes, les calculs de l'application, un glossaire.
- **About** : ce que contient chaque page.

Les données se mettent à jour toutes seules : l'application les garde 6 heures, puis les télécharge à nouveau.
Si PortWatch ne répond pas, elle affiche la copie de secours `data/portwatch_mrt_daily_backup.csv` avec un avertissement.

## Fichiers

| Fichier | Rôle |
|---|---|
| `streamlit_app.py` | le point d'entrée : charge les données, affiche le bandeau et la barre de pages, ouvre la page choisie |
| `portwatch_pages.py` | le contenu de chaque page |
| `portwatch_layout.py` | l'apparence commune : couleurs, bandeau, barre de pages, fiches chiffres, panneaux, tableaux |
| `portwatch_data.py` | le téléchargement des données et les calculs (même méthode que le notebook Colab) |
| `portwatch_charts.py` | les graphiques |
| `requirements.txt` | les bibliothèques à installer |
| `.streamlit/config.toml` | les couleurs (thème clair, bleu #257de0) |
| `data/portwatch_mrt_daily_backup.csv` | copie de secours des données (au 11 déc. 2026) |

## Lancer sur votre ordinateur

```bash
pip install -r requirements.txt
```

```bash
streamlit run streamlit_app.py
```

L'application s'ouvre dans le navigateur à l'adresse http://localhost:8501.

## Mettre en ligne (Streamlit Community Cloud, gratuit)

1. Allez sur https://share.streamlit.io et connectez-vous avec votre compte GitHub.
2. Ce dépôt est privé : acceptez que Streamlit accède à vos dépôts privés quand il le demande.
3. Cliquez **Create app**, puis choisissez le dépôt `abdou3740/portwatch-mauritanie`, la branche `main`
   et le fichier `streamlit_app.py`.
4. Choisissez l'adresse de l'application (par exemple `portwatch-mauritanie.streamlit.app`), puis cliquez **Deploy**.
5. Vérifiez ensuite dans les réglages de partage de l'application (**Share**) qui peut la voir.

Chaque modification envoyée sur GitHub met l'application à jour. Une application gratuite se met en veille
si personne ne la visite pendant un moment : elle se réveille à la visite suivante (quelques secondes).
