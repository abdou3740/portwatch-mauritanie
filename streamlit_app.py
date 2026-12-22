"""
Mauritania Port Watch: the trade of Mauritania by sea, week by week, with IMF PortWatch data.

This is a Streamlit web app. To run it on your computer:

    pip install -r requirements.txt
    streamlit run streamlit_app.py

The app has five files:
- portwatch_data.py downloads the data and computes the tables,
- portwatch_charts.py draws the charts,
- portwatch_layout.py gives every page the same look (title band, bar of pages, cards),
- portwatch_pages.py draws each page,
- streamlit_app.py (this file) loads the data and opens the page that the visitor chose.
"""
import streamlit as st

import portwatch_pages as pages
from portwatch_data import BACKUP_FILE, COUNTRY, compute, download_portwatch, long_date, read_backup
from portwatch_layout import apply_style, footer, masthead, top_nav

st.set_page_config(
    page_title="Mauritania Port Watch",
    page_icon="🚢",
    layout="wide",
    initial_sidebar_state="collapsed",
)
apply_style()


def get_data():
    """The PortWatch data, or the backup copy if PortWatch does not answer."""
    if "portwatch_problem" not in st.session_state:
        try:
            raw, downloaded_at = download_portwatch(COUNTRY)
            return raw, downloaded_at, None
        except Exception as problem:
            # Do not try again for this visitor: each try is slow. A button on the data page tries again.
            st.session_state["portwatch_problem"] = str(problem)
    if BACKUP_FILE.exists():
        return read_backup(), None, st.session_state["portwatch_problem"]
    st.error(f"PortWatch did not answer, and there is no backup copy. {st.session_state['portwatch_problem']}")
    st.stop()


# The pages, in the order of the bar at the top.
all_pages = [
    st.Page(pages.overview, title="Overview", url_path="overview", default=True),
    st.Page(pages.iron_ore, title="Iron ore", url_path="iron-ore"),
    st.Page(pages.imports, title="Imports", url_path="imports"),
    st.Page(pages.ports_page, title="Ports", url_path="ports"),
    st.Page(pages.early_warning, title="Early warning", url_path="early-warning"),
    st.Page(pages.data_page, title="Data and limitations", url_path="data"),
    st.Page(pages.methodology, title="Methodology", url_path="methodology"),
    st.Page(pages.about, title="About", url_path="about"),
]
pages.PAGES.update({
    "overview": all_pages[0], "ports": all_pages[3], "early_warning": all_pages[4], "data": all_pages[5],
})
current = st.navigation(all_pages, position="hidden")  # the bar of pages is drawn below, in the page

masthead("Mauritania Port Watch", "Trade by sea, week by week · IMF PortWatch data")
top_nav(all_pages, current)

raw, downloaded_at, problem = get_data()
pages.CONTEXT.update(
    r=compute(raw, pages.window_days()), raw=raw, downloaded_at=downloaded_at, problem=problem,
)
if problem:
    st.warning(
        f"PortWatch did not answer, so the app shows a saved copy of the data (to "
        f"{long_date(pages.CONTEXT['r']['last_date'])}). To try again, open **Data and limitations**, "
        "then **Datasets**.",
        icon=":material/cloud_off:",
    )

current.run()

footer(
    "<b>Estimates</b> from the AIS signals of ships (IMF PortWatch). They are not official statistics "
    "of Mauritania or of the IMF."
)
