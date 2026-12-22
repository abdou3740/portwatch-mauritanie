"""
Download the daily IMF PortWatch data of one country. This file does not use Streamlit.

It is used by the app (portwatch_data.py) and by scripts/update_data.py, which GitHub runs from Tuesday
to Friday to keep a fresh copy of the data in the repository (data/portwatch_mrt_daily_backup.csv).

PortWatch is free and public, but its data service accepts only a limited number of requests per minute,
for all its users together. When too many people use it, it answers "429: too many requests".
The app then gives up at once and shows the saved copy; the script can wait much longer.
"""
import re
import time
from datetime import datetime, timezone

import pandas as pd
import requests

# PortWatch data service (IMF and University of Oxford).
PORTWATCH_URL = (
    "https://services9.arcgis.com/weJ1QsnbMYJlCHdG/arcgis/rest/services/"
    "Daily_Ports_Data/FeatureServer/0/query"
)
PAGE_SIZE = 1000  # the service gives at most 1,000 rows per request

COLUMNS = [
    "date", "portid", "portname",
    "portcalls", "portcalls_dry_bulk", "portcalls_container", "portcalls_tanker",
    "portcalls_general_cargo", "portcalls_roro",
    "import", "import_dry_bulk", "import_container", "import_tanker",
    "import_general_cargo", "import_roro",
    "export", "export_dry_bulk", "export_container", "export_tanker",
    "export_general_cargo", "export_roro",
]


class PortWatchBusy(RuntimeError):
    """PortWatch refused the request: too many requests from all its users in the last minute."""


def clean(raw):
    """Real dates, and 0 instead of empty cells."""
    raw = raw.copy()
    if pd.api.types.is_numeric_dtype(raw["date"]):
        raw["date"] = pd.to_datetime(raw["date"], unit="ms")  # the service sends milliseconds
    else:
        raw["date"] = pd.to_datetime(raw["date"].astype(str).str[:10])
    numbers = COLUMNS[3:]
    raw[numbers] = raw[numbers].apply(pd.to_numeric, errors="coerce").fillna(0)
    return raw.sort_values(["date", "portid"]).reset_index(drop=True)


def _wait_time(error):
    """'... Retry after 60 sec.' -> 60"""
    found = re.search(r"[Rr]etry after (\d+)", str(error))
    return min(int(found.group(1)), 120) if found else 60


def _get_page(params, patience_until, log):
    """One page of rows. Waits and tries again while PortWatch is busy, until `patience_until` (time.time())."""
    problems = 0
    while True:
        try:
            answer = requests.get(PORTWATCH_URL, params=params, timeout=60)
            if answer.status_code == 429:
                raise PortWatchBusy(answer.text[:300])
            answer.raise_for_status()
            page = answer.json()
            error = page.get("error")
            if error:
                if error.get("code") == 429:
                    raise PortWatchBusy("; ".join(error.get("details") or [error.get("message", "")]))
                raise RuntimeError(error)
            return page
        except PortWatchBusy as busy:
            wait = _wait_time(busy)
            if time.time() + wait > patience_until:
                raise
            log(f"PortWatch is busy (too many requests). New try in {wait} s.")
            time.sleep(wait)
        except Exception as problem:  # network problem or server error: 3 quick tries
            problems += 1
            if problems >= 3:
                raise RuntimeError(f"PortWatch did not answer: {problem}") from problem
            time.sleep(3 * problems)


def fetch_country(country, patience_minutes=0, log=print):
    """All the daily rows of one country (for example 'MRT'), page by page.

    patience_minutes: how long to keep trying while PortWatch is busy. 0: give up at once.
    Gives back (table, time of the download in UTC).
    """
    patience_until = time.time() + patience_minutes * 60
    rows, offset = [], 0
    while True:
        params = {
            "where": f"ISO3='{country}'",
            "outFields": ",".join(COLUMNS),
            "orderByFields": "date,portid",
            "resultOffset": offset,
            "resultRecordCount": PAGE_SIZE,
            "returnGeometry": "false",
            "f": "json",
        }
        page = _get_page(params, patience_until, log)
        features = page.get("features", [])
        rows += [feature["attributes"] for feature in features]
        if not features or not page.get("exceededTransferLimit"):
            break
        offset += len(features)
    return clean(pd.DataFrame(rows, columns=COLUMNS)), datetime.now(timezone.utc)
