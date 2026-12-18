"""
Mauritania maritime trade: a weekly tracker with IMF PortWatch data.

This is a Streamlit web app. To run it on your computer:

    pip install -r requirements.txt
    streamlit run streamlit_app.py

The app has three files:
- portwatch_data.py downloads the data and computes the tables,
- portwatch_charts.py draws the charts,
- streamlit_app.py (this file) builds the page.
"""
import pandas as pd
import streamlit as st

from portwatch_charts import (
    imports_chart,
    imports_ytd_chart,
    norms_chart,
    norms_detail_chart,
    ore_chart,
    ore_months_chart,
    ore_years_chart,
    ports_map,
    ports_monthly_chart,
    ports_share_chart,
    recent_chart,
)
from portwatch_data import (
    BACKUP_FILE,
    COUNTRY,
    SERIES,
    SHIP_TYPES,
    change_pct,
    compute,
    download_portwatch,
    long_date,
    ordinal,
    percent,
    read_backup,
    show_value,
    tonnes,
    whole_number,
)

st.set_page_config(
    page_title="Mauritania maritime trade · PortWatch",
    page_icon="🚢",
    layout="wide",
)

CHART_CONFIG = {"displaylogo": False}


def show_chart(figure):
    # theme=None keeps the colors of the chart instead of the Streamlit colors.
    st.plotly_chart(figure, theme=None, config=CHART_CONFIG)


def show_table(table):
    """A table with the first column on the left and the numbers on the right."""
    table = table.reset_index()
    config = {column: st.column_config.TextColumn(alignment="right") for column in table.columns[1:]}
    st.dataframe(table, hide_index=True, column_config=config, width="content")


def get_data():
    """The PortWatch data, or the backup copy if PortWatch does not answer."""
    if "portwatch_problem" not in st.session_state:
        try:
            raw, downloaded_at = download_portwatch(COUNTRY)
            return raw, downloaded_at, None
        except Exception as problem:
            # Do not try again for this visitor: each try is slow. The button in the side panel tries again.
            st.session_state["portwatch_problem"] = str(problem)
    if BACKUP_FILE.exists():
        return read_backup(), None, st.session_state["portwatch_problem"]
    st.error(f"PortWatch did not answer, and there is no backup copy. {st.session_state['portwatch_problem']}")
    st.stop()


# =============================================================================
# Side panel
# =============================================================================

with st.sidebar:
    st.header("Settings")
    window_days = st.select_slider(
        "Length of the recent period (days)",
        options=[7, 14, 28, 56, 91],
        value=28,
        help="The key numbers and the 'Recent period' tab compare the total of the last days with past years. "
             "28 days is a good choice: with 7 days, one big ship changes the total a lot.",
    )
    if st.button("Download the data again", icon=":material/refresh:"):
        st.cache_data.clear()
        st.session_state.pop("portwatch_problem", None)
        st.rerun()
    st.caption(
        "The app downloads the PortWatch data by itself every 6 hours. "
        "PortWatch adds new data once a week, usually on Tuesday."
    )

raw, downloaded_at, problem = get_data()
r = compute(raw, window_days)
LAST_DATE, YEAR, FIRST_YEAR = r["last_date"], r["year"], r["first_year"]
window, ore_by_year, ports, spark = r["window"], r["ore_by_year"], r["ports"], r["spark"]
outside = window[window["status"].str.contains("above|below")]
ore_this_year = ore_by_year.loc[YEAR, "year_to_date"]
ore_change = ore_by_year.loc[YEAR, "change_pct"]

# =============================================================================
# Title, summary and key numbers
# =============================================================================

st.title("Mauritania maritime trade")
st.caption(
    f"Weekly tracker with IMF PortWatch data · Data to **{long_date(LAST_DATE)}** · "
    "Estimates from the AIS signals of ships, not customs statistics."
)
if problem:
    st.warning(
        f"PortWatch did not answer, so the app shows a saved copy of the data (to {long_date(LAST_DATE)}). "
        "Click **Download the data again** in the side panel to try again.",
        icon=":material/cloud_off:",
    )

unusual = "; ".join(
    f"{SERIES[key][0].lower()}{SERIES[key][1:]} ({row['status'][2:]})" for key, row in outside.iterrows()
)
st.markdown(
    f"Since 1 January, Nouadhibou has exported **{tonnes(ore_this_year)}** of dry bulk (mostly iron ore), "
    f"**{percent(ore_change)}** compared with the same date in {YEAR - 1}. "
    f"Over the last {window_days} days, **{len(outside)} of {len(window)}** numbers are outside their "
    f"{FIRST_YEAR}–{YEAR - 2} range" + (f": {unusual}." if unusual else ".")
)


def key_number(column, label, value, change, description, help_text, chart, chart_type):
    column.metric(
        label, value,
        delta=None if change is None or pd.isna(change) else percent(change),
        delta_description=description, delta_color="primary",
        help=help_text, border=True, chart_data=chart, chart_type=chart_type,
    )


columns = st.columns(5)
key_number(
    columns[0], "Iron ore since 1 Jan", tonnes(ore_this_year), ore_change, f"vs {YEAR - 1}",
    f"Dry bulk loaded at Nouadhibou (mostly SNIM iron ore), compared with the same date in {YEAR - 1}. "
    "Small chart: the ore exported each week, over the last 52 weeks.",
    [v / 1e3 for v in spark["ore_weekly"]], "bar",
)
for column, key, label in [
    (columns[1], "imports_total", "Imports"),
    (columns[2], "exports_total", "Exports"),
    (columns[3], "port_calls", "Port calls"),
]:
    key_number(
        column, f"{label}, last {window_days} days", show_value(key, window.loc[key, "this_year"]),
        window.loc[key, "change_pct"], f"vs {YEAR - 1}",
        f"All ports, compared with the same days in {YEAR - 1}. Small chart: the total of the last {window_days} days, once a week, over the last 52 weeks.",
        spark[key], "area",
    )
above = int(outside["status"].str.startswith("▲").sum())
below = len(outside) - above
columns[4].metric(
    "Outside usual range", f"{len(outside)} of {len(window)}",
    delta=f"▲ {above} above · ▼ {below} below", delta_arrow="off", delta_color="primary",
    help=(f"Numbers whose last {window_days} days are higher or lower than in every year of "
          f"{FIRST_YEAR}–{YEAR - 2}: " + (unusual or "none") + ". "
          "Small chart: how many of the 8 numbers were outside their range, week by week since 1 January."),
    border=True, chart_data=spark["outside"], chart_type="bar",
)

# =============================================================================
# Tabs
# =============================================================================

tab_ore, tab_recent, tab_imports, tab_ports, tab_method = st.tabs(
    ["Iron ore", "Recent period", "Imports", "Ports", "Data and method"]
)

with tab_ore:
    show_chart(ore_chart(r))
    st.caption(
        "**How to read it:** each line adds up the tonnes exported since 1 January. Blue is this year, "
        "orange is last year, grey are the older years. Each step up is one ship being loaded."
    )

    # Is there more ore because there are more ships, or because each ship carries more?
    ships = r["ore_ships"]
    calls_now, calls_before = ships.loc[YEAR, "calls"], ships.loc[YEAR - 1, "calls"]
    load_now, load_before = ships.loc[YEAR, "per_call"], ships.loc[YEAR - 1, "per_call"]
    rank = int((ore_by_year["year_to_date"] > ore_this_year).sum()) + 1
    best_year = int(ore_by_year["year_to_date"].idxmax())
    first, second, third = st.columns(3)
    first.metric(
        f"{YEAR} compared with the other years", f"{ordinal(rank)} of {len(ore_by_year)}",
        delta=(f"best year at this date since {FIRST_YEAR}" if best_year == YEAR else
               f"best: {best_year}, {tonnes(ore_by_year.loc[best_year, 'year_to_date'])}"),
        delta_arrow="off", delta_color="gray", border=True,
        help=f"Rank of {YEAR} among the years {FIRST_YEAR}–{YEAR}, for the ore exported from 1 January "
             f"to {LAST_DATE.day} {LAST_DATE:%B}.",
    )
    second.metric(
        "Dry bulk ship calls at Nouadhibou", whole_number(calls_now),
        delta=percent(change_pct(calls_now, calls_before)), delta_description=f"vs same date {YEAR - 1}",
        delta_color="primary", border=True,
        help="Visits of dry bulk ships (the ships that load the ore) since 1 January.",
    )
    third.metric(
        "Ore per ship call", tonnes(load_now),
        delta=percent(change_pct(load_now, load_before)), delta_description=f"vs same date {YEAR - 1}",
        delta_color="primary", border=True,
        help="Ore exported divided by the dry bulk ship calls. A higher number means bigger loads.",
    )
    left, right = st.columns(2)
    with left:
        show_chart(ore_years_chart(r))
    with right:
        show_chart(ore_months_chart(r))
    with st.expander("See the table"):
        show_table(pd.DataFrame({
            "Year": ore_by_year.index.astype(str),
            f"1 Jan to {LAST_DATE.day} {LAST_DATE:%b}": ore_by_year["year_to_date"].map(tonnes).values,
            "Change on a year": ore_by_year["change_pct"].map(percent).values,
            "Full year": ore_by_year["full_year"].map(tonnes).values,
            "Dry bulk ship calls": r["ore_ships"]["calls"].reindex(ore_by_year.index).map(whole_number).values,
            "Ore per ship call": r["ore_ships"]["per_call"].reindex(ore_by_year.index).map(tonnes).values,
        }).set_index("Year"))

with tab_recent:
    show_chart(recent_chart(r))
    st.caption(
        f"**How to read it:** each row is one of the 8 numbers. 100% is the average of {FIRST_YEAR}–{YEAR - 2} "
        f"for the same {window_days} days. A blue dot outside the grey bar (▲ or ▼) is unusual for this time "
        "of the year: look more closely at this number. **Known problem:** since early 2025, PortWatch shows "
        "very low tanker tonnes at Nouakchott, while tankers still visit the port. This is probably a "
        "measurement problem."
    )
    names = {"All 8 numbers": None} | {name.replace(" (number)", ""): key for key, name in SERIES.items()}
    choice = st.selectbox("See the numbers through the year", list(names), key="series_choice")
    show_chart(norms_chart(r) if names[choice] is None else norms_detail_chart(r, names[choice]))
    with st.expander("See the table"):
        show_table(pd.DataFrame({
            "Series": [SERIES[s] for s in window.index],
            f"Last {window_days} days": [show_value(s, v) for s, v in window["this_year"].items()],
            "Change on a year": window["change_pct"].map(percent).values,
            "Lowest (reference)": [show_value(s, v) for s, v in window["min"].items()],
            "Highest (reference)": [show_value(s, v) for s, v in window["max"].items()],
            "Status": window["status"].values,
        }).set_index("Series"))

with tab_imports:
    group_column, unit_column, _ = st.columns([1, 1, 2])
    group = group_column.segmented_control(
        "Group by", ["Type of ship", "Port"], default="Type of ship", required=True, key="imports_group",
    )
    unit = unit_column.segmented_control(
        "Show", ["Tonnes", "Share of the total"], default="Tonnes", required=True, key="imports_unit",
    )
    show_chart(imports_chart(r, by_port=group == "Port", share=unit != "Tonnes"))
    st.caption(
        "Dry bulk: loose goods such as grain or cement. Container: boxes with many kinds of goods. "
        "Tanker: mostly fuel. Ro-ro: vehicles. The current month is left out until it is finished."
    )
    show_chart(imports_ytd_chart(r))
    with st.expander("See the numbers"):
        monthly = r["monthly"]
        show_table(pd.DataFrame(
            {label: monthly[key].map(tonnes).values for key, label in SHIP_TYPES.items()}
            | {"Total": monthly.sum(axis=1).map(tonnes).values},
            index=pd.Index(monthly.index.strftime("%b %Y"), name="Month"),
        ).iloc[::-1])

with tab_ports:
    left, right = st.columns([5, 6], gap="large")
    with left:
        show_chart(ports_map(r))
    with right:
        st.markdown(f"**From 1 January to {long_date(LAST_DATE)}**")
        show_table(pd.DataFrame({
            "Port calls": ports["port_calls"].map(whole_number),
            "Imports": ports["imports"].map(tonnes),
            "Exports": ports["exports"].map(tonnes),
        }).rename_axis("Port"))
        show_chart(ports_share_chart(r))
    measures = {"Port calls": "port_calls", "Imports": "imports", "Exports": "exports"}
    measure = st.segmented_control(
        "Month by month", list(measures), default="Port calls", required=True, key="ports_measure",
    )
    show_chart(ports_monthly_chart(r, measures[measure]))
    st.caption(
        "Nouadhibou: iron ore exports (SNIM). Nouakchott: main import port. The offshore terminal is in the area "
        "of the GTA gas project: PortWatch sees only a few loadings there, so most gas exports are missing."
    )

with tab_method:
    st.markdown(f"""
**Source:** IMF PortWatch, "Daily Ports Data" ([portwatch.imf.org](https://portwatch.imf.org)), IMF and University of Oxford.
Cite the source when you use the numbers.

- **Estimates, not customs data.** PortWatch estimates port calls and tonnes from the AIS signals of ships:
  their position, size and draught (how deep the ship sits in the water).
- **Only sea trade, and only 5 types of ships:** dry bulk, container, tanker, general cargo and ro-ro.
  Gold (exported mostly by air), fishing and trade by road are not included.
- **Tonnes are not values.** A tonne of iron ore is worth much less than a tonne of goods in containers.
- **Numbers jump a lot from week to week**, because one ship weighs a lot. That is why the app uses totals
  over several days and totals since January.
- **The range** is the lowest and highest value on the same dates in the reference years
  ({FIRST_YEAR} to {YEAR - 2}). Last year is shown on its own.
- **Ore per ship call** divides the dry bulk exports of Nouadhibou by all its dry bulk ship calls.
  A few of these ships bring goods in and load nothing, so it is a rough measure of the size of the loads.
- **Known problems:** very low tanker tonnes at Nouakchott since early 2025 (probably a measurement problem);
  big import peaks at Nouakchott in 2022 (maybe goods in transit to Mali, still to be checked);
  gas exports from the offshore terminal are mostly missing.
""")
    if downloaded_at is not None:
        st.caption(f"Data downloaded from PortWatch on {downloaded_at:%d %b %Y at %H:%M} UTC. "
                   f"{len(raw):,} rows, from {long_date(raw['date'].min())} to {long_date(LAST_DATE)}.")
    else:
        st.caption(f"Saved copy of the data: {len(raw):,} rows, to {long_date(LAST_DATE)}.")

    stamp = LAST_DATE.strftime("%Y-%m-%d")
    left, right = st.columns(2)
    left.download_button(
        "Daily data from PortWatch (CSV)",
        raw.to_csv(index=False, date_format="%Y-%m-%d"),
        file_name=f"portwatch_mrt_daily_{stamp}.csv", mime="text/csv",
        icon=":material/download:", on_click="ignore",
    )
    right.download_button(
        f"The 8 numbers, last {window_days} days (CSV)",
        window.assign(name=[SERIES[s] for s in window.index]).to_csv(),
        file_name=f"portwatch_mrt_last_{window_days}_days_{stamp}.csv", mime="text/csv",
        icon=":material/download:", on_click="ignore",
    )
