"""
All the charts of the app, made with plotly.

Each function takes `r`, the dictionary of tables made by portwatch_data.compute(),
and gives back one chart. The texts are in the language of the visitor (see portwatch_i18n.py).
The colours are those of ANSADE, the national statistics agency of Mauritania.
"""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import plotly.io as pio
from plotly.subplots import make_subplots

from portwatch_data import (
    MEASURES,
    PORT_POSITIONS,
    PORT_SLUGS,
    SERIES,
    SHIP_TYPES,
    TYPE_SUFFIXES,
    decimal,
    percent,
    port_label,
    series_name,
    show_value,
    tonnes,
    type_name,
    whole_number,
)
from portwatch_i18n import day_month, day_short_month, month_name, short_date, short_months, tr

# =============================================================================
# Colours and style
# =============================================================================

# The colours of ANSADE: green, yellow, red and grey. The yellow is one step darker than the ANSADE
# yellow (#FFBF00), so that a thin line can be seen on white. These colours stay easy to tell apart,
# also for colour-blind readers. The blue is the one of the ANSADE website, for a fourth type of ship.
GREEN, YELLOW, RED, BLUE, GREY = "#096D09", "#E3A400", "#E3260D", "#3C83F6", "#A6A6A6"
COLORS = {
    "this_year": GREEN,
    "last_year": YELLOW,
    "older_years": GREY,
    "range": "rgba(166, 166, 166, 0.30)",  # light grey band
}
TYPE_COLORS = [GREEN, YELLOW, RED, BLUE, GREY]  # dry bulk, container, tanker, general cargo, ro-ro
PORT_COLORS = {"Nouadhibou": GREEN, "Nouakchott": YELLOW, "Offshore Oil Terminal 1": RED}
WHITE_TEXT = {GREEN, RED, BLUE}  # colours dark enough for a white text on them
INK, INK_SOFT, GRID, AXIS = "#020817", "#65758B", "#E1E7EF", "#CBD5E1"

pio.templates["portwatch"] = go.layout.Template(layout=dict(
    font=dict(family="'Source Sans Pro', 'Source Sans 3', system-ui, Arial, sans-serif", size=13, color=INK),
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

REFERENCE_YEAR = 2001  # a year without 29 February, only used to place the days on the x axis
MEASURE_NAMES = {"port_calls": ("Port calls", "Escales"), "imports": ("Imports", "Importations"),
                 "exports": ("Exports", "Exportations")}


def measure_name(measure):
    return tr(*MEASURE_NAMES[measure])


def chart_title(title, subtitle):
    """A bold title with a smaller grey line under it."""
    return f"<b>{title}</b><br><span style='font-size:13px;color:{INK_SOFT}'>{subtitle}</span>"


def axis_date(day):
    """Day of the year (1 to 365) -> a date in the reference year, for the x axis."""
    return pd.Timestamp(f"{REFERENCE_YEAR}-01-01") + pd.to_timedelta(np.asarray(day) - 1, unit="D")


def round_bar_tops(fig):
    try:
        fig.update_layout(barcornerradius=4)  # rounded bar ends (needs plotly 5.19 or newer)
    except ValueError:
        pass
    return fig


def year_color(year, this_year):
    if year == this_year:
        return COLORS["this_year"]
    if year == this_year - 1:
        return COLORS["last_year"]
    return COLORS["older_years"]


def unit_of(key):
    """Port calls are a number; the other series are shown in thousand tonnes."""
    return (1, "") if key == "port_calls" else (1e3, " kt")


def measure_value(measure, value):
    """Port calls are a number of ships; imports and exports are tonnes."""
    return whole_number(value) if measure == "port_calls" else tonnes(value)


def kt_text():
    return tr("thousand tonnes (kt)", "milliers de tonnes (kt)")


def range_name(r):
    return tr(f"Usual range {r['first_year']}–{r['year'] - 2}", f"Fourchette habituelle {r['first_year']}–{r['year'] - 2}")


# =============================================================================
# Iron ore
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
            name, group = str(y), "this"
        elif y == year - 1:
            name, group = str(y), "last"
        else:
            name, group = f"{older[0]}–{older[-1]}", "older"
        fig.add_trace(go.Scatter(
            x=part["axis_date"], y=part["total"] / 1e6, mode="lines", name=name,
            legendgroup=group, showlegend=bool(group != "older" or y == older[0]),
            line=dict(color=year_color(y, year), width=2.5 if y == year else 2),
            hovertemplate=f"{y}: %{{y:.2f}} Mt<extra></extra>",
        ))

    # A dot and a label at the end of this year's line and of last year's line.
    end_now = cumul[cumul["year"] == year].iloc[-1]
    end_last = cumul[cumul["year"] == year - 1].iloc[-1]
    fig.add_trace(go.Scatter(
        x=[end_now["axis_date"]], y=[end_now["total"] / 1e6], mode="markers", showlegend=False,
        hoverinfo="skip", marker=dict(size=10, color=COLORS["this_year"], line=dict(color="white", width=2)),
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
            tr("Iron ore exports: total since 1 January, year by year",
               "Exportations de minerai de fer : total depuis le 1er janvier, année par année"),
            tr(f"Dry bulk loaded at Nouadhibou, in million tonnes (Mt). Data to {short_date(last_date)}.",
               f"Vrac sec chargé à Nouadhibou, en millions de tonnes (Mt). Données au {short_date(last_date)}."),
        ),
        height=500,
        legend=dict(traceorder="reversed"),
    )
    fig.update_xaxes(
        tickformat="%b", dtick="M1", hoverformat="%-d %b",
        range=[f"{REFERENCE_YEAR}-01-01", f"{REFERENCE_YEAR}-12-31"],
    )
    fig.update_yaxes(ticksuffix=" Mt", rangemode="tozero")
    return fig


def ore_years_chart(r):
    """One bar per year: iron ore exported from 1 January to the same date."""
    table, year, last_date = r["ore_by_year"], r["year"], r["last_date"]
    years = [int(y) for y in table.index]
    values = table["year_to_date"] / 1e6
    fig = go.Figure(go.Bar(
        x=[str(y) for y in years], y=values,
        marker=dict(color=[year_color(y, year) for y in years]),
        text=[decimal(v, 2) for v in values], textposition="outside", textfont=dict(color=INK), cliponaxis=False,
        customdata=np.column_stack([table["year_to_date"].map(tonnes), table["change_pct"].map(percent)]),
        hovertemplate=tr("%{x}: %{customdata[0]} (%{customdata[1]} on a year)<extra></extra>",
                         "%{x} : %{customdata[0]} (%{customdata[1]} sur un an)<extra></extra>"),
    ))
    fig.update_layout(
        title=chart_title(
            tr("The same dates, every year", "Les mêmes dates, chaque année"),
            tr(f"Iron ore exported from 1 January to {day_month(last_date)}, in million tonnes (Mt).",
               f"Minerai de fer exporté du 1er janvier au {day_month(last_date)}, en millions de tonnes (Mt)."),
        ),
        height=420, margin=dict(t=90), showlegend=False, hovermode="closest", bargap=0.3,
    )
    fig.update_xaxes(type="category")
    fig.update_yaxes(ticksuffix=" Mt", range=[0, values.max() * 1.15])
    return round_bar_tops(fig)


def ore_months_chart(r):
    """Bars for this year and last year, month by month, with the usual level as a grey mark."""
    months, year, last_date = r["ore_monthly"], r["year"], r["last_date"]
    names = [short_months()[m - 1] for m in months.index]
    partial = None if last_date.is_month_end else last_date.month  # this month is not finished
    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=names, y=months["last_year"] / 1e3, name=str(year - 1), marker=dict(color=COLORS["last_year"]),
        hovertemplate=f"{year - 1}: %{{y:,.0f}} kt<extra></extra>",
    ))
    fig.add_trace(go.Bar(
        x=names, y=months["this_year"] / 1e3, name=str(year),
        marker=dict(
            color=COLORS["this_year"],
            pattern=dict(shape=["/" if m == partial else "" for m in months.index], fgcolor="white", size=7),
        ),
        customdata=[tr(f" (to {day_short_month(last_date)})", f" (au {day_short_month(last_date)})")
                    if m == partial else "" for m in months.index],
        hovertemplate=f"{year}: %{{y:,.0f}} kt%{{customdata}}<extra></extra>",
    ))
    fig.add_trace(go.Scatter(
        x=names, y=months["average"] / 1e3, mode="markers",
        name=tr(f"Average {r['first_year']}–{year - 2}", f"Moyenne {r['first_year']}–{year - 2}"),
        marker=dict(symbol="line-ew", size=30, line=dict(width=3, color=INK_SOFT)),
        hovertemplate=tr("Average: %{y:,.0f} kt<extra></extra>", "Moyenne : %{y:,.0f} kt<extra></extra>"),
    ))
    fig.update_layout(
        title=chart_title(
            tr("Month by month", "Mois par mois"),
            tr(f"Iron ore exported, in {kt_text()}. Striped: month not finished.",
               f"Minerai de fer exporté, en {kt_text()}. Hachuré : mois pas encore fini."),
        ),
        height=420, margin=dict(t=90), barmode="group", bargap=0.28, bargroupgap=0.08,
    )
    fig.update_yaxes(ticksuffix=" kt", tickformat=",.0f", rangemode="tozero")
    return round_bar_tops(fig)


# =============================================================================
# Early warning
# =============================================================================

def recent_chart(r):
    """One row per number: the usual range (grey bar), last year (yellow) and this year (green).

    All rows use the same scale: percent of the average of the reference years for the same days.
    """
    window, year, first_year, days = r["window"], r["year"], r["first_year"], r["window_days"]
    keys = list(SERIES)[::-1]  # plotly draws the first row at the bottom
    average = window.loc[keys, "mean"].astype(float).replace(0, np.nan)

    def pct(column):
        return window.loc[keys, column].astype(float) / average * 100

    low, high, now, last = pct("min"), pct("max"), pct("this_year"), pct("last_year")
    labels = []
    for key in keys:
        name = series_name(key)
        status = window.loc[key, "status"]
        labels.append(f"<b>{status[0]} {name}</b>" if status[0] in "▲▼" else name)

    of_average, pct = tr("of average", "de la moyenne"), tr("%", " %")
    fig = go.Figure()
    fig.add_trace(go.Bar(
        y=labels, x=high - low, base=low, orientation="h", width=0.42,
        marker=dict(color=COLORS["range"]), name=range_name(r),
        customdata=[tr(f"{show_value(k, window.loc[k, 'min'])} to {show_value(k, window.loc[k, 'max'])}",
                       f"de {show_value(k, window.loc[k, 'min'])} à {show_value(k, window.loc[k, 'max'])}")
                    for k in keys],
        hovertemplate=tr("Usual range: %{customdata}<extra></extra>",
                         "Fourchette habituelle : %{customdata}<extra></extra>"),
    ))
    fig.add_trace(go.Scatter(
        y=labels, x=last, mode="markers", name=tr(f"{year - 1}, same days", f"{year - 1}, mêmes jours"),
        marker=dict(size=11, color=COLORS["last_year"], line=dict(color="white", width=1.5)),
        customdata=[show_value(k, window.loc[k, "last_year"]) for k in keys],
        hovertemplate=f"{year - 1}: %{{customdata}} (%{{x:.0f}}{pct} {of_average})<extra></extra>",
    ))
    fig.add_trace(go.Scatter(
        y=labels, x=now, mode="markers+text",
        name=tr(f"{year}, last {days} days", f"{year}, {days} derniers jours"),
        marker=dict(size=15, color=COLORS["this_year"], line=dict(color="white", width=2)),
        text=[show_value(k, window.loc[k, "this_year"]) for k in keys],
        textposition="top center", textfont=dict(size=12, color=INK),
        hovertemplate=f"{year}: %{{text}} (%{{x:.0f}}{pct} {of_average})<extra></extra>",
    ))
    fig.add_vline(x=100, line=dict(color=INK_SOFT, width=1, dash="dot"))
    fig.add_annotation(
        x=100, y=1, yref="paper", yanchor="bottom", text=tr("Average", "Moyenne"), showarrow=False,
        font=dict(color=INK_SOFT, size=12),
    )
    biggest = np.nanmax([high.max(), now.max(), last.max()])
    fig.update_layout(
        title=chart_title(
            tr(f"The {days} days to {short_date(r['last_date'])}, compared with past years",
               f"Les {days} jours au {short_date(r['last_date'])}, comparés aux années passées"),
            tr(f"Grey bar: lowest to highest of {first_year}–{year - 2} on the same days. ▲ ▼: outside the usual range.",
               f"Barre grise : du plus bas au plus haut de {first_year}–{year - 2} aux mêmes jours. "
               "▲ ▼ : hors de la fourchette habituelle."),
        ),
        height=640, margin=dict(t=120, l=20), hovermode="y unified",
        legend=dict(traceorder="reversed", y=1.04),
    )
    fig.update_xaxes(
        range=[-6, biggest * 1.08], ticksuffix=tr("%", " %"), tick0=0, showgrid=True, gridcolor=GRID,
        title=dict(text=tr(f"Percent of the {first_year}–{year - 2} average for the same days",
                           f"En pourcentage de la moyenne {first_year}–{year - 2} pour les mêmes jours"),
                   font=dict(color=INK_SOFT, size=12)),
    )
    fig.update_yaxes(showgrid=False, ticks="", automargin=True, tickfont=dict(color=INK, size=13))
    return round_bar_tops(fig)


def _range_traces(fig, part, x, scale, unit, name, showlegend, **where):
    """The grey band of the usual range: the highest line, then the lowest, filled between the two."""
    fig.add_trace(go.Scatter(
        x=x, y=part["max"] / scale, mode="lines", line=dict(width=0),
        hoverinfo="skip", showlegend=False, legendgroup="range",
    ), **where)
    fig.add_trace(go.Scatter(
        x=x, y=part["min"] / scale, mode="lines", line=dict(width=0),
        fill="tonexty", fillcolor=COLORS["range"], name=name, legendgroup="range", showlegend=showlegend,
        customdata=(part["max"] / scale).values,
        hovertemplate=tr(f"Range: %{{y:,.0f}} to %{{customdata:,.0f}}{unit}<extra></extra>",
                         f"Fourchette : %{{y:,.0f}} à %{{customdata:,.0f}}{unit}<extra></extra>"),
    ), **where)


def norms_chart(r):
    """8 small charts: the total of the recent period before each date, with the usual range."""
    norms, year, window_days = r["norms"], r["year"], r["window_days"]
    week_days = [d for d in range(1, 366) if (r["last_day"] - d) % 7 == 0]  # one point per week
    fig = make_subplots(
        rows=4, cols=2, vertical_spacing=0.085, horizontal_spacing=0.09,
        subplot_titles=[series_name(k) + (tr(" (number)", " (nombre)") if k == "port_calls" else " (kt)")
                        for k in SERIES],
    )
    for i, key in enumerate(SERIES):
        row, col = i // 2 + 1, i % 2 + 1
        first = i == 0  # show the legend only once
        scale, unit = unit_of(key)
        part = norms[(norms["series"] == key) & norms["day"].isin(week_days)].sort_values("day")
        x = axis_date(part["day"])
        _range_traces(fig, part, x, scale, unit,
                      tr(f"Range {r['first_year']}–{year - 2}", f"Fourchette {r['first_year']}–{year - 2}"),
                      first, row=row, col=col)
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
            tr(f"Total of the {window_days} days before each date",
               f"Total des {window_days} jours avant chaque date"),
            tr(f"One point per week. In {kt_text()}, or in number for port calls.",
               f"Un point par semaine. En {kt_text()}, ou en nombre pour les escales."),
        ),
        height=1100,
        margin=dict(t=135),
        legend=dict(y=1.035, traceorder="reversed"),
    )
    return fig


def norms_detail_chart(r, key):
    """One number through the year, in a big chart: this year, last year, average and usual range."""
    norms, year, first_year, days = r["norms"], r["year"], r["first_year"], r["window_days"]
    scale, unit = unit_of(key)
    week_days = [d for d in range(1, 366) if (r["last_day"] - d) % 7 == 0]  # one point per week
    part = norms[(norms["series"] == key) & norms["day"].isin(week_days)].sort_values("day")
    x = axis_date(part["day"])
    fig = go.Figure()
    _range_traces(fig, part, x, scale, unit, range_name(r), True)
    fig.add_trace(go.Scatter(
        x=x, y=part["mean"] / scale, mode="lines",
        name=tr(f"Average {first_year}–{year - 2}", f"Moyenne {first_year}–{year - 2}"),
        line=dict(color=INK_SOFT, width=1.5, dash="dot"),
        hovertemplate=tr(f"Average: %{{y:,.0f}}{unit}<extra></extra>", f"Moyenne : %{{y:,.0f}}{unit}<extra></extra>"),
    ))
    fig.add_trace(go.Scatter(
        x=x, y=part["last_year"] / scale, mode="lines", name=str(year - 1),
        line=dict(color=COLORS["last_year"], width=2),
        hovertemplate=f"{year - 1}: %{{y:,.0f}}{unit}<extra></extra>",
    ))
    now = part.dropna(subset=["this_year"])
    fig.add_trace(go.Scatter(
        x=axis_date(now["day"]), y=now["this_year"] / scale, mode="lines", name=str(year),
        line=dict(color=COLORS["this_year"], width=2.5),
        hovertemplate=f"{year}: %{{y:,.0f}}{unit}<extra></extra>",
    ))
    end = now.iloc[-1]
    end_x = axis_date([end["day"]])[0]
    fig.add_trace(go.Scatter(
        x=[end_x], y=[end["this_year"] / scale], mode="markers", showlegend=False, hoverinfo="skip",
        marker=dict(size=10, color=COLORS["this_year"], line=dict(color="white", width=2)),
    ))
    fig.add_annotation(
        x=end_x, y=end["this_year"] / scale, text=f"<b>{show_value(key, end['this_year'])}</b>",
        showarrow=False, xanchor="right", xshift=-8, yshift=14, font=dict(color=INK),
        bgcolor="rgba(255,255,255,0.85)",
    )
    what = tr("number of port calls", "nombre d'escales") if key == "port_calls" else kt_text()
    fig.update_layout(
        title=chart_title(series_name(key),
                          tr(f"Total of the {days} days before each date, in {what}. One point per week.",
                             f"Total des {days} jours avant chaque date, en {what}. Un point par semaine.")),
        height=480, legend=dict(traceorder="reversed"),
    )
    fig.update_xaxes(
        tickformat="%b", dtick="M1", hoverformat="%-d %b",
        range=[f"{REFERENCE_YEAR}-01-01", f"{REFERENCE_YEAR}-12-31"],
    )
    fig.update_yaxes(ticksuffix=unit, tickformat=",.0f", rangemode="tozero")
    return fig


# =============================================================================
# Imports
# =============================================================================

def imports_chart(r, by_port=False, share=False):
    """Stacked bars: imports month by month, by type of ship or by port, in tonnes or in percent."""
    if by_port:
        table = (
            r["ports_monthly"].pivot(index="month", columns="port", values="imports")
            .reindex(r["monthly"].index).fillna(0)
        )
        table = table[table.sum().sort_values(ascending=False).index]  # biggest port first
        names = {port: port_label(port) for port in table.columns}
        colors = [PORT_COLORS.get(port, COLORS["older_years"]) for port in table.columns]
    else:
        table = r["monthly"][list(SHIP_TYPES)]
        names, colors = {key: type_name(key) for key in SHIP_TYPES}, TYPE_COLORS
    total = table.sum(axis=1)
    share_of_total = table.div(total.replace(0, np.nan), axis=0) * 100

    fig = go.Figure()
    for (key, label), color in zip(names.items(), colors):
        fig.add_trace(go.Bar(
            x=table.index, y=share_of_total[key] if share else table[key] / 1e3, name=label,
            marker=dict(color=color, line=dict(color="white", width=1)),  # thin white gap between colours
            customdata=np.column_stack([table[key].map(tonnes), share_of_total[key].round(0)]),
            hovertemplate=f"{label}: %{{customdata[0]}} (%{{customdata[1]:.0f}}{tr('%', ' %')})<extra></extra>",
        ))
    if not share:
        # An invisible point on top of each bar, to show the monthly total in the tooltip.
        fig.add_trace(go.Scatter(
            x=table.index, y=total / 1e3, mode="markers", marker=dict(opacity=0), showlegend=False,
            customdata=total.map(tonnes), hovertemplate=tr("Total: %{customdata}", "Total : %{customdata}") + "<extra></extra>",
        ))
    group = tr("port", "port") if by_port else tr("type of ship", "type de navire")
    unit = (tr("share of the monthly total", "part du total du mois") if share
            else tr("in thousand tonnes (kt)", "en milliers de tonnes (kt)"))
    fig.update_layout(
        barmode="stack", bargap=0.25, height=500, legend=dict(traceorder="normal"),
        title=chart_title(
            tr(f"Imports by {group}, month by month", f"Importations par {group}, mois par mois"),
            tr(f"All ports, {unit}, last {len(table)} full months.",
               f"Tous les ports, {unit}, {len(table)} derniers mois complets."),
        ),
    )
    fig.update_xaxes(
        dtick="M3", tickformat="%b<br>%Y", hoverformat="%B %Y",
        range=[table.index[0] - pd.DateOffset(days=16), table.index[-1] + pd.DateOffset(days=16)],
    )
    if share:
        fig.update_yaxes(ticksuffix=tr("%", " %"), range=[0, 100.5])
    else:
        fig.update_yaxes(ticksuffix=" kt", tickformat=",.0f")
    return round_bar_tops(fig)


def imports_ytd_chart(r):
    """Imports since 1 January by type of ship: this year (green) and last year (yellow)."""
    table, year, last_date = r["imports_ytd"].sort_values("this_year"), r["year"], r["last_date"]
    labels = [
        f"{type_name(key)} <span style='color:{INK_SOFT}'>{percent(change)}</span>"
        for key, change in zip(table.index, table["change_pct"])
    ]
    fig = go.Figure()
    for column, name, color in [
        ("last_year", str(year - 1), COLORS["last_year"]),
        ("this_year", str(year), COLORS["this_year"]),
    ]:
        fig.add_trace(go.Bar(
            y=labels, x=table[column] / 1e3, name=name, orientation="h", marker=dict(color=color),
            text=table[column].map(tonnes), textposition="outside", cliponaxis=False,
            textfont=dict(color=INK_SOFT, size=12),
            hovertemplate=f"{name}: %{{text}}<extra></extra>",
        ))
    biggest = table[["this_year", "last_year"]].max().max() / 1e3
    fig.update_layout(
        title=chart_title(
            tr("Imports since 1 January, by type of ship", "Importations depuis le 1er janvier, par type de navire"),
            tr(f"All ports, 1 January to {day_month(last_date)}, in {kt_text()}. Next to each name: the change on a year.",
               f"Tous les ports, du 1er janvier au {day_month(last_date)}, en {kt_text()}. "
               "À côté de chaque nom : l'évolution sur un an."),
        ),
        height=430, margin=dict(t=95, l=20), barmode="group", bargap=0.3, bargroupgap=0.06,
        hovermode="y unified", legend=dict(traceorder="reversed"),
    )
    fig.update_xaxes(ticksuffix=" kt", tickformat=",.0f", range=[0, biggest * 1.18], showgrid=True, gridcolor=GRID)
    fig.update_yaxes(showgrid=False, ticks="", automargin=True, tickfont=dict(color=INK, size=13))
    return round_bar_tops(fig)


# =============================================================================
# Ports
# =============================================================================

def ports_map(r, measure="trade"):
    """A map of the coast with one circle per port. The size of the circle shows the chosen measure."""
    ports = r["ports"]
    size_of = ports["imports"] + ports["exports"] if measure == "trade" else ports[measure]
    biggest = size_of.max()
    fig = go.Figure()
    for port in ports.index:
        if port not in PORT_POSITIONS:
            continue
        lat, lon = PORT_POSITIONS[port]
        size = 14 + 46 * float(np.sqrt(size_of[port] / biggest)) if biggest else 14
        label = port_label(port)
        fig.add_trace(go.Scattergeo(
            lat=[lat], lon=[lon], mode="markers+text", name=label,
            text=[f"<b>{label}</b>"], textposition="middle right", textfont=dict(color=INK, size=13),
            marker=dict(size=size, color=PORT_COLORS.get(port, COLORS["older_years"]), opacity=0.9,
                        line=dict(color="white", width=2)),
            customdata=[[PORT_SLUGS.get(port, ""), whole_number(ports.loc[port, "port_calls"]),
                         tonnes(ports.loc[port, "imports"]), tonnes(ports.loc[port, "exports"])]],
            hovertemplate=(f"<b>{label}</b><br>{tr('Port calls', 'Escales')}: %{{customdata[1]}}<br>"
                           f"{tr('Imports', 'Importations')}: %{{customdata[2]}}<br>"
                           f"{tr('Exports', 'Exportations')}: %{{customdata[3]}}"
                           f"<br><i>{tr('Click to open the port', 'Cliquez pour ouvrir le port')}</i><extra></extra>"),
        ))
    # Place names, in grey.
    fig.add_trace(go.Scattergeo(
        lat=[19.6, 15.35, 18.6], lon=[-14.3, -15.2, -18.75], mode="text", showlegend=False, hoverinfo="skip",
        text=[tr("MAURITANIA", "MAURITANIE"), tr("SENEGAL", "SÉNÉGAL"),
              tr("<i>Atlantic Ocean</i>", "<i>Océan Atlantique</i>")],
        textfont=dict(color=INK_SOFT, size=12),
    ))
    fig.update_geos(
        projection_type="mercator", lataxis_range=[14.6, 22.2], lonaxis_range=[-19.8, -12.6],
        resolution=50, showframe=False,
        showland=True, landcolor="#F8FAFC", showocean=True, oceancolor="#EAF2FB",
        showcountries=True, countrycolor=AXIS, showcoastlines=True, coastlinecolor=AXIS, showlakes=False,
    )
    what = (tr("imports + exports", "importations + exportations") if measure == "trade"
            else measure_name(measure).lower())
    fig.update_layout(
        title=chart_title(tr("Where the ports are", "Où sont les ports"),
                          tr(f"Circle size: {what} since 1 January.",
                             f"Taille du cercle : {what} depuis le 1er janvier.")),
        height=520, margin=dict(l=0, r=0, t=80, b=0), showlegend=False, hovermode="closest",
    )
    return fig


def ports_share_chart(r):
    """Two bars, imports and exports: the share of each port in the Mauritanian total."""
    ports = r["ports"]
    rows = [tr("Exports", "Exportations"), tr("Imports", "Importations")]
    fig = go.Figure()
    for port in ports.index:
        shares = [ports.loc[port, "exports_share_pct"], ports.loc[port, "imports_share_pct"]]
        values = [tonnes(ports.loc[port, "exports"]), tonnes(ports.loc[port, "imports"])]
        color = PORT_COLORS.get(port, COLORS["older_years"])
        label = port_label(port)
        fig.add_trace(go.Bar(
            y=rows, x=shares, orientation="h", name=label,
            marker=dict(color=color, line=dict(color="white", width=2)),
            text=[f"<b>{s}{tr('%', ' %')}</b>" if s >= 8 else "" for s in shares], textposition="inside",
            insidetextanchor="middle", textfont=dict(color="white" if color in WHITE_TEXT else INK),
            customdata=values, hovertemplate=f"{label}: %{{x}}{tr('%', ' %')} (%{{customdata}})<extra></extra>",
        ))
    fig.update_layout(
        title=chart_title(tr("Share of the Mauritanian total", "Part du total mauritanien"),
                          tr("Since 1 January.", "Depuis le 1er janvier.")),
        barmode="stack", height=250, margin=dict(t=95, l=20, b=20), hovermode="closest",
        legend=dict(y=1.06, traceorder="normal"),
    )
    fig.update_xaxes(visible=False, range=[0, 101])
    fig.update_yaxes(showgrid=False, ticks="", automargin=True, tickfont=dict(color=INK, size=13))
    try:
        fig.update_yaxes(ticklabelstandoff=10)  # a small gap between the names and the bars (plotly 5.21 or newer)
    except ValueError:
        pass
    return fig


def port_months_chart(r, port, measure, year):
    """The months of one year at one port, by type of ship, with the total of the year before."""
    column = MEASURES[measure]
    months = r["port_months"].loc[port]
    this = months[months.index.year == year]
    before = months[months.index.year == year - 1]
    scale, unit = (1, "") if measure == "port_calls" else (1e3, " kt")
    names = short_months()
    x_this = [names[m - 1] for m in this.index.month]
    fig = go.Figure()
    for suffix, color in zip(TYPE_SUFFIXES, TYPE_COLORS):
        values = this[f"{column}_{suffix}"]
        if values.sum() == 0:
            continue  # this type of ship does nothing here: keep the legend short
        label = type_name(suffix)
        fig.add_trace(go.Bar(
            x=x_this, y=values / scale, name=label,
            marker=dict(color=color, line=dict(color="white", width=1)),
            customdata=[measure_value(measure, v) for v in values],
            hovertemplate=f"{label}: %{{customdata}}<extra></extra>",
        ))
    if len(before):
        fig.add_trace(go.Scatter(
            x=[names[m - 1] for m in before.index.month], y=before[column] / scale, mode="markers",
            name=tr(f"{year - 1} total", f"Total {year - 1}"),
            marker=dict(symbol="line-ew", size=26, line=dict(width=2.5, color=INK)),
            customdata=[measure_value(measure, v) for v in before[column]],
            hovertemplate=tr(f"{year - 1} total: %{{customdata}}<extra></extra>",
                             f"Total {year - 1} : %{{customdata}}<extra></extra>"),
        ))
    # An invisible point on top of each bar, to show the total of the month in the tooltip.
    fig.add_trace(go.Scatter(
        x=x_this, y=this[column] / scale, mode="markers", marker=dict(opacity=0), showlegend=False,
        customdata=[measure_value(measure, v) for v in this[column]],
        hovertemplate=tr(f"<b>{year} total: %{{customdata}}</b><extra></extra>",
                         f"<b>Total {year} : %{{customdata}}</b><extra></extra>"),
    ))
    last_date = r["last_date"]
    unfinished = ""
    if year == last_date.year and not last_date.is_month_end:
        month = month_name(last_date.month).capitalize()
        unfinished = tr(f" {month} {year}: to {day_month(last_date)}.",
                        f" {month} {year} : au {day_month(last_date)}.")
    what = tr("number of ship visits", "nombre de visites de navires") if measure == "port_calls" else kt_text()
    fig.update_layout(
        title=chart_title(
            tr(f"{measure_name(measure)} at {port_label(port)} in {year}, month by month",
               f"{measure_name(measure)} à {port_label(port)} en {year}, mois par mois"),
            tr(f"By type of ship, in {what}. Black dash: the total of {year - 1}.{unfinished}",
               f"Par type de navire, en {what}. Tiret noir : le total de {year - 1}.{unfinished}"),
        ),
        barmode="stack", bargap=0.3, height=460, legend=dict(traceorder="normal"),
    )
    fig.update_xaxes(type="category", categoryorder="array", categoryarray=names)
    fig.update_yaxes(ticksuffix=unit, tickformat=",.0f", rangemode="tozero")
    return round_bar_tops(fig)


def port_years_chart(r, port, measure, year):
    """One bar per year at one port: from 1 January to the same date. A dash: the full year."""
    column = MEASURES[measure]
    to_date = r["port_years_to_date"].loc[port, column]
    full = r["port_years"].loc[port, column].reindex(to_date.index)
    full[r["year"]] = np.nan  # this year is not finished
    biggest = np.nanmax([to_date.max(), full.max()])
    if measure == "port_calls":
        scale, unit, ticks = 1, "", ",.0f"
    elif biggest >= 2e6:
        scale, unit, ticks = 1e6, " Mt", ".1f"
    else:
        scale, unit, ticks = 1e3, " kt", ",.0f"
    years = [int(y) for y in to_date.index]
    last_date = r["last_date"]
    to_day = tr(f"1 Jan to {day_short_month(last_date)}", f"1er janv. au {day_short_month(last_date)}")
    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=[str(y) for y in years], y=to_date / scale, name=to_day,
        marker=dict(color=[COLORS["this_year"] if y == year else COLORS["older_years"] for y in years]),
        # The value inside the top of each bar, so that it does not cover the dash of the full year.
        text=[measure_value(measure, v) for v in to_date], textposition="inside", insidetextanchor="end",
        textangle=0, textfont=dict(color=["white" if y == year else INK for y in years], size=12),
        constraintext="none",
        hovertemplate=f"%{{x}}, {to_day}: %{{text}}<extra></extra>",
    ))
    fig.add_trace(go.Scatter(
        x=[str(y) for y in years], y=full / scale, mode="markers", name=tr("Full year", "Année complète"),
        marker=dict(symbol="line-ew", size=30, line=dict(width=2.5, color=INK_SOFT)),
        customdata=[measure_value(measure, v) for v in full],
        hovertemplate=tr("%{x}, full year: %{customdata}<extra></extra>",
                         "%{x}, année complète : %{customdata}<extra></extra>"),
    ))
    fig.update_layout(
        title=chart_title(
            tr(f"{measure_name(measure)} at {port_label(port)}, year by year",
               f"{measure_name(measure)} à {port_label(port)}, année par année"),
            tr(f"Bars: 1 January to {day_month(last_date)} of each year (green: {year}). Grey dash: full year.",
               f"Barres : du 1er janvier au {day_month(last_date)} de chaque année (vert : {year}). "
               "Tiret gris : année complète."),
        ),
        height=420, bargap=0.3, hovermode="closest",
    )
    fig.update_xaxes(type="category")
    fig.update_yaxes(ticksuffix=unit, tickformat=ticks, range=[0, (biggest / scale or 1) * 1.1])
    return round_bar_tops(fig)
