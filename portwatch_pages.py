"""
The pages of the app. Each function below draws one page.

streamlit_app.py downloads the data, puts the tables in CONTEXT, and runs the page that the visitor chose.
Every text is written twice, in English and in French: tr("English", "français").
"""
import pandas as pd
import streamlit as st

from portwatch_charts import (
    imports_chart,
    imports_ytd_chart,
    measure_name,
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
    PORT_SLUGS,
    PORTS,
    SERIES,
    SHIP_TYPES,
    TYPE_SUFFIXES,
    change_pct,
    percent,
    port_label,
    port_role,
    series_name,
    show_value,
    status_text,
    tonnes,
    type_name,
    whole_number,
)
from portwatch_i18n import (
    day_month,
    day_short_month,
    local_number,
    long_date,
    month_year,
    ordinal,
    percent_sign,
    short_date,
    tr,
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
MEASURE_KEYS = ["port_calls", "imports", "exports"]

# What each port does, and what PortWatch sees well, or not, there (English, French).
PORT_NOTES = {
    "Nouadhibou": (
        "Almost all of Mauritania's iron ore leaves from here, on big dry bulk ships. "
        "The port also takes in fuel and goods for the north of the country.",
        "Presque tout le minerai de fer de la Mauritanie part d'ici, sur de grands vraquiers. "
        "Le port reçoit aussi du carburant et des marchandises pour le nord du pays.",
    ),
    "Nouakchott": (
        "The Port of Friendship, in the capital. Most of the food, fuel, building materials "
        "and vehicles of the country come in here.",
        "Le port de l'Amitié, dans la capitale. La plus grande partie de la nourriture, du carburant, "
        "des matériaux de construction et des véhicules du pays arrive ici.",
    ),
    "Offshore Oil Terminal 1": (
        "A terminal at sea, in the area of the GTA gas project shared with Senegal. "
        "PortWatch sees only a few loadings here.",
        "Un terminal en mer, dans la zone du projet gazier GTA partagé avec le Sénégal. "
        "PortWatch n'y voit que quelques chargements.",
    ),
}
PORT_PROBLEMS = {
    "Nouadhibou": (
        "Some dry bulk ships bring goods in and load nothing, so the ore per ship call is only "
        "a rough measure of the size of the loads.",
        "Certains vraquiers apportent des marchandises et ne chargent rien : le minerai par escale n'est "
        "donc qu'une mesure approximative de la taille des chargements.",
    ),
    "Nouakchott": (
        "Tanker tonnes are very low since early 2025, while tankers still call: probably a "
        "measurement problem. The big import peaks of 2022 are still to be checked.",
        "Les tonnes des pétroliers sont très basses depuis début 2025, alors que les pétroliers font "
        "toujours escale : sans doute un problème de mesure. Les grands pics d'importations de 2022 "
        "restent à vérifier.",
    ),
    "Offshore Oil Terminal 1": (
        "Most of the gas exports are missing: the numbers here are far below the real exports.",
        "La plupart des exportations de gaz manquent : les chiffres sont très en dessous des "
        "exportations réelles.",
    ),
}
MAIN_ROLE = {"Nouadhibou": ("Iron ore", "Minerai de fer"), "Nouakchott": ("Imports", "Importations"),
             "Offshore Oil Terminal 1": ("Gas area", "Zone gazière")}
DEFAULT_MEASURE = {"Nouadhibou": "exports", "Nouakchott": "imports", "Offshore Oil Terminal 1": "exports"}


def source():
    return tr("<b>Source</b> IMF PortWatch, Daily Ports Data (IMF and University of Oxford), "
              "estimates from the AIS signals of ships.",
              "<b>Source</b> FMI PortWatch, Daily Ports Data (FMI et Université d'Oxford), "
              "estimations à partir des signaux AIS des navires.")


def pct(value):
    """24.3 -> '24%' (French: '24 %')"""
    return local_number(f"{value:.0f}") + percent_sign()


def vs_date(year):
    return tr(f"vs same date {year}", f"vs même date {year}")


def since_january():
    return tr("since 1 January", "depuis le 1er janvier")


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

    labels = {days: tr(f"{days} days", f"{days} jours") for days in WINDOW_CHOICES}
    st.segmented_control(
        tr("Length of the recent period", "Durée de la période récente"), WINDOW_CHOICES, default=window_days(),
        required=True, format_func=labels.get, key=key, on_change=keep,
        help=tr("The total of the last days is compared with the same days in past years. 28 days is a good "
                "choice: with 7 days, one big ship changes the total a lot.",
                "Le total des derniers jours est comparé aux mêmes jours des années passées. 28 jours est un bon "
                "choix : sur 7 jours, un seul grand navire change beaucoup le total."),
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
    names = [f"{row['status'][0]} {lower_first(series_name(key))}" for key, row in outside.iterrows()]
    return outside, above, len(outside) - above, names


def above_below(above, below):
    return tr(f"▲ {above} above · ▼ {below} below", f"▲ {above} au-dessus · ▼ {below} en dessous")


# =============================================================================
# Overview
# =============================================================================

def overview():
    r = CONTEXT["r"]
    year, first_year, last_date, days = r["year"], r["first_year"], r["last_date"], r["window_days"]
    window, ports = r["window"], r["ports"]
    page_header(
        tr("Overview", "Vue d'ensemble"),
        tr(f"Mauritania's trade by sea, seen from the signals that ships send. Data to <b>{long_date(last_date)}</b>, "
           "new data every week.",
           f"Le commerce maritime de la Mauritanie, vu à travers les signaux des navires. Données au "
           f"<b>{long_date(last_date)}</b>, nouvelles données chaque semaine."),
    )

    ore, ore_change, rank, best = ore_numbers(r)
    outside, above, below, names = outside_range(r)
    calls = window.loc["port_calls"]
    years = len(r["ore_by_year"])
    best_ore = tonnes(r["ore_by_year"].loc[best, "year_to_date"])
    nkc_share = pct(ports.loc["Nouakchott", "imports_share_pct"])
    listed = (tr(": ", " : ") + "; ".join(names) + ".") if names else "."
    kpi_row(
        kpi(tr("Iron ore since 1 January", "Minerai de fer depuis le 1er janvier"), tonnes(ore), ore_change,
            vs_date(year - 1),
            tr(f"Dry bulk loaded at Nouadhibou. <b>{ordinal(rank)}</b> of {years} years at this date. "
               f"Best: <b>{best}</b>, {best_ore}.",
               f"Vrac sec chargé à Nouadhibou. <b>{ordinal(rank)}</b> sur {years} années à cette date. "
               f"Meilleure : <b>{best}</b>, {best_ore}.")),
        kpi(tr(f"Imports, last {days} days", f"Importations, {days} derniers jours"),
            tonnes(window.loc["imports_total", "this_year"]), window.loc["imports_total", "change_pct"],
            tr(f"vs same days {year - 1}", f"vs mêmes jours {year - 1}"),
            tr(f"All ports. Nouakchott takes <b>{nkc_share}</b> of the imports since 1 January.",
               f"Tous les ports. Nouakchott reçoit <b>{nkc_share}</b> des importations depuis le 1er janvier.")),
        kpi(tr(f"Exports, last {days} days", f"Exportations, {days} derniers jours"),
            tonnes(window.loc["exports_total", "this_year"]), window.loc["exports_total", "change_pct"],
            tr(f"vs same days {year - 1}", f"vs mêmes jours {year - 1}"),
            tr(f"All ports. <b>{whole_number(calls['this_year'])}</b> port calls in the same days "
               f"({percent(calls['change_pct'])} on a year).",
               f"Tous les ports. <b>{whole_number(calls['this_year'])}</b> escales sur les mêmes jours "
               f"({percent(calls['change_pct'])} sur un an).")),
        kpi(tr("Outside the usual range", "Hors de la fourchette habituelle"), str(len(outside)),
            unit=tr(f"of {len(window)}", f"sur {len(window)}"), delta_text=above_below(above, below),
            text=tr(f"Numbers whose last {days} days are above or below every year of {first_year}–{year - 2}",
                    f"Indicateurs dont les {days} derniers jours sont au-dessus ou en dessous de toutes les années "
                    f"{first_year}–{year - 2}") + listed),
    )

    with card("ports"):
        card_title(tr("Mauritania's ports since 1 January", "Les ports de la Mauritanie depuis le 1er janvier"),
                   tr(f"From 1 January to {long_date(last_date)}.", f"Du 1er janvier au {long_date(last_date)}."))
        measures = {"trade": tr("Trade (in + out)", "Échanges (entrées + sorties)")} | {
            key: measure_name(key) for key in MEASURE_KEYS}
        left, right = st.columns([5, 3], vertical_alignment="bottom")
        measure = left.segmented_control(tr("Measure", "Mesure"), list(measures), default="trade", required=True,
                                         format_func=measures.get, key="overview_measure")
        with right:
            hint(tr("Click a port on the map, or its row in the table, to open its page.",
                    "Cliquez sur un port de la carte, ou sur sa ligne du tableau, pour ouvrir sa page."))

        left, right = st.columns([5, 7], gap="large")
        with left:
            located = [port for port in ports.index if port in PORT_SLUGS]
            event = show_chart(ports_map(r, measure), show_title=False, key="overview_map", on_select="rerun")
            points = event.selection.points if event else []
            if points:
                open_port(located[points[0]["curve_number"]])
        with right:
            trade = ports["imports"] + ports["exports"]
            order = list((trade if measure == "trade" else ports[measure]).sort_values(ascending=False).index)
            port_column, share_column = tr("Port", "Port"), tr("Share", "Part")
            table = pd.DataFrame({
                port_column: [port_label(port) for port in order],
                tr("Main role", "Rôle principal"): [tr(*MAIN_ROLE[port]) if port in MAIN_ROLE else "" for port in order],
                tr("Port calls", "Escales"): ports.loc[order, "port_calls"].map(whole_number).values,
                tr("Imports", "Importations"): ports.loc[order, "imports"].map(tonnes).values,
                tr("Exports", "Exportations"): ports.loc[order, "exports"].map(tonnes).values,
                share_column: [pct(trade[port] / trade.sum() * 100) for port in order],
            })
            config = {column: st.column_config.TextColumn(alignment="right") for column in table.columns[2:]}
            config[port_column] = st.column_config.TextColumn(width="medium")
            config[share_column] = st.column_config.TextColumn(
                alignment="right", help=tr("Share of trade (imports + exports)", "Part des échanges (importations + exportations)"))
            picked = st.dataframe(table, hide_index=True, column_config=config, width="stretch",
                                  on_select="rerun", selection_mode="single-row", key="overview_table")
            if picked.selection.rows:
                open_port(order[picked.selection.rows[0]])
            st.caption(tr(
                "Share: imports + exports of the port, in percent of all Mauritanian trade by sea since "
                "1 January. Iron ore makes Nouadhibou the biggest port by weight; Nouakchott has the most ships.",
                "Part : importations + exportations du port, en pourcentage de tout le commerce "
                "maritime mauritanien depuis le 1er janvier. Le minerai de fer fait de Nouadhibou le plus grand "
                "port en poids ; Nouakchott reçoit le plus de navires.",
            ))
            show_chart(ports_share_chart(r))
        source_line(source() + tr(" Port positions: PortWatch ports database.",
                                  " Position des ports : base des ports de PortWatch."))

    section(tr("The last weeks at a glance", "Les dernières semaines en un coup d'œil"),
            tr(f"The 8 numbers that we follow, over the last {days} days, compared with the same days in past years.",
               f"Les 8 indicateurs suivis, sur les {days} derniers jours, comparés aux mêmes jours des années passées."))
    with card("glance"):
        show_chart(recent_chart(r))
        left, right = st.columns([3, 1], vertical_alignment="center")
        left.caption(tr(
            f"100% is the average of {first_year}–{year - 2} for the same days. A green dot outside the grey bar "
            "(▲ or ▼) is unusual for this time of the year.",
            f"100 % est la moyenne de {first_year}–{year - 2} pour les mêmes jours. Un point vert hors de la barre "
            "grise (▲ ou ▼) est inhabituel pour cette période de l'année.",
        ))
        right.page_link(PAGES["early_warning"], label=tr("Open the early warning page", "Ouvrir la page d'alerte"),
                        icon=":material/arrow_forward:")


# =============================================================================
# Iron ore
# =============================================================================

def iron_ore():
    r = CONTEXT["r"]
    year, first_year, last_date = r["year"], r["first_year"], r["last_date"]
    ore_by_year, ships = r["ore_by_year"], r["ore_ships"]
    page_header(
        tr("Iron ore", "Minerai de fer"),
        tr("The dry bulk loaded at Nouadhibou is almost all the iron ore of SNIM, the main export of Mauritania "
           "by weight. Here it is year by year and month by month.",
           "Le vrac sec chargé à Nouadhibou est presque entièrement le minerai de fer de la SNIM, la première "
           "exportation de la Mauritanie en poids. Le voici année par année et mois par mois."),
    )
    ore, ore_change, rank, best = ore_numbers(r)
    calls_now, calls_before = ships.loc[year, "calls"], ships.loc[year - 1, "calls"]
    load_now, load_before = ships.loc[year, "per_call"], ships.loc[year - 1, "per_call"]
    last_year_ore = tonnes(ore_by_year.loc[year - 1, "year_to_date"])
    best_ore = tonnes(ore_by_year.loc[best, "year_to_date"])
    kpi_row(
        kpi(tr("Iron ore since 1 January", "Minerai de fer depuis le 1er janvier"), tonnes(ore), ore_change,
            vs_date(year - 1),
            tr(f"From 1 January to {day_month(last_date)}. Last year: <b>{last_year_ore}</b>.",
               f"Du 1er janvier au {day_month(last_date)}. L'an dernier : <b>{last_year_ore}</b>.")),
        kpi(tr(f"{year} among the years", f"{year} parmi les années"), ordinal(rank),
            unit=tr(f"of {len(ore_by_year)}", f"sur {len(ore_by_year)}"),
            delta_text=(tr("Best year at this date", "Meilleure année à cette date") if best == year else
                        tr(f"Best: {best} <span>{best_ore}</span>", f"Meilleure : {best} <span>{best_ore}</span>")),
            text=tr(f"Rank of {year} among {first_year}–{year}, for the same dates.",
                    f"Rang de {year} parmi {first_year}–{year}, pour les mêmes dates.")),
        kpi(tr("Dry bulk ship calls", "Escales de vraquiers"), whole_number(calls_now),
            change_pct(calls_now, calls_before), vs_date(year - 1),
            tr("Visits of dry bulk ships at Nouadhibou since 1 January: the ships that load the ore.",
               "Visites de vraquiers à Nouadhibou depuis le 1er janvier : les navires qui chargent le minerai.")),
        kpi(tr("Ore per ship call", "Minerai par escale"), tonnes(load_now), change_pct(load_now, load_before),
            vs_date(year - 1),
            tr("Ore exported divided by the dry bulk ship calls. Higher means bigger loads.",
               "Minerai exporté divisé par les escales de vraquiers. Plus haut veut dire des chargements plus gros.")),
    )
    with card("ore"):
        show_chart(ore_chart(r))
        st.caption(tr(
            "**How to read it:** each line adds up the tonnes exported since 1 January. Green is this year, "
            "yellow is last year, grey are the older years. Each step up is one ship being loaded.",
            "**Comment lire :** chaque ligne additionne les tonnes exportées depuis le 1er janvier. Vert : cette "
            "année, jaune : l'an dernier, gris : les années plus anciennes. Chaque marche est un navire chargé.",
        ))
        source_line(source())

    section(tr("Compared with other years", "Comparé aux autres années"),
            tr("The same dates in every year, then month by month.",
               "Les mêmes dates chaque année, puis mois par mois."))
    with card("ore_years"):
        left, right = st.columns(2, gap="large")
        with left:
            show_chart(ore_years_chart(r))
        with right:
            show_chart(ore_months_chart(r))

    section(tr("The numbers", "Les chiffres"),
            tr(f"Every year from 1 January to {day_month(last_date)}, and the full year.",
               f"Chaque année du 1er janvier au {day_month(last_date)}, et l'année complète."))
    with card("ore_table"):
        data_table(pd.DataFrame({
            tr("Year", "Année"): ore_by_year.index.astype(str),
            tr(f"1 Jan to {day_short_month(last_date)}", f"1er janv. au {day_short_month(last_date)}"):
                ore_by_year["year_to_date"].map(tonnes).values,
            tr("Change on a year", "Évolution sur un an"): ore_by_year["change_pct"].map(percent).values,
            tr("Full year", "Année complète"): ore_by_year["full_year"].map(tonnes).values,
            tr("Dry bulk ship calls", "Escales de vraquiers"):
                ships["calls"].reindex(ore_by_year.index).map(whole_number).values,
            tr("Ore per ship call", "Minerai par escale"):
                ships["per_call"].reindex(ore_by_year.index).map(tonnes).values,
        }))


# =============================================================================
# Imports
# =============================================================================

def imports():
    r = CONTEXT["r"]
    year, last_date = r["year"], r["last_date"]
    ytd, ports, monthly = r["imports_ytd"], r["ports"], r["monthly"]
    page_header(
        tr("Imports", "Importations"),
        tr("What comes into Mauritania by sea, by type of ship and by port. The type of ship tells what kind of "
           "goods come in: fuel in tankers, grain and cement in dry bulk ships, many goods in containers.",
           "Ce qui entre en Mauritanie par la mer, par type de navire et par port. Le type de navire indique le "
           "genre de marchandises : du carburant dans les pétroliers, des céréales et du ciment dans les "
           "vraquiers, des produits très variés dans les conteneurs."),
    )
    total_now, total_before = ytd["this_year"].sum(), ytd["last_year"].sum()
    biggest = ytd["this_year"].idxmax()
    nkc_share = pct(ports.loc["Nouakchott", "imports_share_pct"])
    ndb_share = pct(ports.loc["Nouadhibou", "imports_share_pct"])
    biggest_share = pct(ytd.loc[biggest, "this_year"] / total_now * 100)
    kpi_row(
        kpi(tr("Imports since 1 January", "Importations depuis le 1er janvier"), tonnes(total_now),
            change_pct(total_now, total_before), vs_date(year - 1),
            tr(f"All ports, 1 January to {day_month(last_date)}.",
               f"Tous les ports, du 1er janvier au {day_month(last_date)}.")),
        kpi(tr("Through Nouakchott", "Par Nouakchott"), nkc_share,
            text=tr(f"Share of the imports since 1 January. Nouadhibou: <b>{ndb_share}</b>.",
                    f"Part des importations depuis le 1er janvier. Nouadhibou : <b>{ndb_share}</b>.")),
        kpi(tr(f"Biggest type: {type_name(biggest).lower()}", f"Premier type : {type_name(biggest).lower()}"),
            tonnes(ytd.loc[biggest, "this_year"]), ytd.loc[biggest, "change_pct"], vs_date(year - 1),
            tr(f"<b>{biggest_share}</b> of the imports since 1 January.",
               f"<b>{biggest_share}</b> des importations depuis le 1er janvier.")),
        kpi(tr("Container imports", "Importations en conteneurs"), tonnes(ytd.loc["imp_container", "this_year"]),
            ytd.loc["imp_container", "change_pct"], vs_date(year - 1),
            tr("Since 1 January. Containers carry many kinds of goods: a sign of what households and firms buy.",
               "Depuis le 1er janvier. Les conteneurs portent des produits très variés : un signe de ce que "
               "les ménages et les entreprises achètent.")),
    )
    with card("imports"):
        title = st.empty()
        group_column, unit_column, _ = st.columns([1, 1, 2])
        groups = {"ship": tr("Type of ship", "Type de navire"), "port": tr("Port", "Port")}
        units = {"tonnes": tr("Tonnes", "Tonnes"), "share": tr("Share of the total", "Part du total")}
        group = group_column.segmented_control(tr("Group by", "Grouper par"), list(groups), default="ship",
                                               required=True, format_func=groups.get, key="imports_group")
        unit = unit_column.segmented_control(tr("Show", "Afficher"), list(units), default="tonnes",
                                             required=True, format_func=units.get, key="imports_unit")
        show_chart(imports_chart(r, by_port=group == "port", share=unit == "share"), title_slot=title)
        st.caption(tr(
            "Dry bulk: loose goods such as grain or cement. Container: boxes with many kinds of goods. "
            "Tanker: mostly fuel. Ro-ro: vehicles. The current month is left out until it is finished.",
            "Vrac sec : marchandises en vrac comme les céréales ou le ciment. Conteneurs : des boîtes avec toutes "
            "sortes de produits. Pétroliers : surtout du carburant. Roulier : des véhicules. Le mois en cours "
            "n'est pas montré tant qu'il n'est pas fini.",
        ))
        source_line(source())

    section(tr("Since 1 January", "Depuis le 1er janvier"),
            tr(f"Each type of ship, this year and last year, to {day_month(last_date)}.",
               f"Chaque type de navire, cette année et l'an dernier, au {day_month(last_date)}."))
    with card("imports_ytd"):
        left, right = st.columns([3, 2], gap="large")
        with left:
            show_chart(imports_ytd_chart(r))
        with right:
            st.html("<div style='height:18px'></div>")
            data_table(pd.DataFrame({
                tr("Type of ship", "Type de navire"): [type_name(key) for key in ytd.index],
                str(year): ytd["this_year"].map(tonnes).values,
                str(year - 1): ytd["last_year"].map(tonnes).values,
                tr("Change", "Évolution"): ytd["change_pct"].map(percent).values,
            }))

    section(tr("Month by month", "Mois par mois"),
            tr(f"The last {len(monthly)} full months, newest first.",
               f"Les {len(monthly)} derniers mois complets, du plus récent au plus ancien."))
    with card("imports_table"):
        data_table(pd.DataFrame(
            {tr("Month", "Mois"): [month_year(month) for month in monthly.index]}
            | {type_name(key): monthly[key].map(tonnes).values for key in SHIP_TYPES}
            | {"Total": monthly.sum(axis=1).map(tonnes).values}
        ).iloc[::-1])


# =============================================================================
# Ports: one port at a time
# =============================================================================

GOOD_TO_KNOW = {
    "port_calls": ("A port call is one visit of one ship. A big ore carrier and a small ship each count once.",
                   "Une escale est une visite d'un navire. Un grand minéralier et un petit navire comptent "
                   "chacun une fois."),
    "imports": ("Tonnes unloaded. PortWatch reads them from how deep the ship sits in the water when it arrives "
                "and when it leaves.",
                "Tonnes déchargées. PortWatch les lit dans l'enfoncement du navire dans l'eau à l'arrivée et "
                "au départ."),
    "exports": ("Tonnes loaded. PortWatch reads them from how deep the ship sits in the water when it arrives "
                "and when it leaves.",
                "Tonnes chargées. PortWatch les lit dans l'enfoncement du navire dans l'eau à l'arrivée et "
                "au départ."),
}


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
        labels = {name: port_label(name) for name in names}
        left.selectbox(tr("Port", "Port"), names, index=names.index(port), format_func=labels.get,
                       key="port_choice", on_change=keep)
        right.segmented_control(
            tr("Year   ● full year   ○ to date", "Année   ● année complète   ○ à ce jour"), years, default=year,
            required=True, key="year_choice", format_func=lambda y: f"{y} {'○' if y == this_year else '●'}",
            on_change=keep,
        )

    label = port_label(port)
    crumb(tr("Mauritania", "Mauritanie"), label)
    page_header(label, f"<b>{port_role(port)}.</b> {tr(*PORT_NOTES[port])}")

    # Key numbers for the chosen year. This year: 1 January to the last date, compared with the same dates.
    to_date = year == this_year
    table = r["port_years_to_date"] if to_date else r["port_years"]
    when = since_january() if to_date else tr(f"in {year}", f"en {year}")
    compared = vs_date(year - 1) if to_date else f"vs {year - 1}"
    cards = []
    for measure in MEASURE_KEYS:
        name = measure_name(measure)
        column = MEASURES[measure]
        now = table.loc[(port, year), column]
        before = table.loc[(port, year - 1), column] if (port, year - 1) in table.index else None
        if measure == "port_calls":
            types = {type_name(s): table.loc[(port, year), f"portcalls_{s}"] for s in TYPE_SUFFIXES}
            main = max(types, key=types.get)
            count = whole_number(types[main])
            text = (tr(f"Ships that stopped at {label}. Most of them: <b>{main.lower()}</b> ({count}).",
                       f"Navires qui ont fait escale à {label}. La plupart : <b>{main.lower()}</b> ({count}).")
                    if now else tr(f"No ship call seen at {label}.", f"Aucune escale vue à {label}."))
            value = whole_number(now)
        else:
            all_ports = table.xs(year, level="year")[column].sum()
            share = pct(now / all_ports * 100 if all_ports else 0)
            text = tr(f"<b>{share}</b> of all Mauritanian {name.lower()} by sea {when}.",
                      f"<b>{share}</b> de toutes les {name.lower()} maritimes de la Mauritanie {when}.")
            value = tonnes(now)
        cards.append(kpi(f"{name} {when}", value, change_pct(now, before), compared, text))
    seen = r["availability"].loc[(port, year)]
    cards.append(kpi(tr("Days with ships", "Jours avec des navires"), whole_number(seen["active_days"]),
                     unit=tr(f"of {int(seen['days'])} days", f"sur {int(seen['days'])} jours"),
                     text=tr(*PORT_PROBLEMS[port]), note=True))
    kpi_row(*cards)

    with card("port_months"):
        title = st.empty()
        measure = st.segmented_control(
            tr("Measure", "Mesure"), MEASURE_KEYS, default=DEFAULT_MEASURE[port], required=True,
            format_func={m: measure_name(m) for m in MEASURE_KEYS}.get, key=f"port_measure_{PORT_SLUGS[port]}",
        )
        left, right = st.columns([5, 2], gap="large")
        with left:
            show_chart(port_months_chart(r, port, measure, year), title_slot=title)
        with right:
            column = MEASURES[measure]
            values = {type_name(s): table.loc[(port, year), f"{column}_{s}"] for s in TYPE_SUFFIXES}
            total = sum(values.values())
            rows = "".join(
                f"<tr><td>{name}</td><td class='num'>{show_value(measure, value)}</td>"
                f"<td class='num'>{pct(value / total * 100)}</td></tr>"
                for name, value in sorted(values.items(), key=lambda item: -item[1]) if value
            ) if total else f"<tr><td colspan='3'>{tr('Nothing seen.', 'Rien vu.')}</td></tr>"
            st.html(
                f"<div class='pw-info'><div class='pw-info-title'>{measure_name(measure)} {when}</div>"
                f"<div class='pw-info-big'>{show_value(measure, total)}</div>"
                f"{tr('By type of ship:', 'Par type de navire :')}"
                f"<table class='pw-table plain' style='margin-top:6px'><tbody>{rows}</tbody></table></div>"
            )
            st.html(
                f"<div class='pw-info'><div class='pw-info-title'>{tr('Good to know', 'Bon à savoir')}</div>"
                f"{tr(*GOOD_TO_KNOW[measure])}</div>"
            )
        source_line(source())

    section(tr("Year by year", "Année par année"),
            tr("The same dates in every year, so that the years can be compared.",
               "Les mêmes dates chaque année, pour pouvoir comparer les années."))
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
                tr("Year", "Année"): to_date_values.index.astype(str),
                tr(f"1 Jan to {day_short_month(last_date)}", f"1er janv. au {day_short_month(last_date)}"):
                    [show_value(measure, v) for v in to_date_values],
                tr("Change", "Évolution"):
                    [percent(change_pct(a, b)) for a, b in zip(to_date_values, to_date_values.shift(1))],
                tr("Full year", "Année complète"):
                    [show_value(measure, v) if y != this_year else "—" for y, v in full.items()],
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
        tr("Early warning", "Alerte précoce"),
        tr(f"Are the last {days} days unusual for this time of the year? Each of the 8 numbers is compared with "
           f"the same {days} days in {first_year}–{year - 2}, the reference years.",
           f"Les {days} derniers jours sont-ils inhabituels pour cette période de l'année ? Chacun des 8 "
           f"indicateurs est comparé aux mêmes {days} jours de {first_year}–{year - 2}, les années de référence."),
    )
    outside, above, below, names = outside_range(r)
    of_average = (window["this_year"] / window["mean"].replace(0, float("nan")) * 100).dropna()
    high, low = of_average.idxmax(), of_average.idxmin()
    of_avg = tr("of average", "de la moyenne")
    kpi_row(
        kpi(tr("Outside the usual range", "Hors de la fourchette habituelle"), str(len(outside)),
            unit=tr(f"of {len(window)}", f"sur {len(window)}"), delta_text=above_below(above, below),
            text=("; ".join(names) + ".") if names else tr("All the numbers are inside their usual range.",
                                                           "Tous les indicateurs sont dans leur fourchette habituelle.")),
        kpi(tr("Highest compared with usual", "Le plus haut par rapport à l'habitude"), pct(of_average[high]),
            unit=of_avg,
            text=tr(f"<b>{series_name(high)}</b>: {show_value(high, window.loc[high, 'this_year'])} "
                    f"in the last {days} days.",
                    f"<b>{series_name(high)}</b> : {show_value(high, window.loc[high, 'this_year'])} "
                    f"sur les {days} derniers jours.")),
        kpi(tr("Lowest compared with usual", "Le plus bas par rapport à l'habitude"), pct(of_average[low]),
            unit=of_avg,
            text=tr(f"<b>{series_name(low)}</b>: {show_value(low, window.loc[low, 'this_year'])} "
                    f"in the last {days} days.",
                    f"<b>{series_name(low)}</b> : {show_value(low, window.loc[low, 'this_year'])} "
                    f"sur les {days} derniers jours.")),
    )
    with card("warning"):
        show_chart(recent_chart(r))
        st.caption(tr(
            f"**How to read it:** each row is one of the 8 numbers. 100% is the average of {first_year}–{year - 2} "
            f"for the same {days} days. A green dot outside the grey bar (▲ or ▼) is unusual for this time of the "
            "year: look more closely at this number. **Known problem:** since early 2025, PortWatch shows very low "
            "tanker tonnes at Nouakchott, while tankers still visit the port. This is probably a measurement problem.",
            f"**Comment lire :** chaque ligne est l'un des 8 indicateurs. 100 % est la moyenne de "
            f"{first_year}–{year - 2} pour les mêmes {days} jours. Un point vert hors de la barre grise (▲ ou ▼) est "
            "inhabituel pour cette période de l'année : regardez cet indicateur de plus près. **Problème connu :** "
            "depuis début 2025, PortWatch montre des tonnes très basses pour les pétroliers à Nouakchott, alors que "
            "les pétroliers font toujours escale. C'est sans doute un problème de mesure.",
        ))
        source_line(source())

    section(tr("Through the year", "Au fil de l'année"),
            tr(f"The total of the {days} days before each date, this year and in past years.",
               f"Le total des {days} jours avant chaque date, cette année et les années passées."))
    with card("norms"):
        title = st.empty()
        choices = {"all": tr("All 8 numbers", "Les 8 indicateurs")} | {k: series_name(k) for k in SERIES}
        left, _ = st.columns([1, 2])
        key = left.selectbox(tr("Number", "Indicateur"), list(choices), key="series_choice", format_func=choices.get)
        show_chart(norms_chart(r) if key == "all" else norms_detail_chart(r, key), title_slot=title)

    section(tr("The numbers", "Les chiffres"),
            tr(f"The last {days} days, last year and the usual range.",
               f"Les {days} derniers jours, l'an dernier et la fourchette habituelle."))
    with card("warning_table"):
        data_table(pd.DataFrame({
            tr("Number", "Indicateur"): [series_name(s) for s in window.index],
            tr(f"Last {days} days", f"{days} derniers jours"): [show_value(s, v) for s, v in window["this_year"].items()],
            tr("Change on a year", "Évolution sur un an"): window["change_pct"].map(percent).values,
            tr("Lowest (reference)", "Plus bas (référence)"): [show_value(s, v) for s, v in window["min"].items()],
            tr("Highest (reference)", "Plus haut (référence)"): [show_value(s, v) for s, v in window["max"].items()],
            tr("Status", "Situation"): window["status"].map(status_text).values,
        }))


# =============================================================================
# Data and limitations
# =============================================================================

def data_page():
    r, raw = CONTEXT["r"], CONTEXT["raw"]
    year, first_year, last_date, days = r["year"], r["first_year"], r["last_date"], r["window_days"]
    page_header(tr("Data and limitations", "Données et limites"),
                tr("What the data covers, where it comes from, and what to keep in mind when you use it.",
                   "Ce que couvrent les données, d'où elles viennent, et ce qu'il faut garder en tête "
                   "pour les utiliser."))
    sections = {"catalog": tr("Data catalog", "Catalogue des données"),
                "availability": tr("Data availability", "Disponibilité des données"),
                "sources": tr("Sources", "Sources"), "limitations": tr("Limitations", "Limites"),
                "datasets": tr("Datasets", "Jeux de données")}
    chosen = st.query_params.get("s") if st.query_params.get("s") in sections else "catalog"

    def keep():
        st.query_params["s"] = st.session_state["data_section"]

    chosen = st.segmented_control(tr("Part of the page", "Partie de la page"), list(sections), default=chosen,
                                  required=True, format_func=sections.get, key="data_section", on_change=keep,
                                  label_visibility="collapsed")
    start = tr(f"1 Jan {first_year}", f"1er janv. {first_year}")
    end = short_date(last_date)

    if chosen == "catalog":
        section(sections["catalog"],
                tr("The measures of the app: what each one is, its unit, the years it covers and the ports.",
                   "Les mesures de l'application : ce que chacune représente, son unité, les années couvertes "
                   "et les ports."))
        all_ports = ", ".join(port_label(port) for port in PORTS.values())
        tonnes_or_number = tr("Tonnes or number", "Tonnes ou nombre")
        rows = [
            [tr("Port calls", "Escales"),
             tr("Visits of ships to a port. One ship that stops counts once.",
                "Visites de navires dans un port. Un navire qui s'arrête compte une fois."),
             tr("Number of ships", "Nombre de navires"), start, end, all_ports,
             tr("PortWatch sees a ship stop in the port area in its AIS signals.",
                "PortWatch voit dans ses signaux AIS qu'un navire s'arrête dans la zone du port.")],
            [tr("Imports", "Importations"), tr("Goods unloaded in a port.", "Marchandises déchargées dans un port."),
             "Tonnes", start, end, all_ports,
             tr("From how deep the ship sits in the water when it arrives and leaves, and the size of the ship.",
                "D'après l'enfoncement du navire dans l'eau à l'arrivée et au départ, et la taille du navire.")],
            [tr("Exports", "Exportations"), tr("Goods loaded in a port.", "Marchandises chargées dans un port."),
             "Tonnes", start, end, all_ports, tr("As for imports.", "Comme pour les importations.")],
            [tr("Iron ore exports", "Exportations de minerai de fer"),
             tr("Dry bulk loaded at Nouadhibou: almost all the iron ore of SNIM.",
                "Vrac sec chargé à Nouadhibou : presque tout le minerai de fer de la SNIM."),
             "Tonnes", start, end, "Nouadhibou",
             tr("Exports of dry bulk ships at Nouadhibou.", "Exportations des vraquiers à Nouadhibou.")],
            [tr("By type of ship", "Par type de navire"),
             tr("Each measure split into dry bulk, container, tanker, general cargo and ro-ro.",
                "Chaque mesure répartie entre vrac sec, conteneurs, pétroliers, marchandises diverses et roulier."),
             tonnes_or_number, start, end, all_ports,
             tr("The type of ship comes from the ship registers.", "Le type de navire vient des registres de navires.")],
            [tr(f"The 8 numbers, last {days} days", f"Les 8 indicateurs, {days} derniers jours"),
             tr("Totals over the last days, for the early warning page.",
                "Totaux des derniers jours, pour la page d'alerte précoce."),
             tonnes_or_number, start, end,
             tr("All ports, Nouadhibou, Nouakchott", "Tous les ports, Nouadhibou, Nouakchott"),
             tr("Sum of the daily numbers over the chosen number of days.",
                "Somme des chiffres quotidiens sur le nombre de jours choisi.")],
            [tr("Usual range", "Fourchette habituelle"),
             tr("The lowest and highest value on the same dates in the reference years.",
                "La valeur la plus basse et la plus haute aux mêmes dates dans les années de référence."),
             tr("Same as the number", "Celle de l'indicateur"), f"{first_year}", f"{year - 2}", tr("All", "Tous"),
             tr("Computed by this app.", "Calculée par cette application.")],
        ]
        html_table(pd.DataFrame(rows, columns=[
            tr("Measure", "Mesure"), tr("What it is", "Définition"), tr("Unit", "Unité"), tr("Start", "Début"),
            tr("Last", "Fin"), "Ports", tr("How it is made", "Comment elle est faite"),
        ]))
        st.caption(tr(
            "Frequency: daily. Geography: the 3 places that PortWatch follows in Mauritania. Update: PortWatch adds "
            "new data once a week, usually on Tuesday; the app downloads it again every 6 hours.",
            "Fréquence : quotidienne. Géographie : les 3 sites que PortWatch suit en Mauritanie. Mise à jour : "
            "PortWatch ajoute de nouvelles données une fois par semaine, en général le mardi ; l'application "
            "les télécharge de nouveau toutes les 6 heures.",
        ))

    elif chosen == "availability":
        section(sections["availability"],
                tr("For each port and year: the days with at least one ship, and the port calls.",
                   "Pour chaque port et chaque année : les jours avec au moins un navire, et les escales."))
        seen = r["availability"]
        years = sorted(seen.index.get_level_values("year").unique())
        rows = []
        for port in PORTS.values():
            row = [port_label(port)]
            for y in years:
                if (port, y) in seen.index and seen.loc[(port, y), "port_calls"] > 0:
                    item = seen.loc[(port, y)]
                    active, calls = whole_number(item["active_days"]), whole_number(item["port_calls"])
                    row.append(tr(f"● {active} days", f"● {active} jours")
                               + f"<br><span style='color:#65758B'>{tr(f'{calls} calls', f'{calls} escales')}</span>")
                else:
                    row.append(f"<span style='color:#A6A6A6'>○ {tr('none', 'aucune')}</span>")
            rows.append(row)
        columns = [tr("Port", "Port")] + [
            str(y) if y != year else tr(f"{y} (to {day_short_month(last_date)})", f"{y} (au {day_short_month(last_date)})")
            for y in years
        ]
        html_table(pd.DataFrame(rows, columns=columns), numbers=columns[1:])
        st.caption(tr(
            "● ships seen that year (days with at least one ship). ○ no ship seen. PortWatch has a row for "
            f"every port and every day since {first_year}; a day with no ship counts as 0.",
            "● navires vus cette année-là (jours avec au moins un navire). ○ aucun navire vu. PortWatch a une "
            f"ligne pour chaque port et chaque jour depuis {first_year} ; un jour sans navire compte pour 0.",
        ))

    elif chosen == "sources":
        section(sections["sources"], tr("Where the numbers come from.", "D'où viennent les chiffres."))
        text_cards([
            (tr("IMF PortWatch, Daily Ports Data", "FMI PortWatch, Daily Ports Data"),
             tr("Port calls, imports and exports by port, day and type of ship. IMF and University of Oxford. ",
                "Escales, importations et exportations par port, par jour et par type de navire. FMI et "
                "Université d'Oxford. ")
             + "<a href='https://portwatch.imf.org' target='_blank'>portwatch.imf.org</a>. "
             + tr("Free and public.", "Gratuit et public.")),
            (tr("PortWatch ports database", "Base des ports de PortWatch"),
             tr("The name, country and position of each port. The app uses it for the map.",
                "Le nom, le pays et la position de chaque port. L'application s'en sert pour la carte.")),
            (tr("AIS signals", "Signaux AIS"),
             tr("Ships send their position, speed and draught by radio. Satellites and stations on the coast "
                "collect these signals. PortWatch turns them into port calls and tonnes.",
                "Les navires envoient par radio leur position, leur vitesse et leur tirant d'eau. Des satellites "
                "et des stations côtières recueillent ces signaux. PortWatch en tire des escales et des tonnes.")),
            (tr("The method of PortWatch", "La méthode de PortWatch"),
             tr("Arslanalp, Koepke and Verschuur (2021), ", "Arslanalp, Koepke et Verschuur (2021), ")
             + "<i>Big Data on Vessel Traffic: Nowcasting Trade Flows in Real Time</i>, "
             + tr("IMF Working Paper 21/285.", "document de travail du FMI 21/285.")),
        ])
        st.caption(tr("Cite the source when you use the numbers: IMF PortWatch (portwatch.imf.org).",
                      "Citez la source quand vous utilisez les chiffres : FMI PortWatch (portwatch.imf.org)."))

    elif chosen == "limitations":
        section(sections["limitations"],
                tr("What these numbers cannot tell, and the known problems.",
                   "Ce que ces chiffres ne peuvent pas dire, et les problèmes connus."))
        text_cards([
            (tr("Estimates, not customs data", "Des estimations, pas des données douanières"),
             tr("PortWatch estimates tonnes from ship signals. Customs statistics count the goods themselves, later.",
                "PortWatch estime les tonnes à partir des signaux des navires. Les statistiques douanières "
                "comptent les marchandises elles-mêmes, plus tard.")),
            (tr("Only trade by sea", "Seulement le commerce maritime"),
             tr("Gold (exported mostly by air), trade by road with Senegal and Mali, and fishing are not included.",
                "L'or (exporté surtout par avion), le commerce par la route avec le Sénégal et le Mali, et la "
                "pêche ne sont pas compris.")),
            (tr("Tonnes are not values", "Des tonnes, pas des valeurs"),
             tr("A tonne of iron ore is worth much less than a tonne of goods in containers.",
                "Une tonne de minerai de fer vaut bien moins qu'une tonne de marchandises en conteneurs.")),
            (tr("Numbers jump from week to week", "Des chiffres qui sautent d'une semaine à l'autre"),
             tr("One big ship weighs a lot. That is why the app uses totals over several days and since January.",
                "Un grand navire pèse lourd. C'est pourquoi l'application utilise des totaux sur plusieurs jours "
                "et depuis janvier.")),
            (tr("Tankers at Nouakchott", "Pétroliers à Nouakchott"),
             tr("Very low tanker tonnes since early 2025, while tankers still call: probably a measurement problem.",
                "Tonnes de pétroliers très basses depuis début 2025, alors que les pétroliers font toujours "
                "escale : sans doute un problème de mesure.")),
            (tr("Imports in 2022", "Importations en 2022"),
             tr("Big import peaks at Nouakchott in 2022, maybe goods in transit to Mali. Still to be checked.",
                "De grands pics d'importations à Nouakchott en 2022, peut-être des marchandises en transit "
                "vers le Mali. Reste à vérifier.")),
            (tr("Gas exports", "Exportations de gaz"),
             tr("The offshore terminal shows only a few loadings: most gas exports of the GTA project are missing.",
                "Le terminal en mer ne montre que quelques chargements : la plupart des exportations de gaz du "
                "projet GTA manquent.")),
            (tr("Ore per ship call", "Minerai par escale"),
             tr("Some dry bulk ships at Nouadhibou bring goods in and load nothing, so this is a rough measure.",
                "Certains vraquiers à Nouadhibou apportent des marchandises et ne chargent rien : c'est donc une "
                "mesure approximative.")),
        ])

    else:
        section(sections["datasets"],
                tr("Download the data, or download it again from PortWatch.",
                   "Téléchargez les données, ou téléchargez-les de nouveau depuis PortWatch."))
        stamp = last_date.strftime("%Y-%m-%d")
        downloaded_at = CONTEXT["downloaded_at"]
        rows = whole_number(len(raw))
        if downloaded_at is not None:
            st.caption(tr(
                f"Data downloaded from PortWatch on {short_date(downloaded_at)} at {downloaded_at:%H:%M} UTC. "
                f"{rows} rows, from {long_date(raw['date'].min())} to {long_date(last_date)}.",
                f"Données téléchargées depuis PortWatch le {short_date(downloaded_at)} à {downloaded_at:%H:%M} UTC. "
                f"{rows} lignes, du {long_date(raw['date'].min())} au {long_date(last_date)}.",
            ))
        else:
            st.caption(tr(f"Saved copy of the data: {rows} rows, to {long_date(last_date)}.",
                          f"Copie enregistrée des données : {rows} lignes, au {long_date(last_date)}."))
        with st.container(horizontal=True):
            st.download_button(
                tr("Daily data from PortWatch (CSV)", "Données quotidiennes de PortWatch (CSV)"),
                raw.to_csv(index=False, date_format="%Y-%m-%d"),
                file_name=f"portwatch_mrt_daily_{stamp}.csv", mime="text/csv",
                icon=":material/download:", on_click="ignore",
            )
            st.download_button(
                tr(f"The 8 numbers, last {days} days (CSV)", f"Les 8 indicateurs, {days} derniers jours (CSV)"),
                r["window"].assign(name=[series_name(s) for s in r["window"].index]).to_csv(),
                file_name=f"portwatch_mrt_last_{days}_days_{stamp}.csv", mime="text/csv",
                icon=":material/download:", on_click="ignore",
            )
            if st.button(tr("Download the data again", "Télécharger de nouveau"), icon=":material/refresh:"):
                st.cache_data.clear()
                st.rerun()
        st.caption(tr(
            "The app downloads the PortWatch data by itself every 6 hours. PortWatch is free, but its data service "
            "accepts only a limited number of requests per minute, for all its users together. When it is busy, the "
            "app shows the copy of the data saved with it, says so at the top of the page, and tries again every "
            "15 minutes. From Tuesday to Friday, GitHub saves a new copy (it can wait up to 20 minutes for "
            "PortWatch), so the copy stays recent.",
            "L'application télécharge elle-même les données de PortWatch toutes les 6 heures. PortWatch est gratuit, "
            "mais son service de données n'accepte qu'un nombre limité de demandes par minute, pour tous ses "
            "utilisateurs ensemble. Quand il est saturé, l'application montre la copie des données enregistrée avec "
            "elle, l'indique en haut de la page et réessaie toutes les 15 minutes. Du mardi au vendredi, "
            "GitHub enregistre une nouvelle copie (il peut attendre PortWatch jusqu'à 20 minutes) : la copie reste "
            "récente.",
        ))


# =============================================================================
# Methodology
# =============================================================================

def methodology():
    r = CONTEXT["r"]
    year, first_year = r["year"], r["first_year"]
    reference = f"{first_year}–{year - 2}"
    page_header(tr("Methodology", "Méthodologie"),
                tr("How the numbers are made: from the signals of ships to port calls and tonnes, then the "
                   "calculations of this app.",
                   "Comment les chiffres sont faits : des signaux des navires aux escales et aux tonnes, puis "
                   "les calculs de cette application."))
    sections = {"approach": tr("The approach", "L'approche"),
                "ships": tr("From ship signals to tonnes", "Des signaux aux tonnes"),
                "calculations": tr("Our calculations", "Nos calculs"), "glossary": tr("Glossary", "Glossaire")}
    step = tr("Step", "Étape")
    left, right = st.columns([1, 4], gap="large")
    with left:
        chosen = side_nav(sections, "s", "method")
    with right:
        if chosen == "approach":
            section(tr("Why weekly port figures", "Pourquoi des chiffres portuaires chaque semaine"),
                    tr("The gap this app is meant to close.", "Le manque que cette application veut combler."))
            text_cards([
                (tr("Official trade figures come late", "Les chiffres officiels du commerce arrivent tard"),
                 tr("Customs statistics are published weeks or months after the goods cross the border.",
                    "Les statistiques douanières paraissent des semaines ou des mois après le passage des "
                    "marchandises à la frontière.")),
                (tr("Mauritania's trade goes by sea", "Le commerce de la Mauritanie passe par la mer"),
                 tr("Iron ore leaves by ship from Nouadhibou, and most imports come in by ship at Nouakchott.",
                    "Le minerai de fer part par bateau de Nouadhibou, et la plupart des importations arrivent "
                    "par bateau à Nouakchott.")),
                (tr("Ships are seen every day", "Les navires sont vus chaque jour"),
                 tr("Ships send signals all the time. What happens in the ports can be followed week by week.",
                    "Les navires envoient des signaux en permanence. On peut suivre l'activité des ports semaine "
                    "après semaine.")),
            ])
            section(tr("The idea", "L'idée"),
                    tr("Read trade from the movements of ships, then compare with past years.",
                       "Lire le commerce dans les mouvements des navires, puis comparer avec les années passées."))
            text_box(tr(
                "Every big ship sends its position and its draught (how deep it sits in the water). PortWatch, a "
                "service of the IMF and the University of Oxford, turns these signals into <b>port calls</b> and "
                "<b>tonnes</b> loaded or unloaded, for every port and every day. This app takes the numbers for "
                "Mauritania and asks one question every week: <b>is what we see now usual for this time of the "
                "year?</b>",
                "Chaque grand navire envoie sa position et son tirant d'eau (son enfoncement dans l'eau). PortWatch, "
                "un service du FMI et de l'Université d'Oxford, transforme ces signaux en <b>escales</b> et en "
                "<b>tonnes</b> chargées ou déchargées, pour chaque port et chaque jour. Cette application prend les "
                "chiffres de la Mauritanie et pose une question chaque semaine : <b>ce que l'on voit maintenant "
                "est-il habituel pour cette période de l'année ?</b>",
            ))
            section(tr("The workflow", "Les étapes"), tr("Six steps, every week.", "Six étapes, chaque semaine."))
            text_cards([
                (tr("Ship signals", "Signaux des navires"),
                 tr("Ships send AIS signals with their position, speed and draught.",
                    "Les navires envoient des signaux AIS avec leur position, leur vitesse et leur tirant d'eau.")),
                (tr("Port calls", "Escales"),
                 tr("PortWatch sees when a ship stops in a port area: that is one port call.",
                    "PortWatch voit quand un navire s'arrête dans la zone d'un port : c'est une escale.")),
                (tr("Tonnes", "Tonnes"),
                 tr("The change of draught between arrival and departure, with the size of the ship, gives the "
                    "tonnes unloaded or loaded.",
                    "Le changement de tirant d'eau entre l'arrivée et le départ, avec la taille du navire, donne "
                    "les tonnes déchargées ou chargées.")),
                (tr("Daily table", "Tableau quotidien"),
                 tr("The app downloads the daily numbers of the 3 ports in Mauritania.",
                    "L'application télécharge les chiffres quotidiens des 3 ports de la Mauritanie.")),
                (tr("Comparison", "Comparaison"),
                 tr(f"Totals over the last days and since 1 January are compared with {reference} and with last year.",
                    f"Les totaux des derniers jours et depuis le 1er janvier sont comparés à {reference} et à "
                    "l'an dernier.")),
                (tr("Weekly update", "Mise à jour chaque semaine"),
                 tr("PortWatch adds a week of data, usually on Tuesday. The app reads it again every 6 hours.",
                    "PortWatch ajoute une semaine de données, en général le mardi. L'application les relit toutes "
                    "les 6 heures.")),
            ], step=True, step_word=step)
            section(tr("How this differs from other figures", "En quoi c'est différent des autres chiffres"))
            html_table(pd.DataFrame([
                [tr("Customs statistics", "Statistiques douanières"),
                 tr("Count the goods declared at the border, with their value.",
                    "Comptent les marchandises déclarées à la frontière, avec leur valeur."),
                 tr("Value and weight of each product.", "Valeur et poids de chaque produit."),
                 tr("Weeks or months late.", "Des semaines ou des mois de retard.")],
                [tr("Port reports", "Rapports des ports"),
                 tr("The port authority counts ships and tonnes.", "L'autorité portuaire compte les navires et les tonnes."),
                 tr("Port traffic.", "Le trafic du port."),
                 tr("Published once a year or once a quarter.", "Publiés une fois par an ou par trimestre.")],
                [tr("This app", "Cette application"),
                 tr("Reads port calls and tonnes from ship signals (PortWatch).",
                    "Lit les escales et les tonnes dans les signaux des navires (PortWatch)."),
                 tr("Weight and ships, by type of ship.", "Poids et navires, par type de navire."),
                 tr("Estimates, no values, only trade by sea.",
                    "Des estimations, pas de valeurs, seulement le commerce maritime.")],
            ], columns=[tr("Source", "Source"), tr("What it does", "Ce qu'elle fait"),
                        tr("What it measures", "Ce qu'elle mesure"), tr("Main limit", "Limite principale")]))

        elif chosen == "ships":
            section(sections["ships"],
                    tr("What PortWatch does before the data reaches this app.",
                       "Ce que fait PortWatch avant que les données n'arrivent dans cette application."))
            text_cards([
                (tr("AIS signals", "Signaux AIS"),
                 tr("The Automatic Identification System: big ships must send their name, position, speed and "
                    "draught by radio, many times an hour.",
                    "Le système d'identification automatique : les grands navires doivent envoyer par radio leur "
                    "nom, leur position, leur vitesse et leur tirant d'eau, plusieurs fois par heure.")),
                (tr("Port call", "Escale"),
                 tr("A ship that enters the area of a port and stops there. Each visit counts once, whatever the "
                    "size of the ship.",
                    "Un navire qui entre dans la zone d'un port et s'y arrête. Chaque visite compte une fois, "
                    "quelle que soit la taille du navire.")),
                (tr("Draught and size", "Tirant d'eau et taille"),
                 tr("A loaded ship sits deeper in the water. The change of draught, with the deadweight of the "
                    "ship (how much it can carry), gives the tonnes.",
                    "Un navire chargé s'enfonce plus dans l'eau. Le changement de tirant d'eau, avec le port en "
                    "lourd du navire (ce qu'il peut porter), donne les tonnes.")),
                (tr("Type of ship", "Type de navire"),
                 tr("Dry bulk, container, tanker, general cargo and ro-ro. The type tells what kind of goods the "
                    "ship carries.",
                    "Vraquier, porte-conteneurs, pétrolier, cargo de marchandises diverses et roulier. Le type "
                    "indique le genre de marchandises transportées.")),
            ])
            text_box(tr(
                "The tonnes are <b>estimates</b>. They are good for the big flows that last, like the iron ore of "
                "Nouadhibou or the imports of Nouakchott, and less good for one ship or one day. That is why the "
                "app looks at totals over several days and since 1 January.",
                "Les tonnes sont des <b>estimations</b>. Elles sont fiables pour les grands flux réguliers, comme le "
                "minerai de fer de Nouadhibou ou les importations de Nouakchott, et moins pour un seul navire ou "
                "un seul jour. C'est pourquoi l'application regarde des totaux sur plusieurs jours et depuis le "
                "1er janvier.",
            ))

        elif chosen == "calculations":
            section(sections["calculations"],
                    tr("What the app does with the daily numbers.",
                       "Ce que fait l'application avec les chiffres quotidiens."))
            text_cards([
                (tr("Days with no data", "Jours sans données"),
                 tr("A day with no row counts as 0: no ship was seen.",
                    "Un jour sans ligne compte pour 0 : aucun navire n'a été vu.")),
                (tr("Day of the year", "Jour de l'année"),
                 tr("Each date gets a number from 1 to 365, so that the years can be put on top of each other. "
                    "29 February is left out.",
                    "Chaque date reçoit un numéro de 1 à 365, pour superposer les années. Le 29 février est "
                    "laissé de côté.")),
                (tr("Recent period", "Période récente"),
                 tr("The total of the last 7, 14, 28, 56 or 91 days. 28 days is the default.",
                    "Le total des 7, 14, 28, 56 ou 91 derniers jours. 28 jours par défaut.")),
                (tr("Usual range", "Fourchette habituelle"),
                 tr(f"The lowest and highest total on the same dates in {reference}. Last year is shown on its own.",
                    f"Le total le plus bas et le plus haut aux mêmes dates en {reference}. L'an dernier est "
                    "montré à part.")),
                (tr("Since 1 January", "Depuis le 1er janvier"),
                 tr("Totals from 1 January to the last date, in every year: a fair comparison.",
                    "Les totaux du 1er janvier à la dernière date, chaque année : une comparaison juste.")),
                (tr("Ore per ship call", "Minerai par escale"),
                 tr("Dry bulk exports of Nouadhibou divided by its dry bulk ship calls.",
                    "Exportations de vrac sec de Nouadhibou divisées par ses escales de vraquiers.")),
            ], step=True, step_word=step)

        else:
            section(sections["glossary"])
            html_table(pd.DataFrame([
                ["AIS", tr("Automatic Identification System: the radio signals that ships send.",
                           "Système d'identification automatique : les signaux radio que les navires envoient.")],
                [tr("Port call", "Escale"), tr("One visit of one ship to a port.", "Une visite d'un navire dans un port.")],
                [tr("Draught", "Tirant d'eau"),
                 tr("How deep a ship sits in the water. A loaded ship sits deeper.",
                    "L'enfoncement d'un navire dans l'eau. Un navire chargé s'enfonce plus.")],
                [tr("Deadweight", "Port en lourd"),
                 tr("How many tonnes a ship can carry.", "Le nombre de tonnes qu'un navire peut porter.")],
                [tr("Dry bulk", "Vrac sec"),
                 tr("Ships that carry loose goods: iron ore, grain, cement.",
                    "Navires qui portent des marchandises en vrac : minerai de fer, céréales, ciment.")],
                [tr("Container", "Conteneurs"),
                 tr("Ships that carry boxes with many kinds of goods.",
                    "Navires qui portent des boîtes avec toutes sortes de produits.")],
                [tr("Tanker", "Pétrolier"),
                 tr("Ships that carry liquids, mostly fuel.", "Navires qui portent des liquides, surtout du carburant.")],
                [tr("General cargo", "Marchandises diverses"),
                 tr("Ships that carry goods in bags, on pallets or in pieces.",
                    "Navires qui portent des marchandises en sacs, sur palettes ou en pièces.")],
                [tr("Ro-ro", "Roulier"),
                 tr("Roll-on roll-off ships: vehicles drive on and off.",
                    "Navires rouliers : les véhicules montent et descendent en roulant.")],
                ["kt, Mt", tr("Thousand tonnes, million tonnes.", "Milliers de tonnes, millions de tonnes.")],
                [tr("Usual range", "Fourchette habituelle"),
                 tr(f"Lowest and highest value on the same dates in {reference}.",
                    f"Valeur la plus basse et la plus haute aux mêmes dates en {reference}.")],
                ["SNIM", tr("Société Nationale Industrielle et Minière, the iron ore company of Mauritania.",
                            "Société Nationale Industrielle et Minière, la société du minerai de fer de la Mauritanie.")],
                ["GTA", tr("Greater Tortue Ahmeyim, the gas project shared by Mauritania and Senegal.",
                           "Grand Tortue Ahmeyim, le projet gazier partagé par la Mauritanie et le Sénégal.")],
            ], columns=[tr("Word", "Mot"), tr("Meaning", "Sens")]))


# =============================================================================
# About
# =============================================================================

def about():
    page_header(tr("About", "À propos"),
                tr("What these pages are and how they are arranged.",
                   "Ce que sont ces pages et comment elles sont organisées."))
    text_box(tr(
        "<b>Mauritania Port Watch</b> follows the trade of Mauritania by sea, week by week, with the data of "
        "IMF PortWatch. It answers three questions: how much iron ore leaves the country, what comes in, and "
        "whether the last weeks are unusual for the time of the year.",
        "<b>Mauritanie Port Watch</b> suit le commerce maritime de la Mauritanie, semaine après semaine, avec les "
        "données de FMI PortWatch. Elle répond à trois questions : combien de minerai de fer quitte le pays, ce "
        "qui entre, et si les dernières semaines sont inhabituelles pour la période de l'année.",
    ))
    section(tr("The pages", "Les pages"))
    html_table(pd.DataFrame([
        [tr("Overview", "Vue d'ensemble"),
         tr("The key numbers, the ports on a map, and the 8 numbers of the last weeks.",
            "Les chiffres clés, les ports sur une carte, et les 8 indicateurs des dernières semaines.")],
        [tr("Iron ore", "Minerai de fer"),
         tr("The exports of Nouadhibou since 1 January, year by year and month by month.",
            "Les exportations de Nouadhibou depuis le 1er janvier, année par année et mois par mois.")],
        [tr("Imports", "Importations"),
         tr("What comes in, by type of ship and by port.", "Ce qui entre, par type de navire et par port.")],
        [tr("Ports", "Ports"),
         tr("One port at a time: its key numbers, its months and its years.",
            "Un port à la fois : ses chiffres clés, ses mois et ses années.")],
        [tr("Early warning", "Alerte précoce"),
         tr("The 8 numbers that we follow, compared with the usual range.",
            "Les 8 indicateurs suivis, comparés à leur fourchette habituelle.")],
        [tr("Data and limitations", "Données et limites"),
         tr("The data catalog, what exists by port and year, the sources, the limits, and the files to download.",
            "Le catalogue des données, ce qui existe par port et par année, les sources, les limites, et les "
            "fichiers à télécharger.")],
        [tr("Methodology", "Méthodologie"),
         tr("How PortWatch makes the numbers, and the calculations of the app.",
            "Comment PortWatch fait les chiffres, et les calculs de l'application.")],
    ], columns=[tr("Page", "Page"), tr("What you find there", "Ce que vous y trouvez")]), plain=True)
    section(tr("Languages and colours", "Langues et couleurs"))
    text_box(tr(
        "The button <b>EN / FR</b> at the top right shows the whole site in English or in French. The choice "
        "stays when you change page, and it is kept in the web address, so a link that you share opens in the "
        "same language. The colours are those of ANSADE, the national statistics agency of Mauritania. This app "
        "is not an ANSADE product, and its numbers are not official statistics.",
        "Le bouton <b>EN / FR</b> en haut à droite affiche tout le site en anglais ou en français. Le choix reste "
        "quand vous changez de page, et il est gardé dans l'adresse web : un lien que vous partagez s'ouvre dans "
        "la même langue. Les couleurs sont celles de l'ANSADE, l'agence nationale de la statistique de la "
        "Mauritanie. Cette application n'est pas un produit de l'ANSADE, et ses chiffres ne sont pas des "
        "statistiques officielles.",
    ))
    section(tr("Updates", "Mises à jour"))
    text_box(tr(
        "PortWatch adds a week of data once a week, usually on Tuesday. The app downloads the data again every "
        "6 hours, so the pages are up to date without any work. The app is made with Python: Streamlit for the "
        "pages, pandas for the tables and Plotly for the charts.",
        "PortWatch ajoute une semaine de données une fois par semaine, en général le mardi. L'application "
        "télécharge de nouveau les données toutes les 6 heures : les pages restent à jour sans travail. "
        "L'application est faite en Python : Streamlit pour les pages, pandas pour les tableaux et Plotly "
        "pour les graphiques.",
    ))
