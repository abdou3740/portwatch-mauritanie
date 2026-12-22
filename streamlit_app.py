"""
Mauritania Port Watch: the trade of Mauritania by sea, week by week, with IMF PortWatch data.

This is a Streamlit web app, in English and in French. To run it on your computer:

    pip install -r requirements.txt
    streamlit run streamlit_app.py

The app has seven files:
- portwatch_i18n.py holds the two languages (English and French), dates and numbers,
- portwatch_download.py downloads the data from PortWatch,
- portwatch_data.py keeps the data and computes the tables,
- portwatch_charts.py draws the charts,
- portwatch_layout.py gives every page the same look (title band, bar of pages, cards, colours),
- portwatch_pages.py draws each page,
- streamlit_app.py (this file) loads the data and opens the page that the visitor chose.
"""
import streamlit as st

import portwatch_pages as pages
from portwatch_data import BACKUP_FILE, COUNTRY, compute, read_backup, try_portwatch
from portwatch_i18n import long_date, start_language, tr
from portwatch_layout import apply_style, footer, masthead, top_nav

start_language()  # English or French, from the web address or the button at the top right
APP_NAME = tr("Mauritania Port Watch", "Mauritanie Port Watch")

st.set_page_config(
    page_title=APP_NAME,
    page_icon="🚢",
    layout="wide",
    initial_sidebar_state="collapsed",
)
apply_style()


def get_data():
    """The PortWatch data, or the copy saved in the repository if PortWatch is busy or does not answer."""
    with st.spinner(tr("Downloading the data from PortWatch…", "Téléchargement des données de PortWatch…")):
        raw, downloaded_at, problem = try_portwatch(COUNTRY)
    if raw is not None:
        return raw, downloaded_at, None
    if BACKUP_FILE.exists():
        return read_backup(), None, problem
    st.error(tr("PortWatch did not answer, and there is no saved copy of the data. ",
                "PortWatch n'a pas répondu, et il n'y a pas de copie enregistrée des données. ") + problem)
    st.stop()


# The pages, in the order of the bar at the top. The address of a page (url_path) is the same in both languages.
all_pages = [
    st.Page(pages.overview, title=tr("Overview", "Vue d'ensemble"), url_path="overview", default=True),
    st.Page(pages.iron_ore, title=tr("Iron ore", "Minerai de fer"), url_path="iron-ore"),
    st.Page(pages.imports, title=tr("Imports", "Importations"), url_path="imports"),
    st.Page(pages.ports_page, title=tr("Ports", "Ports"), url_path="ports"),
    st.Page(pages.early_warning, title=tr("Early warning", "Alerte précoce"), url_path="early-warning"),
    st.Page(pages.data_page, title=tr("Data and limitations", "Données et limites"), url_path="data"),
    st.Page(pages.methodology, title=tr("Methodology", "Méthodologie"), url_path="methodology"),
    st.Page(pages.about, title=tr("About", "À propos"), url_path="about"),
]
pages.PAGES.update({
    "overview": all_pages[0], "ports": all_pages[3], "early_warning": all_pages[4], "data": all_pages[5],
})
current = st.navigation(all_pages, position="hidden")  # the bar of pages is drawn below, in the page

masthead(APP_NAME, tr("Trade by sea, week by week · IMF PortWatch data",
                      "Le commerce maritime, semaine après semaine · données FMI PortWatch"))
top_nav(all_pages, current, tr("Language of the site: English or French", "Langue du site : anglais ou français"))

raw, downloaded_at, problem = get_data()
with st.spinner(tr("Computing…", "Calcul en cours…")):
    pages.CONTEXT.update(
        r=compute(raw, pages.window_days()), raw=raw, downloaded_at=downloaded_at, problem=problem,
    )
if problem:
    saved_to = long_date(pages.CONTEXT["r"]["last_date"])
    if problem == "busy":
        reason = tr("PortWatch is very busy right now: its data service refuses requests when too many people "
                    "use it at the same time.",
                    "PortWatch est saturé en ce moment : son service de données refuse les demandes quand trop de "
                    "monde l'utilise en même temps.")
    else:
        reason = tr("PortWatch did not answer.", "PortWatch n'a pas répondu.")
    st.info(
        reason + " " + tr(f"The pages show the copy of the data saved with the app, to **{saved_to}**. "
                          "The app tries again by itself every 15 minutes.",
                          f"Les pages montrent la copie des données enregistrée avec l'application, au **{saved_to}**. "
                          "L'application réessaie toute seule toutes les 15 minutes."),
        icon=":material/cloud_off:",
    )

current.run()

footer(tr(
    "<b>Estimates</b> from the AIS signals of ships (IMF PortWatch). They are not official statistics "
    "of Mauritania or of the IMF.",
    "<b>Estimations</b> à partir des signaux AIS des navires (FMI PortWatch). Ce ne sont pas des statistiques "
    "officielles de la Mauritanie ni du FMI.",
))
