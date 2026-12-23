"""Recognising a country in chart text: trace names, panel titles, category labels, table cells.

    find("Korea, 16–17")             {"KOR"}
    leading("Italy (2011–23)")       "ITA"

ISO3 codes identify countries. England and Wales, Great Britain and the UK all map to GBR, because
the repo uses whichever of them a source covers. Aggregates (EU, medians) have pseudo-codes, so a
panel of theirs is never read as part of the country beside it.
"""

import functools
import re

# ISO3: (ISO2, names). The first name is the one used in page text.
COUNTRIES = {
    "ALB": ("AL", ["Albania"]), "ARG": ("AR", ["Argentina"]), "ARM": ("AM", ["Armenia"]),
    "AUS": ("AU", ["Australia"]), "AUT": ("AT", ["Austria"]), "AZE": ("AZ", ["Azerbaijan"]),
    "BEL": ("BE", ["Belgium", "Flanders"]), "BEN": ("BJ", ["Benin"]), "BGD": ("BD", ["Bangladesh"]),
    "BGR": ("BG", ["Bulgaria"]), "BHR": ("BH", ["Bahrain"]), "BIH": ("BA", ["Bosnia"]),
    "BLR": ("BY", ["Belarus"]), "BOL": ("BO", ["Bolivia"]), "BRA": ("BR", ["Brazil"]),
    "CAN": ("CA", ["Canada"]), "CHE": ("CH", ["Switzerland"]), "CHL": ("CL", ["Chile"]),
    "CHN": ("CN", ["China"]), "COL": ("CO", ["Colombia"]), "CRI": ("CR", ["Costa Rica"]),
    "CUB": ("CU", ["Cuba"]), "CYP": ("CY", ["Cyprus"]), "CZE": ("CZ", ["Czechia", "Czech Republic"]),
    "DEU": ("DE", ["Germany", "West Germany", "East Germany"]), "DNK": ("DK", ["Denmark"]), "DOM": ("DO", ["Dominican Republic"]),
    "DZA": ("DZ", ["Algeria"]), "ECU": ("EC", ["Ecuador"]), "EGY": ("EG", ["Egypt"]),
    "ESP": ("ES", ["Spain"]), "EST": ("EE", ["Estonia"]), "ETH": ("ET", ["Ethiopia"]),
    "FIN": ("FI", ["Finland"]), "FRA": ("FR", ["France"]),
    "GBR": ("GB", ["United Kingdom", "UK", "England & Wales", "England and Wales", "Great Britain", "Britain",
                   "England", "Scotland", "Wales", "Northern Ireland"]),
    "GEO": ("GE", ["Georgia"]), "GHA": ("GH", ["Ghana"]), "GRC": ("GR", ["Greece"]),
    "HKG": ("HK", ["Hong Kong"]), "HRV": ("HR", ["Croatia"]), "HUN": ("HU", ["Hungary"]),
    "IDN": ("ID", ["Indonesia"]), "IND": ("IN", ["India"]), "IRL": ("IE", ["Ireland"]),
    "IRN": ("IR", ["Iran"]), "ISL": ("IS", ["Iceland"]), "ISR": ("IL", ["Israel"]),
    "ITA": ("IT", ["Italy"]), "JAM": ("JM", ["Jamaica"]), "JOR": ("JO", ["Jordan"]),
    "JPN": ("JP", ["Japan"]), "KAZ": ("KZ", ["Kazakhstan"]), "KEN": ("KE", ["Kenya"]),
    "KOR": ("KR", ["South Korea", "S Korea", "S. Korea", "Korea", "Republic of Korea"]),
    "LTU": ("LT", ["Lithuania"]), "LUX": ("LU", ["Luxembourg"]), "LVA": ("LV", ["Latvia"]),
    "MAR": ("MA", ["Morocco"]), "MDA": ("MD", ["Moldova", "Republic of Moldova"]), "MEX": ("MX", ["Mexico"]),
    "MKD": ("MK", ["North Macedonia", "N. Macedonia", "Macedonia"]), "MLT": ("MT", ["Malta"]), "MNE": ("ME", ["Montenegro"]),
    "MNG": ("MN", ["Mongolia"]), "MUS": ("MU", ["Mauritius"]), "MYS": ("MY", ["Malaysia"]),
    "NGA": ("NG", ["Nigeria"]), "NLD": ("NL", ["Netherlands"]), "NOR": ("NO", ["Norway"]),
    "NZL": ("NZ", ["New Zealand"]), "PAK": ("PK", ["Pakistan"]), "PER": ("PE", ["Peru"]),
    "PHL": ("PH", ["Philippines"]), "POL": ("PL", ["Poland"]), "PRI": ("PR", ["Puerto Rico"]),
    "PRT": ("PT", ["Portugal"]), "ROU": ("RO", ["Romania"]), "RUS": ("RU", ["Russia"]),
    "SEN": ("SN", ["Senegal"]), "SGP": ("SG", ["Singapore"]), "SRB": ("RS", ["Serbia"]),
    "SVK": ("SK", ["Slovakia"]), "SVN": ("SI", ["Slovenia"]), "SWE": ("SE", ["Sweden"]),
    "THA": ("TH", ["Thailand"]), "TUN": ("TN", ["Tunisia"]), "TUR": ("TR", ["Türkiye", "Turkey"]),
    "TWN": ("TW", ["Taiwan"]), "UKR": ("UA", ["Ukraine"]), "URY": ("UY", ["Uruguay"]),
    "USA": ("US", ["United States", "US", "USA", "America"]), "VNM": ("VN", ["Vietnam", "Viet Nam"]),
    "ZAF": ("ZA", ["South Africa"]),
    "AFG": ("AF", ["Afghanistan"]), "AGO": ("AO", ["Angola"]), "BDI": ("BI", ["Burundi"]),
    "BFA": ("BF", ["Burkina Faso"]), "BRB": ("BB", ["Barbados"]), "BRN": ("BN", ["Brunei Darussalam", "Brunei"]),
    "BTN": ("BT", ["Bhutan"]), "BWA": ("BW", ["Botswana"]), "CIV": ("CI", ["Cote d'Ivoire", "Côte d'Ivoire"]),
    "CMR": ("CM", ["Cameroon"]), "COG": ("CG", ["Congo"]), "GIN": ("GN", ["Guinea"]),
    "GTM": ("GT", ["Guatemala"]), "HND": ("HN", ["Honduras"]), "HTI": ("HT", ["Haiti"]), "IRQ": ("IQ", ["Iraq"]),
    "KGZ": ("KG", ["Kyrgyzstan"]), "KHM": ("KH", ["Cambodia"]), "KWT": ("KW", ["Kuwait"]),
    "LBN": ("LB", ["Lebanon"]), "LBR": ("LR", ["Liberia"]), "LBY": ("LY", ["Libya"]),
    "LKA": ("LK", ["Sri Lanka"]), "MDG": ("MG", ["Madagascar"]), "MLI": ("ML", ["Mali"]),
    "MMR": ("MM", ["Myanmar"]), "MOZ": ("MZ", ["Mozambique"]), "MWI": ("MW", ["Malawi"]),
    "NAM": ("NA", ["Namibia"]), "NIC": ("NI", ["Nicaragua"]), "NPL": ("NP", ["Nepal"]),
    "PAN": ("PA", ["Panama"]), "PRY": ("PY", ["Paraguay"]), "PSE": ("PS", ["Palestine"]),
    "QAT": ("QA", ["Qatar"]), "RWA": ("RW", ["Rwanda"]), "SAU": ("SA", ["Saudi Arabia"]),
    "SLE": ("SL", ["Sierra Leone"]), "SLV": ("SV", ["El Salvador"]), "STP": ("ST", ["Sao Tome and Principe"]),
    "SWZ": ("SZ", ["Eswatini"]), "SYC": ("SC", ["Seychelles"]), "TGO": ("TG", ["Togo"]),
    "TTO": ("TT", ["Trinidad and Tobago"]), "TZA": ("TZ", ["Tanzania"]), "UGA": ("UG", ["Uganda"]),
    "UZB": ("UZ", ["Uzbekistan"]), "VEN": ("VE", ["Venezuela"]), "XKX": ("XK", ["Kosovo"]),
    "YEM": ("YE", ["Yemen"]), "ZMB": ("ZM", ["Zambia"]), "ZWE": ("ZW", ["Zimbabwe"]),
    "_EU": ("EU", ["EU27", "EU28", "EU", "European Union", "Europe", "Euro area"]),
    "_AGG": ("", ["Median", "Average", "Mean", "OECD", "World", "All countries"]),
}

_NAME_TO_ISO = {n: iso for iso, (_, names) in COUNTRIES.items() for n in names}
# Longest first, so "South Korea" wins over "Korea" and "North Macedonia" is whole. A hyphen or an
# apostrophe after the name makes it another word ("US-born").
_NAME_RE = re.compile(
    r"(?<![\w.])(" + "|".join(re.escape(n) for n in sorted(_NAME_TO_ISO, key=len, reverse=True)) + r")(?![\w'’-])"
)
# Phrases that contain a country's name but aren't it.
_NOT_COUNTRY = re.compile(
    r"(?:Latin|North|Northern|South|Central) America|New South Wales|North Korea|United States Virgin Islands"
    r"|(?:Papua New|Equatorial) Guinea|Democratic Republic of (?:the )?Congo|South Sudan|Inner Mongolia"
)
# Codes as they appear in point labels: ISO2, ISO3 and Eurostat's EL and UK.
CODES = {code: iso for iso, (iso2, _) in COUNTRIES.items() if iso[0] != "_" for code in (iso2, iso)}
CODES |= {"EL": "GRC", "UK": "GBR", "EW": "GBR", "GBRTENW": "GBR", "GBR_NP": "GBR"}


def name(iso):
    return COUNTRIES[iso][1][0]


def plain(text):
    """Text without HTML tags."""
    return re.sub(r"<[^>]+>", " ", str(text)).replace("&amp;", "&").strip()


@functools.lru_cache(maxsize=None)
def find(text):
    """ISO3 codes of every country named in the text."""
    return frozenset(_NAME_TO_ISO[m] for m in _NAME_RE.findall(_NOT_COUNTRY.sub("-", plain(text))))


def leading(text):
    """ISO3 code of the country the text starts with, or None (also for anything but text)."""
    return _leading(text) if isinstance(text, str) else None


@functools.lru_cache(maxsize=None)
def _leading(text):
    m = _NAME_RE.match(_NOT_COUNTRY.sub("-", plain(text)))
    return _NAME_TO_ISO[m.group(1)] if m else None
