"""
Get the IMF PortWatch data for Mauritania and compute all the tables of the app.

The page itself is in streamlit_app.py, and the charts are in portwatch_charts.py.
"""
import math
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import requests
import streamlit as st

from portwatch_i18n import local_number, percent_sign, tr

# =============================================================================
# Settings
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

# Short names for the web addresses of the port pages (…/ports?port=nouadhibou).
PORT_SLUGS = {
    "Nouadhibou": "nouadhibou",
    "Nouakchott": "nouakchott",
    "Offshore Oil Terminal 1": "offshore-terminal",
}
# What each place does, in a few words (English, French).
PORT_ROLES = {
    "Nouadhibou": ("Iron ore exports (SNIM)", "Exportations de minerai de fer (SNIM)"),
    "Nouakchott": ("Main import port", "Principal port d'importation"),
    "Offshore Oil Terminal 1": ("Offshore terminal, GTA gas area", "Terminal en mer, zone gazière GTA"),
}
PORT_NAMES_FR = {"Offshore Oil Terminal 1": "Terminal pétrolier en mer 1"}

# Position of each port (latitude, longitude), from the PortWatch ports database.
PORT_POSITIONS = {
    "Nouadhibou": (20.849, -17.046),
    "Nouakchott": (17.992, -16.026),
    "Offshore Oil Terminal 1": (16.068, -16.883),
}

MONTHS_SHOWN = 36  # number of full months in the monthly charts
SPARK_WEEKS = 52   # number of weeks in the small charts of the key numbers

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

# The 8 numbers that we follow every week (English, French).
SERIES = {
    "ore_exports_ndb": ("Dry bulk exports, Nouadhibou", "Exportations de vrac sec, Nouadhibou"),
    "exports_total": ("Exports, all ports", "Exportations, tous les ports"),
    "imports_total": ("Imports, all ports", "Importations, tous les ports"),
    "dry_bulk_imports_nkc": ("Dry bulk imports, Nouakchott", "Importations de vrac sec, Nouakchott"),
    "container_imports_nkc": ("Container imports, Nouakchott", "Importations en conteneurs, Nouakchott"),
    "tanker_imports_nkc": ("Tanker imports, Nouakchott", "Importations par pétroliers, Nouakchott"),
    "tanker_imports_ndb": ("Tanker imports, Nouadhibou", "Importations par pétroliers, Nouadhibou"),
    "port_calls": ("Port calls, all ports", "Escales, tous les ports"),
}
SHIP_TYPES = {
    "imp_dry_bulk": ("Dry bulk", "Vrac sec"),
    "imp_container": ("Container", "Conteneurs"),
    "imp_tanker": ("Tanker", "Pétroliers"),
    "imp_general_cargo": ("General cargo", "Marchandises diverses"),
    "imp_roro": ("Ro-ro (vehicles)", "Roulier (véhicules)"),
}
STATUS_TEXT = {
    "▲ above range": ("▲ above range", "▲ au-dessus de la fourchette"),
    "▼ below range": ("▼ below range", "▼ en dessous de la fourchette"),
    "● within range": ("● within range", "● dans la fourchette"),
    "no reference": ("no reference", "pas de référence"),
}
# The raw columns of each measure, by type of ship (same order as SHIP_TYPES).
MEASURES = {"port_calls": "portcalls", "imports": "import", "exports": "export"}
TYPE_SUFFIXES = ["dry_bulk", "container", "tanker", "general_cargo", "roro"]

MONTH_START = np.array([0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334])


# =============================================================================
# Small tools to write numbers in a clear way
# =============================================================================

def tonnes(value):
    """8374336 -> '8.37 Mt' (French: '8,37 Mt')   71000 -> '71 kt'   500 -> '500 t'"""
    if value is None or pd.isna(value):
        return "—"
    size = abs(value)
    if size >= 1e6:
        return local_number(f"{value / 1e6:.{1 if size >= 1e7 else 2}f}") + " Mt"
    if size >= 1e3:
        return f"{value / 1e3:.0f} kt"
    return f"{value:.0f} t"


def percent(value):
    """24 -> '+24%' (French: '+24 %')"""
    return "—" if value is None or pd.isna(value) else f"{value:+.0f}{percent_sign()}"


def whole_number(value):
    """1234 -> '1,234' (French: '1 234')"""
    return "—" if value is None or pd.isna(value) else local_number(f"{value:,.0f}")


def decimal(value, digits=1):
    """8.374 -> '8.4' (French: '8,4')"""
    return local_number(f"{value:,.{digits}f}")


# Names in the language of the visitor.

def series_name(key):
    return tr(*SERIES[key])


def type_name(key):
    """key: 'imp_dry_bulk' or 'dry_bulk'."""
    return tr(*SHIP_TYPES[key if key.startswith("imp_") else f"imp_{key}"])


def port_label(port):
    return tr(port, PORT_NAMES_FR.get(port, port))


def port_role(port):
    return tr(*PORT_ROLES[port]) if port in PORT_ROLES else ""


def status_text(status):
    return tr(*STATUS_TEXT.get(status, (status, status)))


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


def day_of_year(dates):
    """Day of the year, 1 to 365. 29 February gets no number."""
    dates = pd.DatetimeIndex(dates)
    month, day = np.asarray(dates.month), np.asarray(dates.day)
    days = (MONTH_START[month - 1] + day).astype(float)
    days[(month == 2) & (day == 29)] = np.nan
    return days


# =============================================================================
# Get the data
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


@st.cache_data(ttl="6h", show_spinner=False)  # the app shows its own message, in the right language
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


# =============================================================================
# Compute the tables (same method as the Colab notebook)
# =============================================================================

@st.cache_data(show_spinner=False)
def compute(raw, window_days):
    """All the tables of the app. Kept in memory until the data or the settings change."""
    last_date = raw["date"].max()
    year = last_date.year
    port_name = raw["portid"].map(PORTS).fillna(raw["portname"])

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

    # Days from 1 January to the same day as the last date, in every year (a fair comparison).
    cutoff = last_date.strftime("%m-%d")
    before_cutoff = daily.index.strftime("%m-%d") <= cutoff

    # --- Iron ore: total since 1 January, to the same day in every year.
    ore = daily["ore_exports_ndb"]
    ore_by_year = pd.DataFrame({
        "year_to_date": ore[before_cutoff].groupby(daily["year"][before_cutoff]).sum(),
        "full_year": ore.groupby(daily["year"]).sum().astype(float),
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

    # Iron ore month by month: this year, last year, and the reference years.
    by_month = ore.groupby([daily["year"], daily.index.month]).sum().unstack(0)  # rows: months, columns: years
    reference_years = [y for y in by_month.columns if y <= year - 2]
    ore_monthly = pd.DataFrame({
        "this_year": by_month[year].where(by_month.index <= last_date.month),
        "last_year": by_month[year - 1] if year - 1 in by_month else np.nan,
        "average": by_month[reference_years].mean(axis=1),
        "lowest": by_month[reference_years].min(axis=1),
        "highest": by_month[reference_years].max(axis=1),
    })
    ore_monthly.index.name = "month"

    # Ships at Nouadhibou since 1 January: more ore can come from more ships or from bigger loads.
    ndb = raw[is_ndb & (raw["date"].dt.strftime("%m-%d") <= cutoff)]
    ore_ships = ndb.groupby(ndb["date"].dt.year).agg(
        calls=("portcalls_dry_bulk", "sum"), tonnes=("export_dry_bulk", "sum"),
    )
    ore_ships["per_call"] = ore_ships["tonnes"] / ore_ships["calls"].replace(0, np.nan)

    # --- The recent period: total of the last `window_days` days, compared with past years.
    rolling_all = daily[list(SERIES)].rolling(window_days).sum()
    rolling = rolling_all.assign(year=daily["year"], day=daily["day"]).dropna()  # removes 29 February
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

    # --- Small charts of the key numbers: one point per week, over the last 52 weeks.
    recent = daily.iloc[-7 * SPARK_WEEKS:]
    week = np.arange(len(recent))[::-1] // 7  # 0 = the 7 days that end on the last date
    spark = {"ore_weekly": recent["ore_exports_ndb"].groupby(week).sum().sort_index(ascending=False).tolist()}
    every_week = rolling_all.iloc[::-7].iloc[:SPARK_WEEKS].iloc[::-1]  # the 28-day total, once a week
    for key in ["imports_total", "exports_total", "port_calls"]:
        spark[key] = every_week[key].dropna().tolist()
    checked = norms.dropna(subset=["this_year", "min"])
    outside_flag = (checked["this_year"] > checked["max"]) | (checked["this_year"] < checked["min"])
    outside_by_day = outside_flag.groupby(checked["day"]).sum()
    spark["outside"] = [int(v) for d, v in outside_by_day.items() if (last_day - d) % 7 == 0]

    # --- Imports by type of ship, month by month (full months only).
    monthly = daily[list(SHIP_TYPES)].resample("MS").sum()
    if not last_date.is_month_end:  # the last month is not finished
        monthly = monthly.iloc[:-1]
    monthly = monthly.tail(MONTHS_SHOWN)
    monthly.index.name = "month"

    # Imports since 1 January by type of ship: this year and last year.
    ytd = daily[before_cutoff].groupby("year")[list(SHIP_TYPES)].sum()
    imports_ytd = pd.DataFrame({"this_year": ytd.loc[year], "last_year": ytd.loc[year - 1]})
    imports_ytd["change_pct"] = [change_pct(a, b) for a, b in zip(imports_ytd["this_year"], imports_ytd["last_year"])]

    # --- The ports since 1 January.
    ports = (
        raw[raw["date"].dt.year == year]
        .assign(port=port_name)
        .groupby("port")
        .agg(port_calls=("portcalls", "sum"), imports=("import", "sum"), exports=("export", "sum"))
    )
    ports["imports_share_pct"] = [round_half_up(v / ports["imports"].sum() * 100) for v in ports["imports"]]
    ports["exports_share_pct"] = [round_half_up(v / ports["exports"].sum() * 100) for v in ports["exports"]]
    ports = ports.loc[(ports["imports"] + ports["exports"]).sort_values(ascending=False).index]

    # The ports month by month (the same full months as the imports chart).
    ports_monthly = (
        raw.assign(port=port_name, month=raw["date"].dt.to_period("M").dt.to_timestamp())
        .groupby(["month", "port"])
        .agg(port_calls=("portcalls", "sum"), imports=("import", "sum"), exports=("export", "sum"))
        .reset_index()
    )
    ports_monthly = ports_monthly[ports_monthly["month"].isin(monthly.index)]

    # --- One port, one year: totals for the full year and from 1 January to the cutoff date.
    numbers = COLUMNS[3:]
    by_port = raw.assign(port=port_name, year=raw["date"].dt.year)
    port_years = by_port.groupby(["port", "year"])[numbers].sum()
    port_years_to_date = by_port[by_port["date"].dt.strftime("%m-%d") <= cutoff].groupby(["port", "year"])[numbers].sum()

    # One port, one month, every column (all the months, also the current one).
    port_months = (
        by_port.assign(month=raw["date"].dt.to_period("M").dt.to_timestamp())
        .groupby(["port", "month"])[numbers].sum()
    )

    # What the data covers: days with a row and days with at least one ship, by port and year.
    availability = by_port.assign(active=by_port["portcalls"] > 0).groupby(["port", "year"]).agg(
        days=("date", "nunique"), active_days=("active", "sum"), port_calls=("portcalls", "sum"),
    )

    return dict(
        port_years=port_years, port_years_to_date=port_years_to_date, port_months=port_months,
        availability=availability,
        last_date=last_date, year=year, first_year=first_year, window_days=window_days,
        window_start=daily.index[-window_days], last_day=last_day,
        daily=daily, ore_by_year=ore_by_year, cumul=cumul, ore_monthly=ore_monthly, ore_ships=ore_ships,
        norms=norms, window=window, spark=spark,
        monthly=monthly, imports_ytd=imports_ytd, ports=ports, ports_monthly=ports_monthly,
    )
