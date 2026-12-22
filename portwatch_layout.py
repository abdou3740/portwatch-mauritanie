"""
The look of the app: colours, the title band, the bar of pages, cards, key numbers and tables.

The colours are those of ANSADE, the national statistics agency of Mauritania (from its website):
green #096D09, yellow #FFBF00, red #E3260D and grey #A6A6A6.

The pages are in portwatch_pages.py. They use the small functions of this file,
so that every page has the same look.
"""
import html
import re

import pandas as pd
import streamlit as st

from portwatch_i18n import LANGUAGES, chart_options, lang, local_number, percent_sign

# ANSADE colours
GREEN, GREEN_DARK, GREEN_LIGHT = "#096D09", "#024B02", "#29A329"
YELLOW, RED, GREY = "#FFBF00", "#E3260D", "#A6A6A6"
INK, INK_SOFT, LINE = "#020817", "#65758B", "#E1E7EF"
PAGE, MINT, MINT_INK, FOOTER = "#F1F5F9", "#EDFDF5", "#047756", "#111827"

STYLE = f"""
<style>
.stApp {{ background: {PAGE}; color: {INK}; }}
header[data-testid="stHeader"] {{ background: transparent; }}
[data-testid="stDecoration"] {{ display: none; }}
[data-testid="stToolbar"] button, [data-testid="stToolbar"] a {{ color: #ffffff; }}
[data-testid="stMain"] {{ overflow-x: hidden; }}
[data-testid="stMainBlockContainer"] {{ max-width: 1240px; padding: 0 clamp(1rem, 3vw, 3rem) 0; }}

/* Title band: the green gradient of ANSADE, with a thin green, yellow and red line under it. */
.pw-masthead {{
  background: linear-gradient(135deg, {GREEN} 0%, {GREEN_LIGHT} 100%); color: #fff;
  margin: 0 calc(50% - 50vw); padding: 16px calc(50vw - 50%) 15px;
  display: flex; align-items: center; gap: 14px; flex-wrap: wrap;
}}
.pw-stripe {{
  height: 4px; margin: 0 calc(50% - 50vw);
  background: linear-gradient(90deg, {GREEN} 0 33.3%, {YELLOW} 33.3% 66.6%, {RED} 66.6% 100%);
}}
.pw-masthead .pw-name {{ font-size: 22px; font-weight: 700; letter-spacing: 0; }}
.pw-masthead .pw-tag {{ font-size: 14px; color: #E7F5E7; border-left: 1px solid rgba(255,255,255,0.45); padding-left: 14px; }}
.pw-logo {{ display: inline-grid; grid-template-columns: 9px 9px; gap: 3px; }}
.pw-logo i {{ width: 9px; height: 9px; border-radius: 2px; background: #ffffff; }}
.pw-logo i:nth-child(2) {{ background: {YELLOW}; }}
.pw-logo i:nth-child(3) {{ background: {RED}; }}

/* Bar of pages: from one side of the window to the other. */
.st-key-topnav {{
  background: #fff; border-bottom: 1px solid {LINE}; box-sizing: border-box;
  width: 100vw !important; max-width: none !important; margin: -1rem 0 0 calc(50% - 50vw);
  padding: 0 calc(50vw - 50%); gap: 1.6rem !important; align-items: center;
}}
.st-key-topnav [data-testid="stPageLink"] a {{
  background: transparent !important; border-radius: 0; padding: 11px 0 9px; margin: 0 0 -1px;
  border-bottom: 3px solid transparent;
}}
.st-key-topnav [data-testid="stPageLink"] a:hover {{ border-bottom-color: #A7DDA7; }}
.st-key-topnav [data-testid="stPageLink"] p {{ font-size: 15px; color: {INK}; }}
.st-key-topnav > div:has(> .st-key-lang_box) {{ margin-left: auto; }}  /* language buttons on the right */
.st-key-lang_box [data-testid="stButtonGroup"] button {{ min-height: 30px; padding: 2px 12px; }}
.st-key-lang_box [data-testid="stButtonGroup"] button p {{ font-size: 13px; font-weight: 600; }}

/* Text */
.pw-h2 {{ color: {GREEN}; font-size: 28px; font-weight: 700; line-height: 1.25; margin: 22px 0 4px; }}
.pw-lead {{ color: {INK_SOFT}; font-size: 17px; line-height: 1.5; max-width: 820px; margin: 0 0 6px; }}
.pw-lead b {{ color: {INK}; }}
.pw-h3 {{ color: {GREEN}; font-size: 20px; font-weight: 700; margin: 26px 0 0; }}
.pw-sub {{ color: {INK_SOFT}; font-size: 14px; margin: 2px 0 4px; }}
.pw-h4 {{ color: {INK}; font-size: 17px; font-weight: 700; line-height: 1.3; }}
.pw-h4-sub {{ color: {INK_SOFT}; font-size: 14px; margin-top: 2px; }}
.pw-crumb {{ color: {INK_SOFT}; font-size: 14px; margin: 14px 0 -10px; }}
.pw-crumb b {{ color: {INK}; }}
.pw-hint {{ color: {INK_SOFT}; font-size: 14px; }}
.pw-source {{ color: {INK_SOFT}; font-size: 13px; border-top: 1px solid {LINE}; padding-top: 8px; }}
.pw-source b {{ color: {INK}; }}
[data-testid="stWidgetLabel"] p {{ font-size: 12px !important; font-weight: 600; color: {INK_SOFT}; }}
[data-testid="stCaptionContainer"] p {{ font-size: 14px; color: {INK_SOFT}; }}

/* Cards: white boxes for panels, and the bar of filters at the top of some pages. */
[class*="st-key-card_"], [class*="st-key-filter_"] {{
  background: #fff; border: 1px solid {LINE}; border-radius: 10px; padding: 18px 22px;
}}
[class*="st-key-filter_"] {{ padding: 12px 18px; box-shadow: 0 1px 2px rgba(9, 109, 9, 0.08); margin-top: 18px; }}

/* Key numbers */
.pw-kpis {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 14px; margin: 6px 0 4px; }}
.pw-kpi {{ background: #fff; border: 1px solid {LINE}; border-left: 4px solid {GREEN}; border-radius: 8px; padding: 15px 18px; }}
.pw-kpi.note {{ border-left-color: {YELLOW}; }}
.pw-kpi-label {{ font-size: 15px; font-weight: 600; color: #334155; }}
.pw-kpi-value {{ font-size: 32px; font-weight: 700; color: {GREEN_DARK}; line-height: 1.15; margin-top: 4px; }}
.pw-kpi.note .pw-kpi-value {{ font-size: 22px; color: {INK}; line-height: 1.3; }}
.pw-kpi-unit {{ font-size: 16px; font-weight: 400; color: {INK_SOFT}; margin-left: 4px; }}
.pw-kpi-delta {{ font-size: 14px; font-weight: 600; color: {GREEN_DARK}; margin-top: 4px; }}
.pw-kpi-delta span {{ font-weight: 400; color: {INK_SOFT}; }}
.pw-kpi-text {{ font-size: 14px; color: {INK_SOFT}; margin-top: 6px; line-height: 1.45; }}
.pw-kpi-text b {{ color: {INK}; }}

/* Small cards with text (methodology, limitations) */
.pw-cards {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 14px; margin: 8px 0 6px; }}
.pw-card {{ background: #fff; border: 1px solid {LINE}; border-top: 3px solid {GREEN}; border-radius: 8px; padding: 14px 16px; }}
.pw-card .pw-step {{ font-size: 12px; font-weight: 600; color: {GREEN}; }}
.pw-card .pw-card-title {{ font-size: 17px; font-weight: 700; color: {INK}; margin: 2px 0 6px; line-height: 1.3; }}
.pw-card p {{ font-size: 14px; color: #334155; margin: 0; line-height: 1.5; }}
.pw-text {{ background: #fff; border: 1px solid {LINE}; border-radius: 8px; padding: 16px 18px; font-size: 16px; line-height: 1.6; }}
.pw-info {{ background: {MINT}; border-radius: 8px; padding: 14px 16px; font-size: 14px; color: #334155; line-height: 1.5; }}
.pw-info .pw-info-title {{ font-size: 13px; font-weight: 600; color: {INK_SOFT}; }}
.pw-info .pw-info-big {{ font-size: 17px; font-weight: 700; color: {MINT_INK}; margin: 2px 0 6px; }}

/* Tables */
.pw-table {{ width: 100%; border-collapse: collapse; font-size: 14px; background: #fff; margin: 6px 0; }}
.pw-table th {{ background: {MINT}; color: {GREEN_DARK}; text-align: left; font-weight: 600; padding: 8px 10px; border: 1px solid {LINE}; }}
.pw-table td {{ padding: 8px 10px; border: 1px solid {LINE}; vertical-align: top; color: {INK}; }}
.pw-table td.num, .pw-table th.num {{ text-align: right; white-space: nowrap; }}
.pw-table td:first-child {{ font-weight: 600; }}
.pw-table.plain td:first-child {{ font-weight: 400; }}

/* Buttons on the left of the methodology page */
.st-key-side_nav {{ border-left: 1px solid {LINE}; gap: 0 !important; }}
.st-key-side_nav button {{
  justify-content: flex-start; border-radius: 0; border-left: 3px solid transparent; margin-left: -2px;
  padding: 8px 12px; min-height: 0; text-align: left;
}}
.st-key-side_nav button p {{ font-size: 15px; color: #334155; text-align: left; }}
.st-key-side_nav button > div, .st-key-side_nav button [data-testid="stMarkdownContainer"] {{
  justify-content: flex-start; text-align: left; width: 100%;
}}

/* Footer: dark band, as on the ANSADE website. */
.pw-footer {{
  background: {FOOTER}; color: #D1D5DB; margin: 40px calc(50% - 50vw) 0; padding: 22px calc(50vw - 50%) 26px;
  font-size: 14px; line-height: 1.6; border-top: 4px solid {GREEN};
}}
.pw-footer b {{ color: #ffffff; }}
.pw-footer a {{ color: #A7F3C9; }}
</style>
"""


def apply_style():
    st.html(STYLE)


def masthead(name, tag):
    st.html(
        f'<div class="pw-masthead"><span class="pw-logo"><i></i><i></i><i></i><i></i></span>'
        f'<span class="pw-name">{name}</span><span class="pw-tag">{tag}</span></div><div class="pw-stripe"></div>'
    )


def top_nav(pages, current, language_help):
    """A bar with one link per page, and the language buttons on the right.

    The page that is open gets a green line under its name.
    """
    with st.container(horizontal=True, key="topnav", gap=None, vertical_alignment="center"):
        for page in pages:
            with st.container(key=f"nav_{page.url_path or 'home'}", width="content"):
                st.page_link(page)
        with st.container(key="lang_box", width="content"):
            st.segmented_control(
                "Language / Langue", LANGUAGES, default=lang(), required=True, key="lang_choice",
                format_func=str.upper, label_visibility="collapsed", on_change=_change_language,
                help=language_help,
            )
    active = current.url_path or "home"
    st.html(
        f"<style>.st-key-nav_{active} [data-testid='stPageLink'] a {{ border-bottom-color: {GREEN} !important; }}"
        f".st-key-nav_{active} [data-testid='stPageLink'] p {{ color: {GREEN} !important; font-weight: 600; }}</style>"
    )


def _change_language():
    st.session_state["lang"] = st.session_state["lang_choice"]
    st.query_params["lang"] = st.session_state["lang"]  # a link to this page opens in the same language


def side_nav(sections, query_key, state_key):
    """Buttons on the left of a page, one per section. The choice is kept in the web address (?s=...)."""
    keys = list(sections)
    chosen = st.query_params.get(query_key)
    if chosen not in sections:
        chosen = keys[0]

    def choose(key):
        st.query_params[query_key] = key

    with st.container(key="side_nav"):
        for key in keys:
            st.button(sections[key], key=f"{state_key}_{key}", type="tertiary", width="stretch",
                      on_click=choose, args=(key,))
    st.html(
        f"<style>.st-key-{state_key}_{chosen} button {{ border-left-color: {GREEN} !important; background: #fff; }}"
        f".st-key-{state_key}_{chosen} button p {{ color: {GREEN} !important; font-weight: 600; }}</style>"
    )
    return chosen


def page_header(title, lead=None):
    st.html(f'<div class="pw-h2">{title}</div>' + (f'<p class="pw-lead">{lead}</p>' if lead else ""))


def crumb(*parts):
    st.html('<div class="pw-crumb">' + " &rsaquo; ".join(parts[:-1]) + f" &rsaquo; <b>{parts[-1]}</b></div>")


def section(title, subtitle=None):
    st.html(f'<div class="pw-h3">{title}</div>' + (f'<div class="pw-sub">{subtitle}</div>' if subtitle else ""))


def card(key):
    """A white box. Use it with `with card("name"):`."""
    return st.container(key=f"card_{key}")


def filter_bar(key):
    return st.container(key=f"filter_{key}")


def card_title(title, subtitle=None, where=st):
    where.html(f'<div class="pw-h4">{title}</div>' + (f'<div class="pw-h4-sub">{subtitle}</div>' if subtitle else ""))


def source_line(text):
    st.html(f'<div class="pw-source">{text}</div>')


def hint(text):
    st.html(f'<div class="pw-hint">{text}</div>')


def footer(text):
    st.html(f'<div class="pw-footer">{text}</div>')


# =============================================================================
# Charts and tables in the cards
# =============================================================================

def _plain(text):
    return html.escape(re.sub(r"<[^>]+>", "", text or ""))


def show_chart(figure, title_slot=None, show_title=True, key=None, on_select="ignore"):
    """Show a chart in a card. Its title is written in the card, above the chart, like the other titles.

    title_slot: a place made earlier with st.empty(), to put the title above the buttons of the card.
    The month names and the numbers of the chart follow the language of the visitor.
    """
    title = figure.layout.title.text or ""
    head, _, sub = title.partition("<br>")
    top = figure.layout.margin.t if figure.layout.margin.t is not None else 100
    locale, separators = chart_options()
    figure.update_layout(title_text="", margin_t=max(top - 52, 24) if head else top, separators=separators)
    if head and show_title:
        card_title(_plain(head), _plain(sub) or None, where=st if title_slot is None else title_slot)
    options = dict(theme=None, config={"displaylogo": False} | locale, key=key)
    if on_select != "ignore":
        options |= dict(on_select=on_select, selection_mode="points")
    return st.plotly_chart(figure, **options)


def html_table(table, numbers=(), plain=False):
    """A table that wraps long text. `numbers`: the columns to put on the right."""
    head = "".join(f'<th class="{"num" if c in numbers else ""}">{html.escape(str(c))}</th>' for c in table.columns)
    rows = "".join(
        "<tr>" + "".join(
            f'<td class="{"num" if c in numbers else ""}">{value}</td>' for c, value in zip(table.columns, row)
        ) + "</tr>"
        for row in table.itertuples(index=False)
    )
    st.html(f'<table class="pw-table{" plain" if plain else ""}"><thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table>')


def data_table(table, key=None, select=False):
    """A table of numbers (it can be sorted). With select=True, a click on a row selects it."""
    config = {column: st.column_config.TextColumn(alignment="right") for column in table.columns[1:]}
    options = dict(hide_index=True, column_config=config, width="stretch", key=key)
    if select:
        options |= dict(on_select="rerun", selection_mode="single-row")
    return st.dataframe(table, **options)


# =============================================================================
# Key numbers
# =============================================================================

def kpi(label, value, change=None, compared_with="", text="", delta_text=None, note=False, unit=None):
    """One card with a key number. A value in tonnes ('8.37 Mt') shows its unit smaller.

    unit: a smaller text after the number, such as 'of 8' or 'days'.
    """
    number = str(value)
    if unit is None:
        match = re.fullmatch(r"(.+?) (t|kt|Mt)", number)
        if match:
            number, unit = match.groups()
    if delta_text is None and change is not None and not pd.isna(change):
        arrow = "▲" if change > 0 else "▼" if change < 0 else "■"
        delta_text = f"{arrow} {local_number(f'{abs(change):.0f}')}{percent_sign()} <span>{compared_with}</span>"
    return (
        f'<div class="pw-kpi{" note" if note else ""}"><div class="pw-kpi-label">{label}</div>'
        f'<div class="pw-kpi-value">{number}' + (f'<span class="pw-kpi-unit">{unit}</span>' if unit else "") + "</div>"
        + (f'<div class="pw-kpi-delta">{delta_text}</div>' if delta_text else "")
        + (f'<div class="pw-kpi-text">{text}</div>' if text else "") + "</div>"
    )


def kpi_row(*cards):
    st.html('<div class="pw-kpis">' + "".join(cards) + "</div>")


def text_cards(cards, step=False, step_word="Step"):
    """Small cards in a grid. `cards`: a list of (title, text)."""
    parts = []
    for number, (title, text) in enumerate(cards, start=1):
        parts.append(
            '<div class="pw-card">' + (f'<div class="pw-step">{step_word} {number}</div>' if step else "")
            + f'<div class="pw-card-title">{title}</div><p>{text}</p></div>'
        )
    st.html('<div class="pw-cards">' + "".join(parts) + "</div>")


def text_box(text):
    st.html(f'<div class="pw-text">{text}</div>')
