"""
Save a fresh copy of the PortWatch data for Mauritania in data/portwatch_mrt_daily_backup.csv.

GitHub runs this script from Tuesday to Friday (see .github/workflows/update-data.yml).
PortWatch is often busy: the script then waits and tries again, for up to --minutes minutes.
The app shows this copy when PortWatch is busy, so the copy must stay recent.

To run it on your computer:

    python scripts/update_data.py --minutes 20
"""
import argparse
import os
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from portwatch_download import COLUMNS, PortWatchBusy, clean, fetch_country  # noqa: E402

COPY = ROOT / "data" / "portwatch_mrt_daily_backup.csv"
ON_GITHUB = bool(os.environ.get("GITHUB_ACTIONS"))


def note(kind, text):
    """Print a message. On GitHub, it is also shown as a warning or an error on the page of the run."""
    print(f"::{kind}::{text}" if ON_GITHUB else text, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[1])
    parser.add_argument("--minutes", type=float, default=20, help="how long to wait while PortWatch is busy")
    parser.add_argument("--country", default="MRT")
    settings = parser.parse_args()

    old = clean(pd.read_csv(COPY)) if COPY.exists() else None
    try:
        new, _ = fetch_country(settings.country, patience_minutes=settings.minutes,
                               log=lambda text: print(text, flush=True))
    except PortWatchBusy:
        # Not an error of this project: exit without error, so that GitHub sends no failure email. Next try tomorrow.
        note("warning", f"PortWatch was still busy after {settings.minutes:g} minutes. The copy is not changed.")
        return 0

    # Keep the old copy if the new download looks wrong.
    if new.empty or new["portid"].nunique() < 3:
        note("error", "The download has no rows, or less than 3 ports. The copy is not changed.")
        return 1
    if old is not None and (len(new) < len(old) or new["date"].max() < old["date"].max()):
        note("error", f"The download is shorter than the saved copy ({len(new)} rows, to {new['date'].max():%Y-%m-%d}; "
                      f"copy: {len(old)} rows, to {old['date'].max():%Y-%m-%d}). The copy is not changed.")
        return 1

    numbers = COLUMNS[3:]
    new[numbers] = new[numbers].round().astype("int64")  # the numbers are whole: keep the file short
    new.to_csv(COPY, index=False, date_format="%Y-%m-%d")
    before = f"{old['date'].max():%Y-%m-%d}" if old is not None else "none"
    print(f"Saved {len(new)} rows, from {new['date'].min():%Y-%m-%d} to {new['date'].max():%Y-%m-%d} "
          f"(before: to {before}).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
