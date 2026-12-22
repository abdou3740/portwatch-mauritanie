# Mauritania Port Watch : le commerce maritime de la Mauritanie (application Streamlit, IMF PortWatch)

Application web qui télécharge les données IMF PortWatch des ports mauritaniens. Elle est organisée comme un
site : un bandeau de titre, une barre de pages en haut, des fiches chiffres et des panneaux blancs.

**Deux langues.** Le bouton **EN / FR**, en haut à droite, affiche tout le site en anglais ou en français : textes,
graphiques, noms des mois, dates et nombres (`8,37 Mt`, `1 000 kt`, `24 %` en français). Le français est la
langue par défaut. Le choix reste quand on change de page, et il est gardé dans l'adresse (`?lang=fr` ou
`?lang=en`) : un lien partagé s'ouvre dans la même langue.

**Couleurs de l'ANSADE.** Les couleurs viennent de la charte du site de l'ANSADE (ansade.mr) : vert #096D09
(bandeau, titres, année en cours), jaune #FFBF00 (#E3A400 dans les graphiques, pour l'année précédente),
rouge #E3260D et gris #A6A6A6 (années plus anciennes), avec un pied de page sombre. Ces couleurs restent faciles
à distinguer, y compris pour les personnes daltoniennes. L'application n'utilise ni le logo ni le nom de l'ANSADE
comme marque : ce n'est pas un produit de l'ANSADE, et ses chiffres ne sont pas des statistiques officielles.

8 pages (noms en français / en anglais) :

- **Vue d'ensemble / Overview** : 4 chiffres clés, la carte des ports avec leur tableau (un clic sur un port ou une ligne ouvre
  la page du port), la part de chaque port, et les 8 indicateurs des dernières semaines.
- **Minerai de fer / Iron ore** : minerai exporté depuis janvier, année par année ; rang de l'année ; nombre de navires et
  tonnage moyen par escale ; comparaison mois par mois ; tableau.
- **Importations / Imports** : importations par type de navire ou par port, en tonnes ou en part du total ; cumul depuis janvier
  comparé à l'an dernier ; tableau mois par mois.
- **Ports** : un port à la fois, choisi avec l'année dans la barre de filtres (adresse du type
  `…/ports?port=nouakchott&year=2024`) : chiffres clés, mois par type de navire, années comparées aux mêmes dates.
- **Alerte précoce / Early warning** : les 8 indicateurs d'alerte comparés à la fourchette 2019–N-2, pour une période de 7 à 91 jours.
- **Données et limites / Data and limitations** : catalogue des données, disponibilité par port et par année, sources, limites,
  fichiers CSV à télécharger et bouton pour retélécharger les données.
- **Méthodologie / Methodology** : la démarche, des signaux des navires aux tonnes, les calculs de l'application, un glossaire.
- **À propos / About** : ce que contient chaque page, les langues et les couleurs.

## Mise à jour des données

- L'application télécharge les données de PortWatch, les garde 6 heures, puis les télécharge à nouveau.
- PortWatch est gratuit, mais son service de données n'accepte qu'un nombre limité de demandes par minute, pour
  **tous ses utilisateurs ensemble**. Quand il est saturé, il répond « 429 : trop de demandes ». L'application
  montre alors la copie `data/portwatch_mrt_daily_backup.csv`, l'indique en haut de la page, et réessaie au plus
  toutes les 15 minutes (les visiteurs n'attendent pas à chaque fois).
- Pour que cette copie reste récente, **GitHub la met à jour** du mardi au vendredi à 18 h 47 (heure de Nouakchott) :
  le fichier `.github/workflows/update-data.yml` lance `scripts/update_data.py`, qui attend PortWatch jusqu'à
  20 minutes et vérifie la nouvelle copie. Si les données ont changé, GitHub enregistre la nouvelle copie dans le
  dépôt, et Streamlit Cloud met l'application à jour tout seul. Pour la lancer tout de suite : onglet **Actions**
  du dépôt, **Update the PortWatch data**, bouton **Run workflow**. Ce travail utilise quelques minutes du quota
  gratuit de GitHub Actions ; pour l'arrêter, désactivez-le dans le même onglet.
- Sur votre ordinateur, la même mise à jour se lance avec `python scripts/update_data.py --minutes 20`.

## Fichiers

| Fichier | Rôle |
|---|---|
| `streamlit_app.py` | le point d'entrée : charge les données, affiche le bandeau et la barre de pages, ouvre la page choisie |
| `portwatch_pages.py` | le contenu de chaque page |
| `portwatch_i18n.py` | les deux langues : la fonction `tr("anglais", "français")`, les mois, les dates et les nombres |
| `portwatch_layout.py` | l'apparence commune : couleurs de l'ANSADE, bandeau, barre de pages avec le bouton EN / FR, fiches chiffres, panneaux, tableaux |
| `portwatch_download.py` | le téléchargement des données de PortWatch (il sait attendre quand PortWatch est saturé) |
| `portwatch_data.py` | les données gardées en mémoire et les calculs (même méthode que le notebook Colab) |
| `portwatch_charts.py` | les graphiques |
| `requirements.txt` | les bibliothèques à installer |
| `.streamlit/config.toml` | le thème (clair, vert ANSADE #096D09) |
| `data/portwatch_mrt_daily_backup.csv` | copie des données, montrée quand PortWatch est saturé, mise à jour par GitHub |
| `scripts/update_data.py` | enregistre une nouvelle copie des données (lancé par GitHub, ou à la main) |
| `.github/workflows/update-data.yml` | le travail GitHub qui lance ce script du mardi au vendredi |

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

## Ajouter ou changer un texte

Chaque texte est écrit deux fois, en anglais puis en français, avec `tr()` :

```python
st.caption(tr("Since 1 January.", "Depuis le 1er janvier."))
```

Pour un nombre, utilisez les fonctions de `portwatch_data.py` (`tonnes`, `percent`, `whole_number`) : elles
mettent la virgule et les espaces à la française. Pour une date, utilisez celles de `portwatch_i18n.py`
(`long_date`, `day_month`, `short_date`…).
