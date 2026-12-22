"""
All the charts of the app, made with plotly.

Each function takes `r`, the dictionary of tables made by portwatch_data.compute(),
and gives back one chart.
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
    percent,
    short_date,
    show_value,
    tonnes,
    whole_number,
)

# =============================================================================
# Colors and style
# =============================================================================

# The same colors in the whole app. They are easy to tell apart, also for color-blind readers.
COLORS = {
    "this_year": "#257de0",                # blue
    "last_year": "#f47230",                # orange
    "older_years": "#b3b3b3",              # grey
    "range": "rgba(150, 150, 150, 0.28)",  # light grey band
}
TYPE_COLORS = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac"]
PORT_COLORS = {"Nouadhibou": "#257de0", "Nouakchott": "#f47230", "Offshore Oil Terminal 1": "#00b894"}
INK, INK_SOFT, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"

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
MONTH_NAMES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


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


MEASURE_NAMES = {"port_calls": "Port calls", "imports": "Imports", "exports": "Exports"}


def measure_value(measure, value):
    """Port calls are a number of ships; imports and exports are tonnes."""
    return whole_number(value) if measure == "port_calls" else tonnes(value)


def unit_of(key):
    """Port calls are a number; the other series are shown in thousand tonnes."""
    return (1, "") if key == "port_calls" else (1e3, " kt")


# =============================================================================
# Tab "Iron ore"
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
            "Iron ore exports: total since 1 January, year by year",
            f"Dry bulk loaded at Nouadhibou, in million tonnes (Mt). Data to {short_date(last_date)}.",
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
        text=[f"{v:.2f}" for v in values], textposition="outside", textfont=dict(color=INK), cliponaxis=False,
        customdata=np.column_stack([table["year_to_date"].map(tonnes), table["change_pct"].map(percent)]),
        hovertemplate="%{x}: %{customdata[0]} (%{customdata[1]} on a year)<extra></extra>",
    ))
    fig.update_layout(
        title=chart_title(
            "The same dates, every year",
            f"Iron ore exported from 1 January to {last_date.day} {last_date:%B}, in million tonnes (Mt).",
        ),
        height=420, margin=dict(t=90), showlegend=False, hovermode="closest", bargap=0.3,
    )
    fig.update_xaxes(type="category")
    fig.update_yaxes(ticksuffix=" Mt", range=[0, values.max() * 1.15])
    return round_bar_tops(fig)


def ore_months_chart(r):
    """Bars for this year and last year, month by month, with the usual level as a grey mark."""
    months, year, last_date = r["ore_monthly"], r["year"], r["last_date"]
    names = [MONTH_NAMES[m - 1] for m in months.index]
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
        customdata=[f" (to {last_date.day} {last_date:%b})" if m == partial else "" for m in months.index],
        hovertemplate=f"{year}: %{{y:,.0f}} kt%{{customdata}}<extra></extra>",
    ))
    fig.add_trace(go.Scatter(
        x=names, y=months["average"] / 1e3, mode="markers", name=f"Average {r['first_year']}–{year - 2}",
        marker=dict(symbol="line-ew", size=30, line=dict(width=3, color=INK_SOFT)),
        hovertemplate="Average: %{y:,.0f} kt<extra></extra>",
    ))
    fig.update_layout(
        title=chart_title(
            "Month by month",
            "Iron ore exported, in thousand tonnes (kt). Striped: month not finished.",
        ),
        height=420, margin=dict(t=90), barmode="group", bargap=0.28, bargroupgap=0.08,
    )
    fig.update_yaxes(ticksuffix=" kt", tickformat=",.0f", rangemode="tozero")
    return round_bar_tops(fig)


# =============================================================================
# Tab "Recent period"
# =============================================================================

def recent_chart(r):
    """One row per number: the usual range (grey bar), last year (orange) and this year (blue).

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
        name = SERIES[key].replace(" (number)", "")
        status = window.loc[key, "status"]
        labels.append(f"<b>{status[0]} {name}</b>" if status[0] in "▲▼" else name)

    fig = go.Figure()
    fig.add_trace(go.Bar(
        y=labels, x=high - low, base=low, orientation="h", width=0.42,
        marker=dict(color=COLORS["range"]), name=f"Usual range {first_year}–{year - 2}",
        customdata=[f"{show_value(k, window.loc[k, 'min'])} to {show_value(k, window.loc[k, 'max'])}" for k in keys],
        hovertemplate="Usual range: %{customdata}<extra></extra>",
    ))
    fig.add_trace(go.Scatter(
        y=labels, x=last, mode="markers", name=f"{year - 1}, same days",
        marker=dict(size=11, color=COLORS["last_year"], line=dict(color="white", width=1.5)),
        customdata=[show_value(k, window.loc[k, "last_year"]) for k in keys],
        hovertemplate=f"{year - 1}: %{{customdata}} (%{{x:.0f}}% of average)<extra></extra>",
    ))
    fig.add_trace(go.Scatter(
        y=labels, x=now, mode="markers+text", name=f"{year}, last {days} days",
        marker=dict(size=15, color=COLORS["this_year"], line=dict(color="white", width=2)),
        text=[show_value(k, window.loc[k, "this_year"]) for k in keys],
        textposition="top center", textfont=dict(size=12, color=INK),
        hovertemplate=f"{year}: %{{text}} (%{{x:.0f}}% of average)<extra></extra>",
    ))
    fig.add_vline(x=100, line=dict(color=INK_SOFT, width=1, dash="dot"))
    fig.add_annotation(
        x=100, y=1, yref="paper", yanchor="bottom", text="Average", showarrow=False,
        font=dict(color=INK_SOFT, size=12),
    )
    biggest = np.nanmax([high.max(), now.max(), last.max()])
    fig.update_layout(
        title=chart_title(
            f"The {days} days to {short_date(r['last_date'])}, compared with past years",
            f"Grey bar: lowest to highest of {first_year}–{year - 2} on the same days. "
            "▲ ▼: outside the usual range.",
        ),
        height=640, margin=dict(t=120, l=20), hovermode="y unified",
        legend=dict(traceorder="reversed", y=1.04),
    )
    fig.update_xaxes(
        range=[-6, biggest * 1.08], ticksuffix="%", tick0=0, showgrid=True, gridcolor=GRID,
        title=dict(text=f"Percent of the {first_year}–{year - 2} average for the same days",
                   font=dict(color=INK_SOFT, size=12)),
    )
    fig.update_yaxes(showgrid=False, ticks="", automargin=True, tickfont=dict(color=INK, size=13))
    return round_bar_tops(fig)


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
        scale, unit = unit_of(key)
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
    fig.add_trace(go.Scatter(
        x=x, y=part["max"] / scale, mode="lines", line=dict(width=0), hoverinfo="skip", showlegend=False,
    ))
    fig.add_trace(go.Scatter(
        x=x, y=part["min"] / scale, mode="lines", line=dict(width=0), fill="tonexty",
        fillcolor=COLORS["range"], name=f"Usual range {first_year}–{year - 2}",
        customdata=(part["max"] / scale).values,
        hovertemplate=f"Range: %{{y:,.0f}} to %{{customdata:,.0f}}{unit}<extra></extra>",
    ))
    fig.add_trace(go.Scatter(
        x=x, y=part["mean"] / scale, mode="lines", name=f"Average {first_year}–{year - 2}",
        line=dict(color=INK_SOFT, width=1.5, dash="dot"),
        hovertemplate=f"Average: %{{y:,.0f}}{unit}<extra></extra>",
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
    what = "number of port calls" if key == "port_calls" else "thousand tonnes (kt)"
    fig.update_layout(
        title=chart_title(SERIES[key].replace(" (number)", ""),
                          f"Total of the {days} days before each date, in {what}. One point per week."),
        height=480, legend=dict(traceorder="reversed"),
    )
    fig.update_xaxes(
        tickformat="%b", dtick="M1", hoverformat="%-d %b",
        range=[f"{REFERENCE_YEAR}-01-01", f"{REFERENCE_YEAR}-12-31"],
    )
    fig.update_yaxes(ticksuffix=unit, tickformat=",.0f", rangemode="tozero")
    return fig


# =============================================================================
# Tab "Imports"
# =============================================================================

def imports_chart(r, by_port=False, share=False):
    """Stacked bars: imports month by month, by type of ship or by port, in tonnes or in percent."""
    if by_port:
        table = (
            r["ports_monthly"].pivot(index="month", columns="port", values="imports")
            .reindex(r["monthly"].index).fillna(0)
        )
        table = table[table.sum().sort_values(ascending=False).index]  # biggest port first
        names = {port: port for port in table.columns}
        colors = [PORT_COLORS.get(port, COLORS["older_years"]) for port in table.columns]
    else:
        table = r["monthly"][list(SHIP_TYPES)]
        names, colors = SHIP_TYPES, TYPE_COLORS
    total = table.sum(axis=1)
    share_of_total = table.div(total.replace(0, np.nan), axis=0) * 100

    fig = go.Figure()
    for (key, label), color in zip(names.items(), colors):
        fig.add_trace(go.Bar(
            x=table.index, y=share_of_total[key] if share else table[key] / 1e3, name=label,
            marker=dict(color=color, line=dict(color="white", width=1)),  # thin white gap between colors
            customdata=np.column_stack([table[key].map(tonnes), share_of_total[key].round(0)]),
            hovertemplate=f"{label}: %{{customdata[0]}} (%{{customdata[1]:.0f}}%)<extra></extra>",
        ))
    if not share:
        # An invisible point on top of each bar, to show the monthly total in the tooltip.
        fig.add_trace(go.Scatter(
            x=table.index, y=total / 1e3, mode="markers", marker=dict(opacity=0), showlegend=False,
            customdata=total.map(tonnes), hovertemplate="Total: %{customdata}<extra></extra>",
        ))
    group = "port" if by_port else "type of ship"
    fig.update_layout(
        barmode="stack", bargap=0.25, height=500, legend=dict(traceorder="normal"),
        title=chart_title(
            f"Imports by {group}, month by month",
            f"All ports, {'share of the monthly total' if share else 'in thousand tonnes (kt)'}, "
            f"last {len(table)} full months.",
        ),
    )
    fig.update_xaxes(
        dtick="M3", tickformat="%b<br>%Y", hoverformat="%B %Y",
        range=[table.index[0] - pd.DateOffset(days=16), table.index[-1] + pd.DateOffset(days=16)],
    )
    if share:
        fig.update_yaxes(ticksuffix="%", range=[0, 100.5])
    else:
        fig.update_yaxes(ticksuffix=" kt", tickformat=",.0f")
    return round_bar_tops(fig)


def imports_ytd_chart(r):
    """Imports since 1 January by type of ship: this year (blue) and last year (orange)."""
    table, year, last_date = r["imports_ytd"].sort_values("this_year"), r["year"], r["last_date"]
    labels = [
        f"{SHIP_TYPES[key]} <span style='color:{INK_SOFT}'>{percent(change)}</span>"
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
            "Imports since 1 January, by type of ship",
            f"All ports, 1 January to {last_date.day} {last_date:%B}, in thousand tonnes (kt). "
            "Next to each name: the change on a year.",
        ),
        height=430, margin=dict(t=95, l=20), barmode="group", bargap=0.3, bargroupgap=0.06,
        hovermode="y unified", legend=dict(traceorder="reversed"),
    )
    fig.update_xaxes(ticksuffix=" kt", tickformat=",.0f", range=[0, biggest * 1.18], showgrid=True, gridcolor=GRID)
    fig.update_yaxes(showgrid=False, ticks="", automargin=True, tickfont=dict(color=INK, size=13))
    return round_bar_tops(fig)


# =============================================================================
# Tab "Ports"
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
        fig.add_trace(go.Scattergeo(
            lat=[lat], lon=[lon], mode="markers+text", name=port,
            text=[f"<b>{port}</b>"], textposition="middle right", textfont=dict(color=INK, size=13),
            marker=dict(size=size, color=PORT_COLORS.get(port, COLORS["older_years"]), opacity=0.9,
                        line=dict(color="white", width=2)),
            customdata=[[PORT_SLUGS.get(port, ""), whole_number(ports.loc[port, "port_calls"]),
                         tonnes(ports.loc[port, "imports"]), tonnes(ports.loc[port, "exports"])]],
            hovertemplate=(f"<b>{port}</b><br>Port calls: %{{customdata[1]}}<br>"
                           "Imports: %{customdata[2]}<br>Exports: %{customdata[3]}"
                           "<br><i>Click to open the port</i><extra></extra>"),
        ))
    # Place names, in grey.
    fig.add_trace(go.Scattergeo(
        lat=[19.6, 15.35, 18.6], lon=[-14.3, -15.2, -18.75], mode="text", showlegend=False, hoverinfo="skip",
        text=["MAURITANIA", "SENEGAL", "<i>Atlantic Ocean</i>"],
        textfont=dict(color=INK_SOFT, size=12),
    ))
    fig.update_geos(
        projection_type="mercator", lataxis_range=[14.6, 22.2], lonaxis_range=[-19.8, -12.6],
        resolution=50, showframe=False,
        showland=True, landcolor="#f4f4f2", showocean=True, oceancolor="#eaf2fb",
        showcountries=True, countrycolor=AXIS, showcoastlines=True, coastlinecolor=AXIS, showlakes=False,
    )
    what = "imports + exports" if measure == "trade" else MEASURE_NAMES[measure].lower()
    fig.update_layout(
        title=chart_title("Where the ports are", f"Circle size: {what} since 1 January."),
        height=520, margin=dict(l=0, r=0, t=80, b=0), showlegend=False, hovermode="closest",
    )
    return fig


def ports_share_chart(r):
    """Two bars, imports and exports: the share of each port in the Mauritanian total."""
    ports = r["ports"]
    fig = go.Figure()
    for port in ports.index:
        shares = [ports.loc[port, "exports_share_pct"], ports.loc[port, "imports_share_pct"]]
        values = [tonnes(ports.loc[port, "exports"]), tonnes(ports.loc[port, "imports"])]
        color = PORT_COLORS.get(port, COLORS["older_years"])
        fig.add_trace(go.Bar(
            y=["Exports", "Imports"], x=shares, orientation="h", name=port,
            marker=dict(color=color, line=dict(color="white", width=2)),
            text=[f"<b>{s}%</b>" if s >= 8 else "" for s in shares], textposition="inside",
            insidetextanchor="middle", textfont=dict(color="white" if color == COLORS["this_year"] else INK),
            customdata=values, hovertemplate=f"{port}: %{{x}}% (%{{customdata}})<extra></extra>",
        ))
    fig.update_layout(
        title=chart_title("Share of the Mauritanian total", "Since 1 January."),
        barmode="stack", height=250, margin=dict(t=95, l=20, b=20), hovermode="closest",
        legend=dict(y=1.06, traceorder="normal"),
    )
    fig.update_xaxes(visible=False, range=[0, 101])
    fig.update_yaxes(showgrid=False, ticks="", automargin=True, tickfont=dict(color=INK, size=13))
    return fig


def ports_monthly_chart(r, measure):
    """One line per port, month by month: port calls, imports or exports."""
    titles = {"port_calls": "Port calls", "imports": "Imports", "exports": "Exports"}
    table = (
        r["ports_monthly"].pivot(index="month", columns="port", values=measure)
        .reindex(r["monthly"].index).fillna(0)
    )
    table = table[table.sum().sort_values(ascending=False).index]
    scale, unit = (1, "") if measure == "port_calls" else (1e3, " kt")
    fig = go.Figure()
    for port in table.columns:
        fig.add_trace(go.Scatter(
            x=table.index, y=table[port] / scale, mode="lines", name=port,
            line=dict(color=PORT_COLORS.get(port, COLORS["older_years"]), width=2),
            hovertemplate=f"{port}: %{{y:,.0f}}{unit}<extra></extra>",
        ))
    what = "number of ship visits" if measure == "port_calls" else "thousand tonnes (kt)"
    fig.update_layout(
        title=chart_title(f"{titles[measure]} by port, month by month",
                          f"In {what}, last {len(table)} full months."),
        height=440,
    )
    fig.update_xaxes(dtick="M3", tickformat="%b<br>%Y", hoverformat="%B %Y")
    fig.update_yaxes(ticksuffix=unit, tickformat=",.0f", rangemode="tozero")
    return fig


# =============================================================================
# Page "Ports": one port
# =============================================================================

def port_months_chart(r, port, measure, year):
    """The months of one year at one port, by type of ship, with the total of the year before."""
    column = MEASURES[measure]
    months = r["port_months"].loc[port]
    this = months[months.index.year == year]
    before = months[months.index.year == year - 1]
    scale, unit = (1, "") if measure == "port_calls" else (1e3, " kt")
    x_this = [MONTH_NAMES[m - 1] for m in this.index.month]
    fig = go.Figure()
    for suffix, label, color in zip(TYPE_SUFFIXES, SHIP_TYPES.values(), TYPE_COLORS):
        values = this[f"{column}_{suffix}"]
        if values.sum() == 0:
            continue  # this type of ship does nothing here: keep the legend short
        fig.add_trace(go.Bar(
            x=x_this, y=values / scale, name=label,
            marker=dict(color=color, line=dict(color="white", width=1)),
            customdata=[measure_value(measure, v) for v in values],
            hovertemplate=f"{label}: %{{customdata}}<extra></extra>",
        ))
    if len(before):
        fig.add_trace(go.Scatter(
            x=[MONTH_NAMES[m - 1] for m in before.index.month], y=before[column] / scale, mode="markers",
            name=f"{year - 1} total", marker=dict(symbol="line-ew", size=26, line=dict(width=2.5, color=INK)),
            customdata=[measure_value(measure, v) for v in before[column]],
            hovertemplate=f"{year - 1} total: %{{customdata}}<extra></extra>",
        ))
    # An invisible point on top of each bar, to show the total of the month in the tooltip.
    fig.add_trace(go.Scatter(
        x=x_this, y=this[column] / scale, mode="markers", marker=dict(opacity=0), showlegend=False,
        customdata=[measure_value(measure, v) for v in this[column]],
        hovertemplate=f"<b>{year} total: %{{customdata}}</b><extra></extra>",
    ))
    last_date = r["last_date"]
    unfinished = (f" {last_date:%B} {year}: to {last_date.day} {last_date:%b}."
                  if year == last_date.year and not last_date.is_month_end else "")
    what = "number of ship visits" if measure == "port_calls" else "thousand tonnes (kt)"
    fig.update_layout(
        title=chart_title(
            f"{MEASURE_NAMES[measure]} at {port} in {year}, month by month",
            f"By type of ship, in {what}. Black dash: the total of {year - 1}.{unfinished}",
        ),
        barmode="stack", bargap=0.3, height=460, legend=dict(traceorder="normal"),
    )
    fig.update_xaxes(type="category", categoryorder="array", categoryarray=MONTH_NAMES)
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
    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=[str(y) for y in years], y=to_date / scale, name=f"1 Jan to {last_date.day} {last_date:%b}",
        marker=dict(color=[COLORS["this_year"] if y == year else COLORS["older_years"] for y in years]),
        # The value inside the top of each bar, so that it does not cover the dash of the full year.
        text=[measure_value(measure, v) for v in to_date], textposition="inside", insidetextanchor="end",
        textangle=0, textfont=dict(color=["white" if y == year else INK for y in years], size=12),
        constraintext="none",
        hovertemplate=f"%{{x}}, 1 Jan to {last_date.day} {last_date:%b}: %{{text}}<extra></extra>",
    ))
    fig.add_trace(go.Scatter(
        x=[str(y) for y in years], y=full / scale, mode="markers", name="Full year",
        marker=dict(symbol="line-ew", size=30, line=dict(width=2.5, color=INK_SOFT)),
        customdata=[measure_value(measure, v) for v in full],
        hovertemplate="%{x}, full year: %{customdata}<extra></extra>",
    ))
    fig.update_layout(
        title=chart_title(
            f"{MEASURE_NAMES[measure]} at {port}, year by year",
            f"Bars: 1 January to {last_date.day} {last_date:%B} of each year (blue: {year}). Grey dash: full year.",
        ),
        height=420, bargap=0.3, hovermode="closest",
    )
    fig.update_xaxes(type="category")
    fig.update_yaxes(ticksuffix=unit, tickformat=ticks, range=[0, (biggest / scale or 1) * 1.1])
    return round_bar_tops(fig)
