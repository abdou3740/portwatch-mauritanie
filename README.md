# Commerce maritime de la Mauritanie : application Streamlit (IMF PortWatch)

Application web qui télécharge les données IMF PortWatch des ports mauritaniens et affiche :
le minerai de fer exporté depuis janvier, les 8 indicateurs d'alerte (derniers 28 jours vs fourchette 2019–N-2),
les importations par type de navire et le bilan par port.

Les données se mettent à jour toutes seules : l'application les garde 6 heures, puis les télécharge à nouveau.
Si PortWatch ne répond pas, elle affiche la copie de secours `data/portwatch_mrt_daily_backup.csv` avec un avertissement.

## Fichiers

| Fichier | Rôle |
|---|---|
| `streamlit_app.py` | l'application (même méthode que le notebook Colab) |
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
