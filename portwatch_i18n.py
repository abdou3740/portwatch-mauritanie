"""
Two languages: English and French.

Every text of the app goes through tr("English text", "texte français").
The button at the top right of the page changes the language. The choice is kept while the visitor
moves from page to page, and in the web address (?lang=fr or ?lang=en), so that a link opens in the
same language.
"""
import streamlit as st

LANGUAGES = ["en", "fr"]
DEFAULT_LANGUAGE = "fr"

MONTHS = {
    "en": ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
           "November", "December"],
    "fr": ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre",
           "novembre", "décembre"],
}
SHORT_MONTHS = {
    "en": ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
    "fr": ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."],
}
NARROW_SPACE = "\u202f"  # the small space that French puts in 1 234 and before %

# The same names for Plotly, so that the dates and numbers of the charts are in French too.
PLOTLY_FRENCH = {
    "dictionary": {},
    "format": {
        "days": ["dimanche", "lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi"],
        "shortDays": ["dim.", "lun.", "mar.", "mer.", "jeu.", "ven.", "sam."],
        "months": MONTHS["fr"],
        "shortMonths": SHORT_MONTHS["fr"],
        "date": "%d/%m/%Y",
        "decimal": ",",
        "thousands": NARROW_SPACE,
    },
}


def lang():
    """The language of this visitor: 'en' or 'fr'."""
    return st.session_state.get("lang", DEFAULT_LANGUAGE)


def french():
    return lang() == "fr"


def tr(english, french_text):
    """The text in the language of the visitor."""
    return french_text if french() else english


def start_language():
    """At the first visit, take the language from the web address (?lang=fr), or the default one.

    Then keep the language in the web address of every page, so that a shared link opens in the same language.
    """
    if "lang" not in st.session_state:
        wanted = st.query_params.get("lang")
        st.session_state["lang"] = wanted if wanted in LANGUAGES else DEFAULT_LANGUAGE
    if st.query_params.get("lang") != lang():
        st.query_params["lang"] = lang()


# =============================================================================
# Numbers and dates
# =============================================================================

def local_number(text):
    """'1,234.5' -> '1 234,5' in French. The text must be a number written by Python."""
    if not french():
        return text
    return text.replace(",", NARROW_SPACE).replace(".", ",")


def percent_sign():
    return f"{NARROW_SPACE}%" if french() else "%"


def month_name(month):
    return MONTHS[lang()][month - 1]


def short_month(month):
    return SHORT_MONTHS[lang()][month - 1]


def short_months():
    return SHORT_MONTHS[lang()]


def day_number(day):
    """French writes '1er janvier' for the first day of a month."""
    return "1er" if french() and day.day == 1 else str(day.day)


def day_month(day):
    """'11 December' or '11 décembre'."""
    return f"{day_number(day)} {month_name(day.month)}"


def day_short_month(day):
    """'11 Dec' or '11 déc.'"""
    return f"{day_number(day)} {short_month(day.month)}"


def long_date(day):
    """'11 December 2026' or '11 décembre 2026'."""
    return f"{day_month(day)} {day.year}"


def short_date(day):
    """'11 Dec 2026' or '11 déc. 2026'."""
    return f"{day_short_month(day)} {day.year}"


def month_year(day):
    """'Dec 2026' or 'déc. 2026'."""
    return f"{short_month(day.month)} {day.year}"


def ordinal(number):
    """1 -> '1st' / '1er', 2 -> '2nd' / '2e', 3 -> '3rd' / '3e'."""
    if french():
        return "1er" if number == 1 else f"{number}e"
    if 10 <= number % 100 <= 20:
        return f"{number}th"
    suffix = {1: "st", 2: "nd", 3: "rd"}.get(number % 10, "th")
    return f"{number}{suffix}"


def chart_options():
    """Plotly settings for the language: month names, and the decimal and thousands signs."""
    if french():
        return {"locale": "fr", "locales": {"fr": PLOTLY_FRENCH}}, f",{NARROW_SPACE}"
    return {}, ".,"
