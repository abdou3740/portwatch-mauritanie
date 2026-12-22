"""
Mauritania Port Watch: the trade of Mauritania by sea, week by week, with IMF PortWatch data.

This is a Streamlit web app, in English and in French. To run it on your computer:

    pip install -r requirements.txt
    streamlit run streamlit_app.py

The app has six files:
- portwatch_i18n.py holds the two languages (English and French), dates and numbers,
- portwatch_data.py downloads the data and computes the tables,
- portwatch_charts.py draws the charts,
- portwatch_layout.py gives every page the same look (title band, bar of pages, cards, colours),
- portwatch_pages.py draws each page,
- streamlit_app.py (this file) loads the data and opens the page that the visitor chose.
"""
import streamlit as st

import portwatch_pages as pages
from portwatch_data import BACKUP_FILE, COUNTRY, compute, download_portwatch, read_backup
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
    """The PortWatch data, or the backup copy if PortWatch does not answer."""
    if "portwatch_problem" not in st.session_state:
        try:
            with st.spinner(tr("Downloading the data from PortWatch…", "Téléchargement des données de PortWatch…")):
                raw, downloaded_at = download_portwatch(COUNTRY)
            return raw, downloaded_at, None
        except Exception as problem:
            # Do not try again for this visitor: each try is slow. A button on the data page tries again.
            st.session_state["portwatch_problem"] = str(problem)
    if BACKUP_FILE.exists():
        return read_backup(), None, st.session_state["portwatch_problem"]
    st.error(tr("PortWatch did not answer, and there is no backup copy. ",
                "PortWatch n'a pas répondu, et il n'y a pas de copie de secours. ")
             + st.session_state["portwatch_problem"])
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
    st.warning(
        tr(f"PortWatch did not answer, so the app shows a saved copy of the data (to "
           f"{long_date(pages.CONTEXT['r']['last_date'])}). To try again, open **Data and limitations**, "
           "then **Datasets**.",
           f"PortWatch n'a pas répondu : l'application montre une copie enregistrée des données (au "
           f"{long_date(pages.CONTEXT['r']['last_date'])}). Pour réessayer, ouvrez **Données et limites**, "
           "puis **Jeux de données**."),
        icon=":material/cloud_off:",
    )

current.run()

footer(tr(
    "<b>Estimates</b> from the AIS signals of ships (IMF PortWatch). They are not official statistics "
    "of Mauritania or of the IMF.",
    "<b>Estimations</b> à partir des signaux AIS des navires (FMI PortWatch). Ce ne sont pas des statistiques "
    "officielles de la Mauritanie ni du FMI.",
))
