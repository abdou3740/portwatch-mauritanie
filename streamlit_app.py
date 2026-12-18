"""
Mauritania maritime trade: a weekly tracker with IMF PortWatch data.

This is a Streamlit web app. To run it on your computer:

    pip install -r requirements.txt
    streamlit run streamlit_app.py

The app downloads the PortWatch data by itself. It keeps the data for 6 hours,
then downloads it again, so it always shows the latest week that PortWatch has published.
"""
import math
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import plotly.io as pio
import requests
import streamlit as st
from plotly.subplots import make_subplots

st.set_page_config(
    page_title="Mauritania maritime trade · PortWatch",
    page_icon="🚢",
    layout="wide",
)

# =============================================================================
# 1. Settings
# =============================================================================

# PortWatch data service (IMF and University of Oxford). It is free and public.
PORTWATCH_URL = (
    "https://services9.arcgis.com/weJ1QsnbMYJlCHdG/arcgis/rest/services/"
    "Daily_Ports_Data/FeatureServer/0/query"
)
COUNTRY = "MRT"  # Mauritania

# The three places that PortWatch follows in Mauritania.
PORTS = {
    "port830": "Nouadhibou",               # iron ore exports (SNIM)
    "port831": "Nouakchott",               # main import port
    "fso124": "Offshore Oil Terminal 1",   # area of the GTA gas project
}
NOUADHIBOU = "port830"
NOUAKCHOTT = "port831"

MONTHS_SHOWN = 36  # number of full months in the imports chart

# A copy of the data, used only if PortWatch does not answer.
BACKUP_FILE = Path(__file__).parent / "data" / "portwatch_mrt_daily_backup.csv"

COLUMNS = [
    "date", "portid", "portname",
    "portcalls", "portcalls_dry_bulk", "portcalls_container", "portcalls_tanker",
    "portcalls_general_cargo", "portcalls_roro",
    "import", "import_dry_bulk", "import_container", "import_tanker",
    "import_general_cargo", "import_roro",
    "export", "export_dry_bulk", "export_container", "export_tanker",
    "export_general_cargo", "export_roro",
]

# The 8 numbers that we follow every week.
SERIES = {
    "ore_exports_ndb": "Dry bulk exports, Nouadhibou",
    "exports_total": "Exports, all ports",
    "imports_total": "Imports, all ports",
    "dry_bulk_imports_nkc": "Dry bulk imports, Nouakchott",
    "container_imports_nkc": "Container imports, Nouakchott",
    "tanker_imports_nkc": "Tanker imports, Nouakchott",
    "tanker_imports_ndb": "Tanker imports, Nouadhibou",
    "port_calls": "Port calls, all ports (number)",
}
SHIP_TYPES = {
    "imp_dry_bulk": "Dry bulk",
    "imp_container": "Container",
    "imp_tanker": "Tanker",
    "imp_general_cargo": "General cargo",
    "imp_roro": "Ro-ro (vehicles)",
}

# Chart colors. They are easy to tell apart, also for color-blind readers.
COLORS = {
    "this_year": "#257de0",                # blue
    "last_year": "#f47230",                # orange
    "older_years": "#b3b3b3",              # grey
    "range": "rgba(150, 150, 150, 0.28)",  # light grey band
}
TYPE_COLORS = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac"]
INK, INK_SOFT, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"

# One chart style for the whole app.
pio.templates["portwatch"] = go.layout.Template(layout=dict(
    font=dict(family="system-ui, -apple-system, 'Segoe UI', Arial, sans-serif", size=13, color=INK),
    paper_bgcolor="white",
    plot_bgcolor="white",
    margin=dict(l=70, r=30, t=100, b=50),
    title=dict(x=0, xanchor="left", yref="container", y=1, yanchor="top", pad=dict(t=14), font=dict(size=17)),
    xaxis=dict(showgrid=False, linecolor=AXIS, ticks="outside", tickcolor=AXIS, tickfont=dict(color=INK_SOFT)),
    yaxis=dict(gridcolor=GRID, zeroline=False, tickfont=dict(color=INK_SOFT)),
    legend=dict(orientation="h", x=0, xanchor="left", y=1.02, yanchor="bottom", font=dict(color=INK_SOFT)),
    hoverlabel=dict(bgcolor="white", bordercolor=AXIS, font=dict(color=INK)),
    hovermode="x unified",
))
pio.templates.default = "plotly_white+portwatch"
CHART_CONFIG = {"displaylogo": False}

REFERENCE_YEAR = 2001  # a year without 29 February, only used to place the days on the x axis
MONTH_START = np.array([0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334])


# =============================================================================
# 2. Small tools to write numbers in a clear way
# =============================================================================

def tonnes(value):
    """8374336 -> '8.37 Mt'   71000 -> '71 kt'   500 -> '500 t'"""
    if value is None or pd.isna(value):
        return "—"
    size = abs(value)
    if size >= 1e6:
        return f"{value / 1e6:.{1 if size >= 1e7 else 2}f} Mt"
    if size >= 1e3:
        return f"{value / 1e3:.0f} kt"
    return f"{value:.0f} t"


def percent(value):
    """24 -> '+24%'"""
    return "—" if value is None or pd.isna(value) else f"{value:+.0f}%"


def whole_number(value):
    """1234 -> '1,234'"""
    return "—" if value is None or pd.isna(value) else f"{value:,.0f}"


def round_half_up(value):
    """Round like a calculator: 2.5 -> 3 (Python's round() would give 2)."""
    return math.floor(value + 0.5)


def change_pct(new, old):
    """Change in percent, rounded. Empty when the old value is 0 or missing."""
    if new is None or old is None or pd.isna(new) or pd.isna(old) or old == 0:
        return None
    return round_half_up((new / old - 1) * 100)


def show_value(series, value):
    """Port calls are a number of ships; the other series are tonnes."""
    return whole_number(value) if series == "port_calls" else tonnes(value)


def long_date(day):
    """A date like '11 December 2026'."""
    return f"{day.day} {day:%B %Y}"


def chart_title(title, subtitle):
    """A bold title with a smaller grey line under it."""
    return f"<b>{title}</b><br><span style='font-size:13px;color:{INK_SOFT}'>{subtitle}</span>"


def axis_date(day):
    """Day of the year (1 to 365) -> a date in the reference year, for the x axis."""
    return pd.Timestamp(f"{REFERENCE_YEAR}-01-01") + pd.to_timedelta(np.asarray(day) - 1, unit="D")


def day_of_year(dates):
    """Day of the year, 1 to 365. 29 February gets no number."""
    dates = pd.DatetimeIndex(dates)
    month, day = np.asarray(dates.month), np.asarray(dates.day)
    days = (MONTH_START[month - 1] + day).astype(float)
    days[(month == 2) & (day == 29)] = np.nan
    return days


# =============================================================================
# 3. Get the data
# =============================================================================

def clean(raw):
    """Real dates, and 0 instead of empty cells."""
    raw = raw.copy()
    if pd.api.types.is_numeric_dtype(raw["date"]):
        raw["date"] = pd.to_datetime(raw["date"], unit="ms")  # some services send milliseconds
    else:
        raw["date"] = pd.to_datetime(raw["date"].astype(str).str[:10])
    numbers = COLUMNS[3:]
    raw[numbers] = raw[numbers].apply(pd.to_numeric, errors="coerce").fillna(0)
    return raw.sort_values(["date", "portid"]).reset_index(drop=True)


@st.cache_data(ttl="6h", show_spinner="Downloading the data from PortWatch…")
def download_portwatch(country, page_size=2000, tries=3):
    """Download all the daily rows for one country, page by page.

    The result is kept for 6 hours. After that, the next visitor starts a new download.
    """
    rows, offset = [], 0
    while True:
        params = {
            "where": f"ISO3='{country}'",
            "outFields": ",".join(COLUMNS),
            "orderByFields": "date,portid",
            "resultOffset": offset,
            "resultRecordCount": page_size,
            "returnGeometry": "false",
            "f": "json",
        }
        for attempt in range(1, tries + 1):
            try:
                answer = requests.get(PORTWATCH_URL, params=params, timeout=60)
                answer.raise_for_status()
                page = answer.json()
                if "error" in page:
                    raise RuntimeError(page["error"])
                break
            except Exception as problem:
                if attempt == tries:
                    raise RuntimeError(f"PortWatch did not answer: {problem}") from problem
                time.sleep(2 * attempt)
        features = page.get("features", [])
        rows += [feature["attributes"] for feature in features]
        if not features or not page.get("exceededTransferLimit"):
            break
        offset += len(features)
    return clean(pd.DataFrame(rows, columns=COLUMNS)), datetime.now(timezone.utc)


@st.cache_data(show_spinner=False)
def read_backup():
    return clean(pd.read_csv(BACKUP_FILE))


def get_data():
    """The PortWatch data, or the backup copy if PortWatch does not answer."""
    if "portwatch_problem" not in st.session_state:
        try:
            raw, downloaded_at = download_portwatch(COUNTRY)
            return raw, downloaded_at, None
        except Exception as problem:
            # Do not try again for this visitor: each try is slow. The "Refresh" button tries again.
            st.session_state["portwatch_problem"] = str(problem)
    if BACKUP_FILE.exists():
        return read_backup(), None, st.session_state["portwatch_problem"]
    st.error(f"PortWatch did not answer, and there is no backup copy. {st.session_state['portwatch_problem']}")
    st.stop()


# =============================================================================
# 4. Compute the tables (same method as the Colab notebook)
# =============================================================================

@st.cache_data(show_spinner="Computing…")
def compute(raw, window_days):
    """All the tables of the dashboard. Kept in memory until the data changes."""
    last_date = raw["date"].max()
    year = last_date.year

    # --- One row per day, with the 8 numbers. Days with no data get 0.
    is_ndb = raw["portid"] == NOUADHIBOU
    is_nkc = raw["portid"] == NOUAKCHOTT
    parts = pd.DataFrame({
        "date": raw["date"],
        "ore_exports_ndb": raw["export_dry_bulk"].where(is_ndb, 0),
        "exports_total": raw["export"],
        "imports_total": raw["import"],
        "dry_bulk_imports_nkc": raw["import_dry_bulk"].where(is_nkc, 0),
        "container_imports_nkc": raw["import_container"].where(is_nkc, 0),
        "tanker_imports_nkc": raw["import_tanker"].where(is_nkc, 0),
        "tanker_imports_ndb": raw["import_tanker"].where(is_ndb, 0),
        "port_calls": raw["portcalls"],
        "imp_dry_bulk": raw["import_dry_bulk"],
        "imp_container": raw["import_container"],
        "imp_tanker": raw["import_tanker"],
        "imp_general_cargo": raw["import_general_cargo"],
        "imp_roro": raw["import_roro"],
    })
    all_days = pd.date_range(raw["date"].min(), last_date, freq="D")
    daily = parts.groupby("date").sum().reindex(all_days, fill_value=0)
    daily.index.name = "date"
    daily["year"] = daily.index.year
    daily["day"] = day_of_year(daily.index)
    first_year = int(daily["year"].min())

    # --- Iron ore: total since 1 January, to the same day in every year.
    cutoff = last_date.strftime("%m-%d")
    ore = daily[["year", "ore_exports_ndb"]].copy()
    ore["before_cutoff"] = daily.index.strftime("%m-%d") <= cutoff
    ore_by_year = pd.DataFrame({
        "year_to_date": ore[ore["before_cutoff"]].groupby("year")["ore_exports_ndb"].sum(),
        "full_year": ore.groupby("year")["ore_exports_ndb"].sum().astype(float),
    })
    ore_by_year["change_pct"] = [
        change_pct(now, before)
        for now, before in zip(ore_by_year["year_to_date"], ore_by_year["year_to_date"].shift(1))
    ]
    ore_by_year.loc[year, "full_year"] = np.nan  # this year is not finished
    ore_by_year.index.name = "year"

    cumul = daily[["year", "day", "ore_exports_ndb"]].copy()
    cumul["total"] = cumul.groupby("year")["ore_exports_ndb"].cumsum()
    cumul = cumul.dropna(subset=["day"])  # leave out 29 February

    # --- The recent period: total of the last `window_days` days, compared with past years.
    rolling = daily[list(SERIES)].rolling(window_days).sum()
    rolling["year"] = daily["year"]
    rolling["day"] = daily["day"]
    rolling = rolling.dropna()  # removes the first days and 29 February
    long = rolling.melt(id_vars=["year", "day"], var_name="series", value_name="total")
    long["day"] = long["day"].astype(int)
    reference = (
        long[long["year"] <= year - 2]
        .groupby(["series", "day"])["total"].agg(["min", "mean", "max"])
    )
    this_year = long[long["year"] == year].set_index(["series", "day"])["total"].rename("this_year")
    last_year = long[long["year"] == year - 1].set_index(["series", "day"])["total"].rename("last_year")
    norms = pd.concat([this_year, last_year, reference], axis=1).reset_index()

    last_day = int(MONTH_START[last_date.month - 1] + min(last_date.day, 28 if last_date.month == 2 else 31))

    def status(row):
        if pd.isna(row["min"]):
            return "no reference"
        if row["this_year"] > row["max"]:
            return "▲ above range"
        if row["this_year"] < row["min"]:
            return "▼ below range"
        return "● within range"

    window = norms[norms["day"] == last_day].set_index("series").loc[list(SERIES)].copy()
    window["change_pct"] = [change_pct(a, b) for a, b in zip(window["this_year"], window["last_year"])]
    window["status"] = window.apply(status, axis=1)

    # --- Imports by type of ship, month by month (full months only).
    monthly = daily[list(SHIP_TYPES)].resample("MS").sum()
    if not last_date.is_month_end:  # the last month is not finished
        monthly = monthly.iloc[:-1]
    monthly = monthly.tail(MONTHS_SHOWN)
    monthly.index.name = "month"

    # --- The ports since 1 January.
    ports = (
        raw[raw["date"].dt.year == year]
        .assign(port=raw["portid"].map(PORTS).fillna(raw["portname"]))
        .groupby("port")
        .agg(port_calls=("portcalls", "sum"), imports=("import", "sum"), exports=("export", "sum"))
    )
    ports["imports_share_pct"] = [round_half_up(v / ports["imports"].sum() * 100) for v in ports["imports"]]
    ports["exports_share_pct"] = [round_half_up(v / ports["exports"].sum() * 100) for v in ports["exports"]]
    ports = ports.loc[(ports["imports"] + ports["exports"]).sort_values(ascending=False).index]

    return dict(
        last_date=last_date, year=year, first_year=first_year, window_days=window_days,
        window_start=daily.index[-window_days], last_day=last_day,
        daily=daily, ore_by_year=ore_by_year, cumul=cumul, norms=norms,
        window=window, monthly=monthly, ports=ports,
    )


# =============================================================================
# 5. Charts
# =============================================================================

def ore_chart(r):
    """One line per year: iron ore exported since 1 January."""
    cumul, year, last_date = r["cumul"], r["year"], r["last_date"]
    cumul = cumul.assign(axis_date=axis_date(cumul["day"]))
    years = sorted(int(y) for y in cumul["year"].unique())
    older = [y for y in years if y < year - 1]
    fig = go.Figure()
    for y in years:  # older years first, so that this year is drawn on top
        part = cumul[cumul["year"] == y]
        if y == year:
            color, name, group = COLORS["this_year"], str(y), "this"
        elif y == year - 1:
            color, name, group = COLORS["last_year"], str(y), "last"
        else:
            color, name, group = COLORS["older_years"], f"{older[0]}–{older[-1]}", "older"
        fig.add_trace(go.Scatter(
            x=part["axis_date"], y=part["total"] / 1e6, mode="lines", name=name,
            legendgroup=group, showlegend=bool(group != "older" or y == older[0]),
            line=dict(color=color, width=2),
            hovertemplate=f"{y}: %{{y:.2f}} Mt<extra></extra>",
        ))

    # A dot and a label at the end of this year's line and of last year's line.
    end_now = cumul[cumul["year"] == year].iloc[-1]
    end_last = cumul[cumul["year"] == year - 1].iloc[-1]
    fig.add_trace(go.Scatter(
        x=[end_now["axis_date"]], y=[end_now["total"] / 1e6], mode="markers", showlegend=False,
        hoverinfo="skip", marker=dict(size=9, color=COLORS["this_year"], line=dict(color="white", width=2)),
    ))
    above = end_now["total"] >= end_last["total"]
    for end, label, up in [
        (end_now, f"{year} · {tonnes(end_now['total'])}", above),
        (end_last, f"{year - 1} · {tonnes(end_last['total'])}", not above),
    ]:
        fig.add_annotation(
            x=end["axis_date"], y=end["total"] / 1e6, text=f"<b>{label}</b>", showarrow=False,
            xanchor="right", yanchor="bottom" if up else "top", yshift=8 if up else -8,
            font=dict(color=INK), bgcolor="rgba(255,255,255,0.85)",
        )
    fig.update_layout(
        title=chart_title(
            "Iron ore exports: total since 1 January, year by year",
            f"Dry bulk loaded at Nouadhibou, in million tonnes (Mt). Data to {long_date(last_date)}.",
        ),
        height=520,
        legend=dict(traceorder="reversed"),
    )
    fig.update_xaxes(
        tickformat="%b", dtick="M1", hoverformat="%-d %b",
        range=[f"{REFERENCE_YEAR}-01-01", f"{REFERENCE_YEAR}-12-31"],
    )
    fig.update_yaxes(ticksuffix=" Mt", rangemode="tozero")
    return fig


def norms_chart(r):
    """8 small charts: the total of the recent period before each date, with the usual range."""
    norms, year, window_days = r["norms"], r["year"], r["window_days"]
    week_days = [d for d in range(1, 366) if (r["last_day"] - d) % 7 == 0]  # one point per week
    fig = make_subplots(
        rows=4, cols=2, vertical_spacing=0.085, horizontal_spacing=0.09,
        subplot_titles=[SERIES[k] if k == "port_calls" else f"{SERIES[k]} (kt)" for k in SERIES],
    )
    for i, key in enumerate(SERIES):
        row, col = i // 2 + 1, i % 2 + 1
        first = i == 0  # show the legend only once
        scale, unit = (1, "") if key == "port_calls" else (1e3, " kt")
        part = norms[(norms["series"] == key) & norms["day"].isin(week_days)].sort_values("day")
        x = axis_date(part["day"])

        # Grey band: highest, then lowest, filled between the two.
        fig.add_trace(go.Scatter(
            x=x, y=part["max"] / scale, mode="lines", line=dict(width=0),
            hoverinfo="skip", showlegend=False, legendgroup="range",
        ), row, col)
        fig.add_trace(go.Scatter(
            x=x, y=part["min"] / scale, mode="lines", line=dict(width=0),
            fill="tonexty", fillcolor=COLORS["range"],
            name=f"Range {r['first_year']}–{year - 2}", legendgroup="range", showlegend=first,
            customdata=(part["max"] / scale).values,
            hovertemplate=f"Range: %{{y:,.0f}} to %{{customdata:,.0f}}{unit}<extra></extra>",
        ), row, col)
        fig.add_trace(go.Scatter(
            x=x, y=part["last_year"] / scale, mode="lines", name=str(year - 1),
            line=dict(color=COLORS["last_year"], width=2), legendgroup="last", showlegend=first,
            hovertemplate=f"{year - 1}: %{{y:,.0f}}{unit}<extra></extra>",
        ), row, col)
        now = part.dropna(subset=["this_year"])
        fig.add_trace(go.Scatter(
            x=axis_date(now["day"]), y=now["this_year"] / scale, mode="lines", name=str(year),
            line=dict(color=COLORS["this_year"], width=2), legendgroup="this", showlegend=first,
            hovertemplate=f"{year}: %{{y:,.0f}}{unit}<extra></extra>",
        ), row, col)
        fig.update_yaxes(ticksuffix=unit, tickformat=",.0f", rangemode="tozero", row=row, col=col)

    fig.update_xaxes(
        tickformat="%b", dtick="M2", hoverformat="%-d %b",
        range=[f"{REFERENCE_YEAR}-01-01", f"{REFERENCE_YEAR}-12-31"],
    )
    fig.update_annotations(font=dict(size=13, color=INK), xanchor="left")
    for annotation, axis in zip(fig.layout.annotations, ["x", "x2", "x3", "x4", "x5", "x6", "x7", "x8"]):
        annotation.x = fig.layout[axis.replace("x", "xaxis")].domain[0]  # titles on the left
    fig.update_layout(
        title=chart_title(
            f"Total of the {window_days} days before each date",
            "One point per week. In thousand tonnes (kt), or in number for port calls.",
        ),
        height=1150,
        margin=dict(t=135),
        legend=dict(y=1.035, traceorder="reversed"),
    )
    return fig


def imports_chart(r):
    """Stacked bars: imports of all ports by type of ship, month by month."""
    monthly = r["monthly"]
    fig = go.Figure()
    for (key, label), color in zip(SHIP_TYPES.items(), TYPE_COLORS):
        fig.add_trace(go.Bar(
            x=monthly.index, y=monthly[key] / 1e3, name=label,
            marker=dict(color=color, line=dict(color="white", width=1)),  # thin white gap between colors
            customdata=[tonnes(v) for v in monthly[key]],
            hovertemplate=f"{label}: %{{customdata}}<extra></extra>",
        ))
    # An invisible point on top of each bar, to show the monthly total in the tooltip.
    total = monthly.sum(axis=1)
    fig.add_trace(go.Scatter(
        x=monthly.index, y=total / 1e3, mode="markers", marker=dict(opacity=0), showlegend=False,
        customdata=[tonnes(v) for v in total], hovertemplate="Total: %{customdata}<extra></extra>",
    ))
    fig.update_layout(
        barmode="stack", bargap=0.25, height=500,
        title=chart_title(
            "Imports by type of ship",
            f"All ports, in thousand tonnes (kt), last {len(monthly)} full months.",
        ),
        legend=dict(traceorder="normal"),
    )
    try:
        fig.update_layout(barcornerradius=4)  # rounded top (needs plotly 5.19 or newer)
    except ValueError:
        pass
    fig.update_xaxes(
        dtick="M3", tickformat="%b<br>%Y", hoverformat="%B %Y",
        range=[monthly.index[0] - pd.DateOffset(days=16), monthly.index[-1] + pd.DateOffset(days=16)],
    )
    fig.update_yaxes(ticksuffix=" kt", tickformat=",.0f")
    return fig


def show_table(table):
    """A table with the first column on the left and the numbers on the right."""
    table = table.reset_index()
    config = {column: st.column_config.TextColumn(alignment="right") for column in table.columns[1:]}
    st.dataframe(table, hide_index=True, column_config=config, width="content")


def show_chart(figure):
    # theme=None keeps the colors of the chart instead of the Streamlit colors.
    st.plotly_chart(figure, theme=None, config=CHART_CONFIG)


# =============================================================================
# 6. The page
# =============================================================================

with st.sidebar:
    st.header("Settings")
    window_days = st.select_slider(
        "Length of the recent period (days)",
        options=[7, 14, 28, 56, 91],
        value=28,
        help="The cards and the 'Recent period' tab compare the total of the last days with past years. "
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
window, ore_by_year, ports = r["window"], r["ore_by_year"], r["ports"]
outside = window[window["status"].str.contains("above|below")]
ore_this_year = ore_by_year.loc[YEAR, "year_to_date"]
ore_change = ore_by_year.loc[YEAR, "change_pct"]

# --- Title and summary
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

# --- Key numbers
cards = [
    ("Iron ore since 1 January", tonnes(ore_this_year), ore_change,
     "Dry bulk loaded at Nouadhibou, compared with the same date last year."),
]
for key, label in [("imports_total", "Imports"), ("exports_total", "Exports"), ("port_calls", "Port calls")]:
    cards.append((
        f"{label}, last {window_days} days", show_value(key, window.loc[key, "this_year"]),
        window.loc[key, "change_pct"], "All ports, compared with the same days last year.",
    ))
for column, (label, value, change, help_text) in zip(st.columns(4), cards):
    column.metric(
        label, value,
        delta=None if change is None or pd.isna(change) else f"{percent(change)} on a year",
        delta_color="off", help=help_text, border=True,
    )

# --- Tabs
tab_ore, tab_recent, tab_imports, tab_ports, tab_method = st.tabs(
    ["Iron ore", "Recent period", "Imports", "Ports", "Data and method"]
)

with tab_ore:
    show_chart(ore_chart(r))
    st.caption(
        "**How to read it:** each line adds up the tonnes exported since 1 January. Blue is this year, "
        "orange is last year, grey are the older years. Each step up is one ship being loaded "
        "(often more than 70,000 tonnes)."
    )
    ore_table = pd.DataFrame({
        "Year": ore_by_year.index.astype(str),
        f"1 Jan to {LAST_DATE.day} {LAST_DATE:%b}": ore_by_year["year_to_date"].map(tonnes).values,
        "Change on a year": ore_by_year["change_pct"].map(percent).values,
        "Full year": ore_by_year["full_year"].map(tonnes).values,
    }).set_index("Year")
    show_table(ore_table)

with tab_recent:
    st.markdown(
        f"Total of the **{window_days} days** from {r['window_start'].day} {r['window_start']:%b %Y} "
        f"to {LAST_DATE.day} {LAST_DATE:%b %Y}, compared with the same days in {YEAR - 1} and with the "
        f"lowest and highest values of {FIRST_YEAR}–{YEAR - 2}."
    )
    window_table = pd.DataFrame({
        "Series": [SERIES[s] for s in window.index],
        f"Last {window_days} days": [show_value(s, v) for s, v in window["this_year"].items()],
        "Change on a year": window["change_pct"].map(percent).values,
        "Lowest (reference)": [show_value(s, v) for s, v in window["min"].items()],
        "Highest (reference)": [show_value(s, v) for s, v in window["max"].items()],
        "Status": window["status"].values,
    }).set_index("Series")
    show_table(window_table)
    st.caption(
        "▲ above range: higher than in every reference year. ▼ below range: lower than in every reference year. "
        "This does not always mean a problem: it means, look more closely at this number. "
        "**Known problem:** since early 2025, PortWatch shows very low tanker tonnes at Nouakchott, while tankers "
        "still visit the port. This is probably a measurement problem."
    )
    show_chart(norms_chart(r))

with tab_imports:
    show_chart(imports_chart(r))
    st.caption(
        "Dry bulk: loose goods such as grain or cement. Container: boxes with many kinds of goods. "
        "Tanker: mostly fuel. Ro-ro: vehicles. The current month is left out until it is finished."
    )
    with st.expander("See the numbers"):
        monthly = r["monthly"]
        monthly_table = pd.DataFrame(
            {label: monthly[key].map(tonnes).values for key, label in SHIP_TYPES.items()}
            | {"Total": monthly.sum(axis=1).map(tonnes).values},
            index=pd.Index(monthly.index.strftime("%b %Y"), name="Month"),
        ).iloc[::-1]
        show_table(monthly_table)

with tab_ports:
    st.markdown(f"From 1 January to {long_date(LAST_DATE)}.")
    ports_table = pd.DataFrame({
        "Port calls": ports["port_calls"].map(whole_number),
        "Imports": ports["imports"].map(tonnes),
        "Share of imports": ports["imports_share_pct"].map(lambda v: f"{v}%"),
        "Exports": ports["exports"].map(tonnes),
        "Share of exports": ports["exports_share_pct"].map(lambda v: f"{v}%"),
    }).rename_axis("Port")
    show_table(ports_table)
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
