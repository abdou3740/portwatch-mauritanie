"""
The pages of the app. Each function below draws one page.

streamlit_app.py downloads the data, puts the tables in CONTEXT, and runs the page that the visitor chose.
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
    port_months_chart,
    port_years_chart,
    ports_map,
    ports_share_chart,
    recent_chart,
)
from portwatch_data import (
    MEASURES,
    PORT_ROLES,
    PORT_SLUGS,
    PORTS,
    SERIES,
    SHIP_TYPES,
    TYPE_SUFFIXES,
    change_pct,
    long_date,
    ordinal,
    percent,
    show_value,
    tonnes,
    whole_number,
)
from portwatch_layout import (
    card,
    card_title,
    crumb,
    data_table,
    filter_bar,
    hint,
    html_table,
    kpi,
    kpi_row,
    page_header,
    section,
    show_chart,
    side_nav,
    source_line,
    text_box,
    text_cards,
)

CONTEXT = {}  # filled by streamlit_app.py: r (the tables), raw, downloaded_at, problem
PAGES = {}    # filled by streamlit_app.py: the st.Page of each page, to open a page from a click

WINDOW_CHOICES = [7, 14, 28, 56, 91]
MEASURE_LABELS = {"port_calls": "Port calls", "imports": "Imports", "exports": "Exports"}
SOURCE = ("<b>Source</b> IMF PortWatch, Daily Ports Data (IMF and University of Oxford), "
          "estimates from the AIS signals of ships.")

# What PortWatch sees well, or not, at each port.
PORT_NOTES = {
    "Nouadhibou": "Almost all of Mauritania's iron ore leaves from here, on big dry bulk ships. "
                  "The port also takes in fuel and goods for the north of the country.",
    "Nouakchott": "The Port of Friendship, in the capital. Most of the food, fuel, building materials "
                  "and vehicles of the country come in here.",
    "Offshore Oil Terminal 1": "A terminal at sea, in the area of the GTA gas project shared with Senegal. "
                               "PortWatch sees only a few loadings here.",
}
PORT_PROBLEMS = {
    "Nouadhibou": "Some dry bulk ships bring goods in and load nothing, so the ore per ship call is only "
                  "a rough measure of the size of the loads.",
    "Nouakchott": "Tanker tonnes are very low since early 2025, while tankers still call: probably a "
                  "measurement problem. The big import peaks of 2022 are still to be checked.",
    "Offshore Oil Terminal 1": "Most of the gas exports are missing: the numbers here are far below "
                               "the real exports.",
}
MAIN_ROLE = {"Nouadhibou": "Iron ore", "Nouakchott": "Imports", "Offshore Oil Terminal 1": "Gas area"}
DEFAULT_MEASURE = {"Nouadhibou": "exports", "Nouakchott": "imports", "Offshore Oil Terminal 1": "exports"}


def open_port(port, year=None):
    """Go to the page of one port."""
    query = {"port": PORT_SLUGS[port]} | ({"year": str(year)} if year else {})
    st.switch_page(PAGES["ports"], query_params=query)


def window_days():
    return st.session_state.setdefault("window_days", 28)


def window_control(key):
    """Buttons to choose the length of the recent period. The choice is the same on every page."""
    def keep():
        st.session_state["window_days"] = st.session_state[key]

    st.segmented_control(
        "Length of the recent period", WINDOW_CHOICES, default=window_days(), required=True,
        format_func=lambda days: f"{days} days", key=key, on_change=keep,
        help="The total of the last days is compared with the same days in past years. 28 days is a good "
             "choice: with 7 days, one big ship changes the total a lot.",
    )


def ore_numbers(r):
    table = r["ore_by_year"]
    year = r["year"]
    now = table.loc[year, "year_to_date"]
    rank = int((table["year_to_date"] > now).sum()) + 1
    best = int(table["year_to_date"].idxmax())
    return now, table.loc[year, "change_pct"], rank, best


def lower_first(text):
    """'Container imports, Nouakchott' -> 'container imports, Nouakchott'"""
    return text[:1].lower() + text[1:]


def outside_range(r):
    window = r["window"]
    outside = window[window["status"].str.contains("above|below")]
    above = int(outside["status"].str.startswith("▲").sum())
    names = [f"{row['status'][0]} {lower_first(SERIES[key].replace(' (number)', ''))}" for key, row in outside.iterrows()]
    return outside, above, len(outside) - above, names


# =============================================================================
# Overview
# =============================================================================

def overview():
    r = CONTEXT["r"]
    year, first_year, last_date, days = r["year"], r["first_year"], r["last_date"], r["window_days"]
    window, ports = r["window"], r["ports"]
    page_header(
        "Overview",
        f"Mauritania's trade by sea, seen from the signals that ships send. Data to <b>{long_date(last_date)}</b>, "
        "new data every week.",
    )

    ore, ore_change, rank, best = ore_numbers(r)
    outside, above, below, names = outside_range(r)
    calls = window.loc["port_calls"]
    kpi_row(
        kpi("Iron ore since 1 January", tonnes(ore), ore_change, f"vs same date {year - 1}",
            f"Dry bulk loaded at Nouadhibou. <b>{ordinal(rank)}</b> of {len(r['ore_by_year'])} years at this date. "
            f"Best: <b>{best}</b>, {tonnes(r['ore_by_year'].loc[best, 'year_to_date'])}."),
        kpi(f"Imports, last {days} days", tonnes(window.loc["imports_total", "this_year"]),
            window.loc["imports_total", "change_pct"], f"vs same days {year - 1}",
            f"All ports. Nouakchott takes <b>{ports.loc['Nouakchott', 'imports_share_pct']}%</b> of the imports "
            "since 1 January."),
        kpi(f"Exports, last {days} days", tonnes(window.loc["exports_total", "this_year"]),
            window.loc["exports_total", "change_pct"], f"vs same days {year - 1}",
            f"All ports. <b>{whole_number(calls['this_year'])}</b> port calls in the same days "
            f"({percent(calls['change_pct'])} on a year)."),
        kpi("Outside the usual range", f"{len(outside)} of {len(window)}", delta_text=f"▲ {above} above · ▼ {below} below",
            text=f"Numbers whose last {days} days are above or below every year of {first_year}–{year - 2}"
                 + (": " + "; ".join(names) + "." if names else ".")),
    )

    with card("ports"):
        card_title("Mauritania's ports since 1 January", f"From 1 January to {long_date(last_date)}.")
        measures = {"Trade (in + out)": "trade", "Port calls": "port_calls", "Imports": "imports", "Exports": "exports"}
        left, right = st.columns([3, 5], vertical_alignment="bottom")
        choice = left.segmented_control("Measure", list(measures), default="Trade (in + out)", required=True,
                                        key="overview_measure")
        with right:
            hint("Click a port on the map, or its row in the table, to open its page.")
        measure = measures[choice]

        left, right = st.columns([5, 7], gap="large")
        with left:
            located = [port for port in ports.index if port in PORT_SLUGS]
            event = show_chart(ports_map(r, measure), show_title=False, key="overview_map", on_select="rerun")
            points = event.selection.points if event else []
            if points:
                open_port(located[points[0]["curve_number"]])
        with right:
            trade = ports["imports"] + ports["exports"]
            order = (trade if measure == "trade" else ports[measure]).sort_values(ascending=False).index
            table = pd.DataFrame({
                "Port": order,
                "Main role": [MAIN_ROLE.get(port, "") for port in order],
                "Port calls": ports.loc[order, "port_calls"].map(whole_number).values,
                "Imports": ports.loc[order, "imports"].map(tonnes).values,
                "Exports": ports.loc[order, "exports"].map(tonnes).values,
                "Share of trade": [f"{trade[port] / trade.sum() * 100:.0f}%" for port in order],
            })
            config = {column: st.column_config.TextColumn(alignment="right") for column in table.columns[2:]}
            config["Port"] = st.column_config.TextColumn(width="medium")
            picked = st.dataframe(table, hide_index=True, column_config=config, width="stretch",
                                  on_select="rerun", selection_mode="single-row", key="overview_table")
            if picked.selection.rows:
                open_port(table.iloc[picked.selection.rows[0]]["Port"])
            st.caption(
                "Share of trade: imports + exports of the port, in percent of all Mauritanian trade by sea since "
                "1 January. Iron ore makes Nouadhibou the biggest port by weight; Nouakchott has the most ships."
            )
            show_chart(ports_share_chart(r))
        source_line(SOURCE + " Port positions: PortWatch ports database.")

    section("The last weeks at a glance",
            f"The 8 numbers that we follow, over the last {days} days, compared with the same days in past years.")
    with card("glance"):
        show_chart(recent_chart(r))
        left, right = st.columns([3, 1], vertical_alignment="center")
        left.caption(
            f"100% is the average of {first_year}–{year - 2} for the same days. A blue dot outside the grey bar "
            "(▲ or ▼) is unusual for this time of the year."
        )
        right.page_link(PAGES["early_warning"], label="Open the early warning page", icon=":material/arrow_forward:")


# =============================================================================
# Iron ore
# =============================================================================

def iron_ore():
    r = CONTEXT["r"]
    year, first_year, last_date = r["year"], r["first_year"], r["last_date"]
    ore_by_year, ships = r["ore_by_year"], r["ore_ships"]
    page_header(
        "Iron ore",
        "The dry bulk loaded at Nouadhibou is almost all the iron ore of SNIM, the main export of Mauritania "
        "by weight. Here it is year by year and month by month.",
    )
    ore, ore_change, rank, best = ore_numbers(r)
    calls_now, calls_before = ships.loc[year, "calls"], ships.loc[year - 1, "calls"]
    load_now, load_before = ships.loc[year, "per_call"], ships.loc[year - 1, "per_call"]
    kpi_row(
        kpi("Iron ore since 1 January", tonnes(ore), ore_change, f"vs same date {year - 1}",
            f"From 1 January to {last_date.day} {last_date:%B}. Last year: "
            f"<b>{tonnes(ore_by_year.loc[year - 1, 'year_to_date'])}</b>."),
        kpi(f"{year} among the years", f"{ordinal(rank)} of {len(ore_by_year)}",
            delta_text=("Best year at this date" if best == year else
                        f"Best: {best} <span>{tonnes(ore_by_year.loc[best, 'year_to_date'])}</span>"),
            text=f"Rank of {year} among {first_year}–{year}, for the same dates."),
        kpi("Dry bulk ship calls", whole_number(calls_now), change_pct(calls_now, calls_before),
            f"vs same date {year - 1}", "Visits of dry bulk ships at Nouadhibou since 1 January: the ships "
            "that load the ore."),
        kpi("Ore per ship call", tonnes(load_now), change_pct(load_now, load_before), f"vs same date {year - 1}",
            "Ore exported divided by the dry bulk ship calls. Higher means bigger loads."),
    )
    with card("ore"):
        show_chart(ore_chart(r))
        st.caption(
            "**How to read it:** each line adds up the tonnes exported since 1 January. Blue is this year, "
            "orange is last year, grey are the older years. Each step up is one ship being loaded."
        )
        source_line(SOURCE)

    section("Compared with other years", "The same dates in every year, then month by month.")
    with card("ore_years"):
        left, right = st.columns(2, gap="large")
        with left:
            show_chart(ore_years_chart(r))
        with right:
            show_chart(ore_months_chart(r))

    section("The numbers", f"Every year from 1 January to {last_date.day} {last_date:%B}, and the full year.")
    with card("ore_table"):
        data_table(pd.DataFrame({
            "Year": ore_by_year.index.astype(str),
            f"1 Jan to {last_date.day} {last_date:%b}": ore_by_year["year_to_date"].map(tonnes).values,
            "Change on a year": ore_by_year["change_pct"].map(percent).values,
            "Full year": ore_by_year["full_year"].map(tonnes).values,
            "Dry bulk ship calls": ships["calls"].reindex(ore_by_year.index).map(whole_number).values,
            "Ore per ship call": ships["per_call"].reindex(ore_by_year.index).map(tonnes).values,
        }))


# =============================================================================
# Imports
# =============================================================================

def imports():
    r = CONTEXT["r"]
    year, last_date = r["year"], r["last_date"]
    ytd, ports, monthly = r["imports_ytd"], r["ports"], r["monthly"]
    page_header(
        "Imports",
        "What comes into Mauritania by sea, by type of ship and by port. The type of ship tells what kind of "
        "goods come in: fuel in tankers, grain and cement in dry bulk ships, many goods in containers.",
    )
    total_now, total_before = ytd["this_year"].sum(), ytd["last_year"].sum()
    biggest = ytd["this_year"].idxmax()
    kpi_row(
        kpi("Imports since 1 January", tonnes(total_now), change_pct(total_now, total_before),
            f"vs same date {year - 1}", f"All ports, 1 January to {last_date.day} {last_date:%B}."),
        kpi("Through Nouakchott", f"{ports.loc['Nouakchott', 'imports_share_pct']}%",
            text=f"Share of the imports since 1 January. Nouadhibou: <b>{ports.loc['Nouadhibou', 'imports_share_pct']}%</b>."),
        kpi(f"Biggest type: {SHIP_TYPES[biggest].lower()}", tonnes(ytd.loc[biggest, "this_year"]),
            ytd.loc[biggest, "change_pct"], f"vs same date {year - 1}",
            f"<b>{ytd.loc[biggest, 'this_year'] / total_now * 100:.0f}%</b> of the imports since 1 January."),
        kpi("Container imports", tonnes(ytd.loc["imp_container", "this_year"]), ytd.loc["imp_container", "change_pct"],
            f"vs same date {year - 1}", "Since 1 January. Containers carry many kinds of goods: a sign of "
            "what households and firms buy."),
    )
    with card("imports"):
        title = st.empty()
        group_column, unit_column, _ = st.columns([1, 1, 2])
        group = group_column.segmented_control("Group by", ["Type of ship", "Port"], default="Type of ship",
                                               required=True, key="imports_group")
        unit = unit_column.segmented_control("Show", ["Tonnes", "Share of the total"], default="Tonnes",
                                             required=True, key="imports_unit")
        show_chart(imports_chart(r, by_port=group == "Port", share=unit != "Tonnes"), title_slot=title)
        st.caption(
            "Dry bulk: loose goods such as grain or cement. Container: boxes with many kinds of goods. "
            "Tanker: mostly fuel. Ro-ro: vehicles. The current month is left out until it is finished."
        )
        source_line(SOURCE)

    section("Since 1 January", f"Each type of ship, this year and last year, to {last_date.day} {last_date:%B}.")
    with card("imports_ytd"):
        left, right = st.columns([3, 2], gap="large")
        with left:
            show_chart(imports_ytd_chart(r))
        with right:
            st.html("<div style='height:18px'></div>")
            data_table(pd.DataFrame({
                "Type of ship": [SHIP_TYPES[key] for key in ytd.index],
                str(year): ytd["this_year"].map(tonnes).values,
                str(year - 1): ytd["last_year"].map(tonnes).values,
                "Change": ytd["change_pct"].map(percent).values,
            }))

    section("Month by month", f"The last {len(monthly)} full months, newest first.")
    with card("imports_table"):
        data_table(pd.DataFrame(
            {"Month": monthly.index.strftime("%b %Y")}
            | {label: monthly[key].map(tonnes).values for key, label in SHIP_TYPES.items()}
            | {"Total": monthly.sum(axis=1).map(tonnes).values}
        ).iloc[::-1])


# =============================================================================
# Ports: one port at a time
# =============================================================================

def ports_page():
    r = CONTEXT["r"]
    this_year, last_date = r["year"], r["last_date"]
    names = list(PORTS.values())
    by_slug = {slug: port for port, slug in PORT_SLUGS.items()}
    years = sorted(int(y) for y in r["port_years"].index.get_level_values("year").unique())

    # The port and the year come from the web address, so that a page can be shared or saved.
    port = by_slug.get(st.query_params.get("port"), names[0])
    try:
        year = int(st.query_params.get("year", this_year))
    except ValueError:
        year = this_year
    if year not in years:
        year = this_year

    def keep():
        st.query_params["port"] = PORT_SLUGS[st.session_state["port_choice"]]
        st.query_params["year"] = str(st.session_state["year_choice"])

    with filter_bar("port"):
        left, right = st.columns([1, 3], gap="large")
        left.selectbox("Port", names, index=names.index(port), key="port_choice", on_change=keep)
        right.segmented_control(
            "Year   ● full year   ○ to date", years, default=year, required=True, key="year_choice",
            format_func=lambda y: f"{y} {'○' if y == this_year else '●'}", on_change=keep,
        )

    crumb("Mauritania", port)
    page_header(port, f"<b>{PORT_ROLES[port]}.</b> {PORT_NOTES[port]}")

    # Key numbers for the chosen year. This year: 1 January to the last date, compared with the same dates.
    to_date = year == this_year
    table = r["port_years_to_date"] if to_date else r["port_years"]
    when = "since 1 January" if to_date else f"in {year}"
    compared = f"vs same date {year - 1}" if to_date else f"vs {year - 1}"
    cards = []
    for measure, label in MEASURE_LABELS.items():
        column = MEASURES[measure]
        now = table.loc[(port, year), column]
        before = table.loc[(port, year - 1), column] if (port, year - 1) in table.index else None
        if measure == "port_calls":
            types = {SHIP_TYPES[f"imp_{s}"]: table.loc[(port, year), f"portcalls_{s}"] for s in TYPE_SUFFIXES}
            main = max(types, key=types.get)
            text = (f"Ships that stopped at {port}. Most of them: <b>{main.lower()}</b> ({whole_number(types[main])})."
                    if now else f"No ship call seen at {port}.")
            value = whole_number(now)
        else:
            all_ports = table.xs(year, level="year")[column].sum()
            share = now / all_ports * 100 if all_ports else 0
            text = f"<b>{share:.0f}%</b> of all Mauritanian {label.lower()} by sea {when}."
            value = tonnes(now)
        cards.append(kpi(f"{label} {when}", value, change_pct(now, before), compared, text))
    seen = r["availability"].loc[(port, year)]
    cards.append(kpi("Days with ships", f"{int(seen['active_days'])} of {int(seen['days'])} days",
                     text=PORT_PROBLEMS[port], note=True))
    kpi_row(*cards)

    with card("port_months"):
        title = st.empty()
        measure = st.segmented_control(
            "Measure", list(MEASURE_LABELS), default=DEFAULT_MEASURE[port], required=True,
            format_func=MEASURE_LABELS.get, key=f"port_measure_{PORT_SLUGS[port]}",
        )
        left, right = st.columns([5, 2], gap="large")
        with left:
            show_chart(port_months_chart(r, port, measure, year), title_slot=title)
        with right:
            column = MEASURES[measure]
            values = {SHIP_TYPES[f"imp_{s}"]: table.loc[(port, year), f"{column}_{s}"] for s in TYPE_SUFFIXES}
            total = sum(values.values())
            rows = "".join(
                f"<tr><td>{name}</td><td class='num'>{show_value(measure, value)}</td>"
                f"<td class='num'>{value / total * 100:.0f}%</td></tr>"
                for name, value in sorted(values.items(), key=lambda item: -item[1]) if value
            ) if total else "<tr><td colspan='3'>Nothing seen.</td></tr>"
            st.html(
                f"<div class='pw-info'><div class='pw-info-title'>{MEASURE_LABELS[measure]} {when}</div>"
                f"<div class='pw-info-big'>{show_value(measure, total)}</div>By type of ship:"
                f"<table class='pw-table plain' style='margin-top:6px'><tbody>{rows}</tbody></table></div>"
            )
            st.html(
                "<div class='pw-info'><div class='pw-info-title'>Good to know</div>"
                + {
                    "port_calls": "A port call is one visit of one ship. A big ore carrier and a small ship each count once.",
                    "imports": "Tonnes unloaded. PortWatch reads them from how deep the ship sits in the water when "
                               "it arrives and when it leaves.",
                    "exports": "Tonnes loaded. PortWatch reads them from how deep the ship sits in the water when "
                               "it arrives and when it leaves.",
                }[measure] + "</div>"
            )
        source_line(SOURCE)

    section("Year by year", "The same dates in every year, so that the years can be compared.")
    with card("port_years"):
        left, right = st.columns([3, 2], gap="large")
        with left:
            show_chart(port_years_chart(r, port, measure, year))
        with right:
            st.html("<div style='height:18px'></div>")
            column = MEASURES[measure]
            to_date_values = r["port_years_to_date"].loc[port, column]
            full = r["port_years"].loc[port, column].reindex(to_date_values.index)
            data_table(pd.DataFrame({
                "Year": to_date_values.index.astype(str),
                f"1 Jan to {last_date.day} {last_date:%b}": [show_value(measure, v) for v in to_date_values],
                "Change": [percent(change_pct(a, b)) for a, b in zip(to_date_values, to_date_values.shift(1))],
                "Full year": [show_value(measure, v) if y != this_year else "—" for y, v in full.items()],
            }).iloc[::-1])


# =============================================================================
# Early warning
# =============================================================================

def early_warning():
    r = CONTEXT["r"]
    year, first_year, days, window = r["year"], r["first_year"], r["window_days"], r["window"]
    with filter_bar("window"):
        window_control("window_choice_warning")
    page_header(
        "Early warning",
        f"Are the last {days} days unusual for this time of the year? Each of the 8 numbers is compared with "
        f"the same {days} days in {first_year}–{year - 2}, the reference years.",
    )
    outside, above, below, names = outside_range(r)
    of_average = (window["this_year"] / window["mean"].replace(0, float("nan")) * 100).dropna()
    high, low = of_average.idxmax(), of_average.idxmin()
    kpi_row(
        kpi("Outside the usual range", f"{len(outside)} of {len(window)}", delta_text=f"▲ {above} above · ▼ {below} below",
            text=("; ".join(names) + ".") if names else "All the numbers are inside their usual range."),
        kpi("Highest compared with usual", f"{of_average[high]:.0f}% of average",
            text=f"<b>{SERIES[high].replace(' (number)', '')}</b>: {show_value(high, window.loc[high, 'this_year'])} "
                 f"in the last {days} days."),
        kpi("Lowest compared with usual", f"{of_average[low]:.0f}% of average",
            text=f"<b>{SERIES[low].replace(' (number)', '')}</b>: {show_value(low, window.loc[low, 'this_year'])} "
                 f"in the last {days} days."),
    )
    with card("warning"):
        show_chart(recent_chart(r))
        st.caption(
            f"**How to read it:** each row is one of the 8 numbers. 100% is the average of {first_year}–{year - 2} "
            f"for the same {days} days. A blue dot outside the grey bar (▲ or ▼) is unusual for this time of the "
            "year: look more closely at this number. **Known problem:** since early 2025, PortWatch shows very low "
            "tanker tonnes at Nouakchott, while tankers still visit the port. This is probably a measurement problem."
        )
        source_line(SOURCE)

    section("Through the year", f"The total of the {days} days before each date, this year and in past years.")
    with card("norms"):
        title = st.empty()
        choices = {"All 8 numbers": None} | {name.replace(" (number)", ""): key for key, name in SERIES.items()}
        left, _ = st.columns([1, 2])
        choice = left.selectbox("Number", list(choices), key="series_choice")
        key = choices[choice]
        show_chart(norms_chart(r) if key is None else norms_detail_chart(r, key), title_slot=title)

    section("The numbers", f"The last {days} days, last year and the usual range.")
    with card("warning_table"):
        data_table(pd.DataFrame({
            "Number": [SERIES[s] for s in window.index],
            f"Last {days} days": [show_value(s, v) for s, v in window["this_year"].items()],
            "Change on a year": window["change_pct"].map(percent).values,
            "Lowest (reference)": [show_value(s, v) for s, v in window["min"].items()],
            "Highest (reference)": [show_value(s, v) for s, v in window["max"].items()],
            "Status": window["status"].values,
        }))


# =============================================================================
# Data and limitations
# =============================================================================

def data_page():
    r, raw = CONTEXT["r"], CONTEXT["raw"]
    year, first_year, last_date, days = r["year"], r["first_year"], r["last_date"], r["window_days"]
    page_header("Data and limitations",
                "What the data covers, where it comes from, and what to keep in mind when you use it.")
    sections = {"catalog": "Data catalog", "availability": "Data availability", "sources": "Sources",
                "limitations": "Limitations", "datasets": "Datasets"}
    chosen = st.query_params.get("s") if st.query_params.get("s") in sections else "catalog"

    def keep():
        st.query_params["s"] = {label: key for key, label in sections.items()}[st.session_state["data_section"]]

    label = st.segmented_control("Part of the page", list(sections.values()), default=sections[chosen],
                                 required=True, key="data_section", on_change=keep, label_visibility="collapsed")
    chosen = {label_: key for key, label_ in sections.items()}[label]
    start, end = f"1 Jan {first_year}", f"{last_date.day} {last_date:%b} {year}"

    if chosen == "catalog":
        section("Data catalog", "The measures of the app: what each one is, its unit, the years it covers and the ports.")
        all_ports = "Nouadhibou, Nouakchott, Offshore Oil Terminal 1"
        html_table(pd.DataFrame([
            ["Port calls", "Visits of ships to a port. One ship that stops counts once.", "Number of ships",
             start, end, all_ports, "PortWatch sees a ship stop in the port area in its AIS signals."],
            ["Imports", "Goods unloaded in a port.", "Tonnes", start, end, all_ports,
             "From how deep the ship sits in the water when it arrives and leaves, and the size of the ship."],
            ["Exports", "Goods loaded in a port.", "Tonnes", start, end, all_ports, "As for imports."],
            ["Iron ore exports", "Dry bulk loaded at Nouadhibou: almost all the iron ore of SNIM.", "Tonnes",
             start, end, "Nouadhibou", "Exports of dry bulk ships at Nouadhibou."],
            ["By type of ship", "Each measure split into dry bulk, container, tanker, general cargo and ro-ro.",
             "Tonnes or number", start, end, all_ports, "The type of ship comes from the ship registers."],
            [f"The 8 numbers, last {days} days", "Totals over the last days, for the early warning page.",
             "Tonnes or number", start, end, "All ports, Nouadhibou, Nouakchott",
             "Sum of the daily numbers over the chosen number of days."],
            ["Usual range", "The lowest and highest value on the same dates in the reference years.",
             "Same as the number", f"{first_year}", f"{year - 2}", "All", "Computed by this app."],
        ], columns=["Measure", "What it is", "Unit", "Start", "Last", "Ports", "How it is made"]))
        st.caption("Frequency: daily. Geography: the 3 places that PortWatch follows in Mauritania. "
                   "Update: PortWatch adds new data once a week, usually on Tuesday; the app downloads it again every 6 hours.")

    elif chosen == "availability":
        section("Data availability", "For each port and year: the days with at least one ship, and the port calls.")
        seen = r["availability"]
        years = sorted(seen.index.get_level_values("year").unique())
        rows = []
        for port in PORTS.values():
            row = [port]
            for y in years:
                if (port, y) in seen.index and seen.loc[(port, y), "port_calls"] > 0:
                    item = seen.loc[(port, y)]
                    row.append(f"● {int(item['active_days'])} days<br><span style='color:#5f6b7a'>"
                               f"{whole_number(item['port_calls'])} calls</span>")
                else:
                    row.append("<span style='color:#9aa5b4'>○ none</span>")
            rows.append(row)
        columns = ["Port"] + [str(y) if y != year else f"{y} (to {last_date.day} {last_date:%b})" for y in years]
        html_table(pd.DataFrame(rows, columns=columns), numbers=columns[1:])
        st.caption("● ships seen that year (days with at least one ship). ○ no ship seen. PortWatch has a row for "
                   f"every port and every day since {first_year}; a day with no ship counts as 0.")

    elif chosen == "sources":
        section("Sources", "Where the numbers come from.")
        text_cards([
            ("IMF PortWatch, Daily Ports Data",
             "Port calls, imports and exports by port, day and type of ship. IMF and University of Oxford. "
             "<a href='https://portwatch.imf.org' target='_blank'>portwatch.imf.org</a>. Free and public."),
            ("PortWatch ports database",
             "The name, country and position of each port. The app uses it for the map."),
            ("AIS signals",
             "Ships send their position, speed and draught by radio. Satellites and stations on the coast collect "
             "these signals. PortWatch turns them into port calls and tonnes."),
            ("The method of PortWatch",
             "Arslanalp, Koepke and Verschuur (2021), <i>Big Data on Vessel Traffic: Nowcasting Trade Flows in Real "
             "Time</i>, IMF Working Paper 21/285."),
        ])
        st.caption("Cite the source when you use the numbers: IMF PortWatch (portwatch.imf.org).")

    elif chosen == "limitations":
        section("Limitations", "What these numbers cannot tell, and the known problems.")
        text_cards([
            ("Estimates, not customs data",
             "PortWatch estimates tonnes from ship signals. Customs statistics count the goods themselves, later."),
            ("Only trade by sea",
             "Gold (exported mostly by air), trade by road with Senegal and Mali, and fishing are not included."),
            ("Tonnes are not values",
             "A tonne of iron ore is worth much less than a tonne of goods in containers."),
            ("Numbers jump from week to week",
             "One big ship weighs a lot. That is why the app uses totals over several days and since January."),
            ("Tankers at Nouakchott",
             "Very low tanker tonnes since early 2025, while tankers still call: probably a measurement problem."),
            ("Imports in 2022",
             "Big import peaks at Nouakchott in 2022, maybe goods in transit to Mali. Still to be checked."),
            ("Gas exports",
             "The offshore terminal shows only a few loadings: most gas exports of the GTA project are missing."),
            ("Ore per ship call",
             "Some dry bulk ships at Nouadhibou bring goods in and load nothing, so this is a rough measure."),
        ])

    else:
        section("Datasets", "Download the data, or download it again from PortWatch.")
        stamp = last_date.strftime("%Y-%m-%d")
        downloaded_at = CONTEXT["downloaded_at"]
        if downloaded_at is not None:
            st.caption(f"Data downloaded from PortWatch on {downloaded_at:%d %b %Y at %H:%M} UTC. "
                       f"{len(raw):,} rows, from {long_date(raw['date'].min())} to {long_date(last_date)}.")
        else:
            st.caption(f"Saved copy of the data: {len(raw):,} rows, to {long_date(last_date)}.")
        with st.container(horizontal=True):
            st.download_button(
                "Daily data from PortWatch (CSV)", raw.to_csv(index=False, date_format="%Y-%m-%d"),
                file_name=f"portwatch_mrt_daily_{stamp}.csv", mime="text/csv",
                icon=":material/download:", on_click="ignore",
            )
            st.download_button(
                f"The 8 numbers, last {days} days (CSV)",
                r["window"].assign(name=[SERIES[s] for s in r["window"].index]).to_csv(),
                file_name=f"portwatch_mrt_last_{days}_days_{stamp}.csv", mime="text/csv",
                icon=":material/download:", on_click="ignore",
            )
            if st.button("Download the data again", icon=":material/refresh:"):
                st.cache_data.clear()
                st.session_state.pop("portwatch_problem", None)
                st.rerun()
        st.caption("The app downloads the PortWatch data by itself every 6 hours. If PortWatch does not answer, "
                   "it shows a saved copy of the data and says so at the top of the page.")


# =============================================================================
# Methodology
# =============================================================================

def methodology():
    r = CONTEXT["r"]
    year, first_year = r["year"], r["first_year"]
    page_header("Methodology",
                "How the numbers are made: from the signals of ships to port calls and tonnes, then the "
                "calculations of this app.")
    sections = {"approach": "The approach", "ships": "From ship signals to tonnes",
                "calculations": "Our calculations", "glossary": "Glossary"}
    left, right = st.columns([1, 4], gap="large")
    with left:
        chosen = side_nav(sections, "s", "method")
    with right:
        if chosen == "approach":
            section("Why weekly port figures", "The gap this app is meant to close.")
            text_cards([
                ("Official trade figures come late",
                 "Customs statistics are published weeks or months after the goods cross the border."),
                ("Mauritania's trade goes by sea",
                 "Iron ore leaves by ship from Nouadhibou, and most imports come in by ship at Nouakchott."),
                ("Ships are seen every day",
                 "Ships send signals all the time. What happens in the ports can be followed week by week."),
            ])
            section("The idea", "Read trade from the movements of ships, then compare with past years.")
            text_box(
                "Every big ship sends its position and its draught (how deep it sits in the water). PortWatch, a "
                "service of the IMF and the University of Oxford, turns these signals into <b>port calls</b> and "
                "<b>tonnes</b> loaded or unloaded, for every port and every day. This app takes the numbers for "
                "Mauritania and asks one question every week: <b>is what we see now usual for this time of the "
                "year?</b>"
            )
            section("The workflow", "Six steps, every week.")
            text_cards([
                ("Ship signals", "Ships send AIS signals with their position, speed and draught."),
                ("Port calls", "PortWatch sees when a ship stops in a port area: that is one port call."),
                ("Tonnes", "The change of draught between arrival and departure, with the size of the ship, "
                           "gives the tonnes unloaded or loaded."),
                ("Daily table", "The app downloads the daily numbers of the 3 ports in Mauritania."),
                ("Comparison", f"Totals over the last days and since 1 January are compared with "
                               f"{first_year}–{year - 2} and with last year."),
                ("Weekly update", "PortWatch adds a week of data, usually on Tuesday. The app reads it again "
                                  "every 6 hours."),
            ], step=True)
            section("How this differs from other figures")
            html_table(pd.DataFrame([
                ["Customs statistics", "Count the goods declared at the border, with their value.",
                 "Value and weight of each product.", "Weeks or months late."],
                ["Port reports", "The port authority counts ships and tonnes.", "Port traffic.",
                 "Published once a year or once a quarter."],
                ["This app", "Reads port calls and tonnes from ship signals (PortWatch).",
                 "Weight and ships, by type of ship.", "Estimates, no values, only trade by sea."],
            ], columns=["Source", "What it does", "What it measures", "Main limit"]))

        elif chosen == "ships":
            section("From ship signals to tonnes", "What PortWatch does before the data reaches this app.")
            text_cards([
                ("AIS signals", "The Automatic Identification System: big ships must send their name, position, "
                                "speed and draught by radio, many times an hour."),
                ("Port call", "A ship that enters the area of a port and stops there. Each visit counts once, "
                              "whatever the size of the ship."),
                ("Draught and size", "A loaded ship sits deeper in the water. The change of draught, with the "
                                     "deadweight of the ship (how much it can carry), gives the tonnes."),
                ("Type of ship", "Dry bulk, container, tanker, general cargo and ro-ro. The type tells what kind "
                                 "of goods the ship carries."),
            ])
            text_box(
                "The tonnes are <b>estimates</b>. They are good for the big flows that last, like the iron ore of "
                "Nouadhibou or the imports of Nouakchott, and less good for one ship or one day. That is why the "
                "app looks at totals over several days and since 1 January."
            )

        elif chosen == "calculations":
            section("Our calculations", "What the app does with the daily numbers.")
            text_cards([
                ("Days with no data", "A day with no row counts as 0: no ship was seen."),
                ("Day of the year", "Each date gets a number from 1 to 365, so that the years can be put on top "
                                    "of each other. 29 February is left out."),
                ("Recent period", "The total of the last 7, 14, 28, 56 or 91 days. 28 days is the default."),
                ("Usual range", f"The lowest and highest total on the same dates in {first_year}–{year - 2}. "
                                "Last year is shown on its own."),
                ("Since 1 January", "Totals from 1 January to the last date, in every year: a fair comparison."),
                ("Ore per ship call", "Dry bulk exports of Nouadhibou divided by its dry bulk ship calls."),
            ], step=True)

        else:
            section("Glossary")
            html_table(pd.DataFrame([
                ["AIS", "Automatic Identification System: the radio signals that ships send."],
                ["Port call", "One visit of one ship to a port."],
                ["Draught", "How deep a ship sits in the water. A loaded ship sits deeper."],
                ["Deadweight", "How many tonnes a ship can carry."],
                ["Dry bulk", "Ships that carry loose goods: iron ore, grain, cement."],
                ["Container", "Ships that carry boxes with many kinds of goods."],
                ["Tanker", "Ships that carry liquids, mostly fuel."],
                ["General cargo", "Ships that carry goods in bags, on pallets or in pieces."],
                ["Ro-ro", "Roll-on roll-off ships: vehicles drive on and off."],
                ["kt, Mt", "Thousand tonnes, million tonnes."],
                ["Usual range", f"Lowest and highest value on the same dates in {first_year}–{year - 2}."],
                ["SNIM", "Société Nationale Industrielle et Minière, the iron ore company of Mauritania."],
                ["GTA", "Greater Tortue Ahmeyim, the gas project shared by Mauritania and Senegal."],
            ], columns=["Word", "Meaning"]))


# =============================================================================
# About
# =============================================================================

def about():
    page_header("About", "What these pages are and how they are arranged.")
    text_box(
        "<b>Mauritania Port Watch</b> follows the trade of Mauritania by sea, week by week, with the data of "
        "IMF PortWatch. It answers three questions: how much iron ore leaves the country, what comes in, and "
        "whether the last weeks are unusual for the time of the year."
    )
    section("The pages")
    html_table(pd.DataFrame([
        ["Overview", "The key numbers, the ports on a map, and the 8 numbers of the last weeks."],
        ["Iron ore", "The exports of Nouadhibou since 1 January, year by year and month by month."],
        ["Imports", "What comes in, by type of ship and by port."],
        ["Ports", "One port at a time: its key numbers, its months and its years."],
        ["Early warning", "The 8 numbers that we follow, compared with the usual range."],
        ["Data and limitations", "The data catalog, what exists by port and year, the sources, the limits, "
                                 "and the files to download."],
        ["Methodology", "How PortWatch makes the numbers, and the calculations of the app."],
    ], columns=["Page", "What you find there"]), plain=True)
    section("Updates")
    text_box(
        "PortWatch adds a week of data once a week, usually on Tuesday. The app downloads the data again every "
        "6 hours, so the pages are up to date without any work. The app is made with Python: Streamlit for the "
        "pages, pandas for the tables and Plotly for the charts."
    )
